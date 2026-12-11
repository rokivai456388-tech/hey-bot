#!/usr/bin/env python3
"""
Safe Guild Glory tracker.
Tracks REAL Glory values entered by the user; it does not play matches,
connect to game accounts, or generate/fabricate Glory.
Run: python glory_tracker.py
"""
import json
from pathlib import Path

DATA_FILE = Path(__file__).with_name("glory_data.json")
TARGET = 200_000
BOT_NAMES = ["Bot 1", "Bot 2", "Bot 3", "Bot 4"]

def load_data():
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {name: max(0, int(data.get(name, 0))) for name in BOT_NAMES}
        except (ValueError, OSError, TypeError):
            print("আগের ডেটা পড়া যায়নি। নতুন হিসাব শুরু হচ্ছে।")
    return {name: 0 for name in BOT_NAMES}

def save_data(data):
    DATA_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

def show(data):
    total = sum(data.values())
    print("\n=== GUILD GLORY TRACKER ===")
    for name in BOT_NAMES:
        print(f"{name}: {data[name]:,}")
    print("-" * 28)
    print(f"মোট Glory: {total:,} / {TARGET:,}")
    print(f"বাকি: {max(0, TARGET-total):,}")
    if total >= TARGET:
        print("লক্ষ্য পূরণ হয়েছে (প্রবেশ করানো প্রকৃত Glory অনুযায়ী)।")
    print()

def main():
    data = load_data()
    while True:
        show(data)
        print("1) একটি বটের প্রকৃত Glory আপডেট")
        print("2) বের হওয়া")
        choice = input("নম্বর দাও: ").strip()
        if choice == "2":
            print("ডেটা সংরক্ষিত হয়েছে।")
            break
        if choice != "1":
            print("সঠিক নম্বর দাও।")
            continue

        for i, name in enumerate(BOT_NAMES, start=1):
            print(f"{i}) {name}")
        try:
            index = int(input("কোন বট? (1-4): ").strip()) - 1
            if index not in range(4):
                raise ValueError
            value = int(input("গেমে দেখা বর্তমান মোট Glory লিখো: ").strip())
            if value < 0:
                raise ValueError
        except ValueError:
            print("ভুল ইনপুট। 1-4 এবং শূন্য বা তার বেশি সংখ্যা দাও।")
            continue

        data[BOT_NAMES[index]] = value
        save_data(data)
        print("প্রকৃত Glory-এর হিসাব সংরক্ষণ হয়েছে।")

if __name__ == "__main__":
    main()
