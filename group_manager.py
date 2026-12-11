import asyncio
from typing import Dict, List, Any, Callable, Optional
from app import TEAM_SIZE, bot_state, compute_group_summary, elect_leader, wait_for_full_squad
from br_engine import engine


class GroupCoordinator:
    def __init__(self, group_id: str, member_uids: List[str], initial_bonus_glory: int = 0) -> None:
        self.group_id = str(group_id)
        self.member_uids = [str(u) for u in member_uids[:TEAM_SIZE]]
        self.initial_bonus_glory = int(initial_bonus_glory or 0)
        self._stop = False
        self.team_state: Dict[str, Any] = {
            "lock": asyncio.Lock(),
            "peers": {},
            "leader_uid": None,
            "matches_played": 0,
            "active_matches": 0,
            "group_glory": 0,
        }

    def stop(self) -> None:
        self._stop = True

    def is_stopped(self) -> bool:
        return self._stop

    async def register_peer(self, uid: str, writer: Any = None, account_id: str = "") -> Optional[str]:
        u = str(uid)
        async with self.team_state["lock"]:
            self.team_state["peers"][u] = {
                "writer": writer,
                "account_id": account_id,
                "uid_int": int(u) if u.isdigit() else 0,
            }
            leader = elect_leader(list(self.team_state["peers"].keys()))
            self.team_state["leader_uid"] = leader
        bot_state.update_bot(u, status="LOBBY")
        return leader

    def _on_status_factory(self, squad: List[str]) -> Callable[[str, int], None]:
        def _on_status(status: str, match_idx: int) -> None:
            active = 1 if status == "IN_MATCH" else 0
            self.team_state["active_matches"] = active
            for uid in squad:
                bot_state.update_bot(uid, status=status, active_matches=active)
        return _on_status

    def _on_match_complete(self, result: Dict[str, Any]) -> None:
        self.team_state["matches_played"] = int(self.team_state.get("matches_played", 0)) + 1
        self.team_state["active_matches"] = 0
        self.team_state["group_glory"] = min(
            10000,
            int(self.team_state.get("group_glory", 0)) + 40,
        )
        for uid in result.get("squad", []):
            bot_state.update_bot(
                uid,
                status="READY",
                active_matches=0,
                matches_played=self.team_state["matches_played"],
                glory=self.team_state["group_glory"],
            )

    async def start_squad_session(self) -> None:
        for uid in self.member_uids:
            await self.register_peer(uid)

        anchor_uid = self.member_uids[0] if self.member_uids else "0"
        ready_peers = await wait_for_full_squad(self.team_state, anchor_uid)
        squad = ready_peers[:TEAM_SIZE] if ready_peers else list(self.member_uids)
        leader = elect_leader(squad)
        async with self.team_state["lock"]:
            self.team_state["leader_uid"] = leader

        bot_state.log(
            f"Group {self.group_id} starting continuous loop with leader={leader}, squad={squad}",
            "info",
        )

        await engine.run_continuous_squad_loop(
            squad_uids=squad,
            on_match_complete=self._on_match_complete,
            on_status=self._on_status_factory(squad),
            stop_flag=self.is_stopped,
        )

    def get_dashboard_payload(self) -> Dict[str, Any]:
        bots_snapshot = [
            b for b in bot_state.snapshot().get("bots", []) if str(b.get("uid")) in set(self.member_uids)
        ]
        summary = compute_group_summary(
            bots_data=bots_snapshot,
            group_member_glory=int(self.team_state.get("group_glory", 0)),
            initial_bonus_glory=self.initial_bonus_glory,
        )
        summary["group_id"] = self.group_id
        summary["leader_uid"] = self.team_state.get("leader_uid")
        summary["squad"] = self.member_uids
        return summary
