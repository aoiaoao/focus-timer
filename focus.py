#!/usr/bin/env python3
import time
import sys
import os
import json
import signal
from datetime import datetime, date

DATA_FILE = os.path.join(os.path.dirname(__file__), "sessions.json")

# ANSI colors
RED    = "\033[91m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"

WORK_MIN  = 25
SHORT_MIN = 5
LONG_MIN  = 15

SPINNER = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]

def beep(n=1):
    for _ in range(n):
        sys.stdout.write("\a")
        sys.stdout.flush()
        if n > 1:
            time.sleep(0.3)

def clear():
    os.system("clear")

def bar(elapsed, total, width=30):
    filled = int(width * elapsed / total)
    pct = int(100 * elapsed / total)
    b = "█" * filled + "░" * (width - filled)
    return f"[{b}] {pct:3d}%"

def fmt_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"sessions": [], "total_focus_min": 0}

def save_session(label, minutes):
    data = load_data()
    data["sessions"].append({
        "date": str(date.today()),
        "time": datetime.now().strftime("%H:%M"),
        "label": label,
        "minutes": minutes,
    })
    data["total_focus_min"] += minutes
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def stats():
    data = load_data()
    sessions = data.get("sessions", [])
    today = str(date.today())
    today_sessions = [s for s in sessions if s["date"] == today]
    today_min = sum(s["minutes"] for s in today_sessions if s["label"] == "work")
    total_min = sum(s["minutes"] for s in sessions if s["label"] == "work")
    print(f"\n{BOLD}📊 統計{RESET}")
    print(f"  今日の集中時間 : {CYAN}{today_min} 分{RESET}")
    print(f"  今日のセッション: {CYAN}{len([s for s in today_sessions if s['label']=='work'])} 回{RESET}")
    print(f"  累計集中時間   : {CYAN}{total_min} 分{RESET}")
    print(f"  累計セッション : {CYAN}{len([s for s in sessions if s['label']=='work'])} 回{RESET}")

def countdown(seconds, label, color, pomodoro_num):
    start = time.time()
    spin_i = 0
    interrupted = False

    def handle_int(sig, frame):
        nonlocal interrupted
        interrupted = True

    old = signal.signal(signal.SIGINT, handle_int)
    try:
        while True:
            elapsed = time.time() - start
            remaining = seconds - elapsed
            if remaining <= 0:
                break
            spin = SPINNER[spin_i % len(SPINNER)]
            spin_i += 1
            b = bar(elapsed, seconds)
            clear()
            print(f"\n  {BOLD}🍅 ポモドーロ #{pomodoro_num}{RESET}\n")
            print(f"  {color}{BOLD}{label}{RESET}")
            print(f"\n  {color}{BOLD}{fmt_time(remaining)}{RESET}  {DIM}残り{RESET}  {spin}")
            print(f"\n  {color}{b}{RESET}")
            print(f"\n  {DIM}Ctrl+C で中断{RESET}")
            if remaining <= 10 and int(remaining) != int(remaining + 0.1):
                beep()
            time.sleep(0.1)
            if interrupted:
                break
    finally:
        signal.signal(signal.SIGINT, old)

    return not interrupted

def run():
    clear()
    print(f"""
  {BOLD}{CYAN}🍅 Focus Timer{RESET}
  ─────────────────────────────
  {GREEN}s{RESET} スタート    {YELLOW}t{RESET} 統計    {RED}q{RESET} 終了
  """)
    choice = input("  選択 > ").strip().lower()
    if choice == "q":
        sys.exit(0)
    if choice == "t":
        stats()
        print()
        input("  Enterで戻る...")
        return

    pomodoro = 1
    while True:
        # Work
        clear()
        print(f"\n  {BOLD}🍅 ポモドーロ #{pomodoro} スタート！{RESET}")
        time.sleep(1)
        done = countdown(WORK_MIN * 60, "集中タイム", GREEN, pomodoro)
        if not done:
            print(f"\n  {YELLOW}セッションを中断しました{RESET}\n")
            break

        beep(3)
        save_session("work", WORK_MIN)

        # Break
        is_long = pomodoro % 4 == 0
        break_min = LONG_MIN if is_long else SHORT_MIN
        break_label = "長い休憩 ☕" if is_long else "短い休憩 🌿"
        clear()
        print(f"\n  {BOLD}{GREEN}✓ お疲れ様！ポモドーロ #{pomodoro} 完了{RESET}")
        time.sleep(1)
        done = countdown(break_min * 60, break_label, CYAN, pomodoro)
        if not done:
            break
        beep(2)
        save_session("break", break_min)

        clear()
        print(f"\n  {BOLD}次のポモドーロへ？ (Enter / q で終了){RESET}")
        ans = input("  > ").strip().lower()
        if ans == "q":
            break
        pomodoro += 1

    stats()
    print()

if __name__ == "__main__":
    while True:
        try:
            run()
        except (KeyboardInterrupt, EOFError):
            print(f"\n  {DIM}また明日！{RESET}\n")
            sys.exit(0)
