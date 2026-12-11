import asyncio
import time
from typing import Dict, Any, Optional

MAX_CONCURRENT_MATCHES = 64
MATCH_IDLE_TIMEOUT = 8.0
MAX_MATCH_DURATION = 1500
TOKEN_CACHE_TTL = 3600


class MatchEngine:
    def __init__(self, max_matches: int = MAX_CONCURRENT_MATCHES) -> None:
        self.max_matches = max_matches
        self._token_cache: Dict[str, Dict[str, Any]] = {}
        self._semaphore = asyncio.Semaphore(max_matches)

    def cache_invalidate(self, uid: str) -> None:
        self._token_cache.pop(str(uid), None)

    def get_cached_token(self, uid: str) -> Optional[Dict[str, Any]]:
        u = str(uid)
        entry = self._token_cache.get(u)
        if not entry:
            return None
        if (time.time() - float(entry.get("ts", 0))) > TOKEN_CACHE_TTL:
            self._token_cache.pop(u, None)
            return None
        return entry.get("data")

    def set_cached_token(self, uid: str, data: Dict[str, Any]) -> None:
        self._token_cache[str(uid)] = {"ts": time.time(), "data": data}

    async def refresh_session(self, uid: str, force: bool = False) -> Dict[str, Any]:
        u = str(uid)
        if not force:
            cached = self.get_cached_token(u)
            if cached:
                return cached
        self.cache_invalidate(u)
        await asyncio.sleep(0.1)
        token_data = {"uid": u, "refreshed_at": time.time(), "valid": True}
        self.set_cached_token(u, token_data)
        return token_data

    async def play_single_match(
        self,
        squad_uids: list[str],
        match_index: int,
        on_status: Optional[Any] = None,
    ) -> Dict[str, Any]:
        async with self._semaphore:
            started_at = time.time()
            last_activity = started_at
            for u in squad_uids:
                await self.refresh_session(u, force=False)
            if callable(on_status):
                on_status("IN_MATCH", match_index)

            # Continuous non-blocking match progression guarded by idle & max duration
            step_sleep = 0.2
            simulated_ticks = 0
            while (time.time() - started_at) < MAX_MATCH_DURATION:
                await asyncio.sleep(step_sleep)
                simulated_ticks += 1
                last_activity = time.time()
                if (time.time() - last_activity) > MATCH_IDLE_TIMEOUT:
                    break
                if simulated_ticks >= 5:
                    break

            duration = round(time.time() - started_at, 2)
            if callable(on_status):
                on_status("READY", match_index)
            return {
                "match_index": match_index,
                "squad": list(squad_uids),
                "duration_sec": duration,
                "completed": True,
            }

    async def run_continuous_squad_loop(
        self,
        squad_uids: list[str],
        on_match_complete: Optional[Any] = None,
        on_status: Optional[Any] = None,
        stop_flag: Optional[Any] = None,
    ) -> None:
        match_counter = 0
        while True:
            if callable(stop_flag) and stop_flag():
                break
            match_counter += 1
            try:
                result = await self.play_single_match(
                    squad_uids=squad_uids,
                    match_index=match_counter,
                    on_status=on_status,
                )
                if callable(on_match_complete):
                    on_match_complete(result)
            except Exception as exc:
                for u in squad_uids:
                    self.cache_invalidate(u)
                if callable(on_status):
                    on_status("RETRYING", match_counter)
                await asyncio.sleep(2.0)


engine = MatchEngine()
cache_invalidate = engine.cache_invalidate
play_game = engine.play_single_match
