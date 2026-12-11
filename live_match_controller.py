import time
from typing import Dict, Any, Optional


class LiveMatchController:
    """পুরনো ফাইল না বদলেই লাইভ ম্যাচের সর্বোচ্চ লিমিট (ডিফল্ট ১০০) নিয়ন্ত্রণ করে।"""

    def __init__(self, max_live_matches: int = 100) -> None:
        self.max_live_matches = max(1, int(max_live_matches))
        self._groups: Dict[str, Dict[str, Any]] = {}

    def _get_or_create(self, group_key: str) -> Dict[str, Any]:
        key = str(group_key)
        if key not in self._groups:
            self._groups[key] = {
                "live_matches": 0,
                "active_matches": 0,
                "stopped": False,
                "reason": None,
                "updated_at": time.time(),
            }
        return self._groups[key]

    def can_start_match(self, group_key: str) -> bool:
        rec = self._get_or_create(group_key)
        if rec["stopped"]:
            return False
        if rec["live_matches"] >= self.max_live_matches:
            rec["stopped"] = True
            rec["reason"] = f"Reached maximum {self.max_live_matches} live matches"
            rec["updated_at"] = time.time()
            return False
        return True

    def mark_match_started(self, group_key: str) -> int:
        rec = self._get_or_create(group_key)
        if rec["live_matches"] < self.max_live_matches:
            rec["live_matches"] += 1
        rec["active_matches"] = 1
        rec["updated_at"] = time.time()
        if rec["live_matches"] >= self.max_live_matches:
            rec["stopped"] = True
            rec["reason"] = f"Reached maximum {self.max_live_matches} live matches"
        return rec["live_matches"]

    def mark_match_finished(self, group_key: str) -> Dict[str, Any]:
        rec = self._get_or_create(group_key)
        rec["active_matches"] = 0
        rec["updated_at"] = time.time()
        if rec["live_matches"] >= self.max_live_matches:
            rec["stopped"] = True
            rec["reason"] = f"Reached maximum {self.max_live_matches} live matches"
        return dict(rec)

    def reset_group(self, group_key: str) -> None:
        self._groups[str(group_key)] = {
            "live_matches": 0,
            "active_matches": 0,
            "stopped": False,
            "reason": None,
            "updated_at": time.time(),
        }

    def status(self, group_key: str) -> Dict[str, Any]:
        rec = self._get_or_create(group_key)
        data = dict(rec)
        data["max_live_matches"] = self.max_live_matches
        data["remaining_live_matches"] = max(0, self.max_live_matches - rec["live_matches"])
        return data


live_match_controller = LiveMatchController(max_live_matches=100)


def should_stop_live_matches(group_key: str) -> bool:
    st = live_match_controller.status(group_key)
    return bool(st["stopped"] or st["live_matches"] >= st["max_live_matches"])


def record_live_match_tick(group_key: str, finished: bool = False) -> Dict[str, Any]:
    if not finished and live_match_controller.can_start_match(group_key):
        live_match_controller.mark_match_started(group_key)
    elif finished:
        live_match_controller.mark_match_finished(group_key)
    return live_match_controller.status(group_key)
