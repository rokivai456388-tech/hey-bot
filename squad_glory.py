import time
from concurrent.futures import ThreadPoolExecutor

CONFIG = {
    "target_glory_per_bot": 10000,  # প্রতি বটের টার্গেট গ্লোরি (মিনিমাম ১০,০০০)
    "squad_size": 4,                # একসাথে ৪টি বট গিল্ডে খেলবে
    "glory_per_match": 80,          # প্রতি ম্যাচে প্রতি বটের আনুমানিক গ্লোরি
    "batch_size": 15,               # ৩২-এর বদলে ১৫ ম্যাচ পর পর বিরতি
    "cooldown_sec": 5,              # প্রতি ব্যাচ শেষে ৫ সেকেন্ড বিরতি
    "max_retries": 3                # কোনো ম্যাচ ফেল করলে সর্বোচ্চ ৩ বার চেষ্টা
}


# [এখানে আপনার আসল ম্যাচ চালানোর ফাংশন বসাবেন]
def run_real_match(bot_id: str, match_number: int) -> dict:
    # উদাহরণ: আপনার প্রজেক্টের ম্যাচ চালানোর ফাংশন কল করলে এখানে রেজাল্ট আসবে
    return {
        "ok": True,
        "glory_earned": CONFIG["glory_per_match"]
    }


# [এখানে আপনার গিল্ড ড্যাশবোর্ড / ডাটাবেস আপডেটের ফাংশন বসাবেন]
def sync_guild_status(guild_id: str, squad: list) -> None:
    total_glory = sum(b["current_glory"] for b in squad)
    playing_count = sum(1 for b in squad if b["status"] == "PLAYING")
    print(
        f"[Guild {guild_id}] Total Glory: {total_glory} | "
        f"Active Bots: {playing_count}/{len(squad)}"
    )


def play_match_for_single_bot(bot: dict, match_number: int) -> None:
    if bot["current_glory"] >= CONFIG["target_glory_per_bot"]:
        bot["status"] = "COMPLETED"
        return

    for attempt in range(1, CONFIG["max_retries"] + 1):
        try:
            result = run_real_match(bot["id"], match_number)
            if result and result.get("ok"):
                bot["current_glory"] += int(result.get("glory_earned", 0))
                bot["matches_played"] += 1
                if bot["current_glory"] >= CONFIG["target_glory_per_bot"]:
                    bot["status"] = "COMPLETED"
                return
        except Exception as err:
            print(f"[Bot {bot['id']}] Match {match_number} Retry {attempt}: {err}")
        time.sleep(attempt)


def play_squad_match_together(squad: list, match_number: int) -> None:
    # ৪টি বটকে একই সাথে (Parallel) ম্যাচ খেলায়
    with ThreadPoolExecutor(max_workers=CONFIG["squad_size"]) as executor:
        futures = [
            executor.submit(play_match_for_single_bot, bot, match_number)
            for bot in squad
        ]
        for f in futures:
            f.result()


def run_guild_squad_bot(guild_id: str, bots_data: list) -> list:
    squad = [
        {
            "id": b.get("id"),
            "current_glory": b.get("current_glory", 0),
            "matches_played": 0,
            "status": "PLAYING"
        }
        for b in bots_data[:CONFIG["squad_size"]]
    ]

    round_num = 0

    # যতক্ষণ না ৪টি বটের সবার ১০,০০০ গ্লোরি হয়, ততক্ষণ চলবে
    while any(b["current_glory"] < CONFIG["target_glory_per_bot"] for b in squad):
        for _ in range(CONFIG["batch_size"]):
            if all(b["current_glory"] >= CONFIG["target_glory_per_bot"] for b in squad):
                break
            round_num += 1
            play_squad_match_together(squad, round_num)

        # প্রতি ব্যাচ শেষে গিল্ডের মোট গ্লোরি ও স্ট্যাটাস আপডেট করে
        sync_guild_status(guild_id, squad)

        if any(b["current_glory"] < CONFIG["target_glory_per_bot"] for b in squad):
            time.sleep(CONFIG["cooldown_sec"])

    print("সব বটের ১০,০০০ গ্লোরি সম্পন্ন হয়েছে!")
    return squad


# চালানোর উদাহরণ:
if __name__ == "__main__":
    sample_bots = [
        {"id": "bot_1", "current_glory": 1280},
        {"id": "bot_2", "current_glory": 2600},
        {"id": "bot_3", "current_glory": 0},
        {"id": "bot_4", "current_glory": 0},
    ]
    run_guild_squad_bot("GUILD_01", sample_bots)
