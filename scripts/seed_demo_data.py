"""
scripts/seed_demo_data.py
Populates the database with realistic demo data for the past 7 days.
Useful for showcasing the dashboard without needing to track for days.

Usage:
    python scripts/seed_demo_data.py
    python scripts/seed_demo_data.py --db custom.db
    python scripts/seed_demo_data.py --days 14
"""

import argparse
import os
import random
import sys
from datetime import datetime, date, timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from database.db_manager import DatabaseManager
from utils.helpers import setup_logging

setup_logging("WARNING")  # Quiet during seeding


# ─── Demo data profiles ────────────────────────────────────────────────────

APP_SESSIONS = [
    # (app_name, window_title, min_sec, max_sec, category, weight)
    ("VS Code",         "project.py — VS Code",          60,  3600, "productive",   5),
    ("Google Chrome",   "Google Chrome",                  30,  1800, "neutral",      4),
    ("Python",          "Python 3.11 Shell",              30,   900, "productive",   3),
    ("Windows Terminal","Windows Terminal",               30,   600, "productive",   3),
    ("Slack",           "Slack",                          30,   900, "neutral",      2),
    ("Discord",         "Discord",                        60,  1200, "distracting",  2),
    ("Spotify",         "Spotify",                        60,  3600, "neutral",      2),
    ("File Explorer",   "Downloads",                      15,   300, "neutral",      2),
    ("Notepad++",       "config.txt — Notepad++",         60,   900, "productive",   1),
    ("Task Manager",    "Task Manager",                   10,   120, "neutral",      1),
    ("PyCharm",         "main.py — PyCharm",              90,  3600, "productive",   2),
    ("Word",            "Report.docx — Word",             60,  1800, "productive",   1),
    ("Excel",           "data.xlsx — Excel",              60,   900, "productive",   1),
    ("Zoom",            "Zoom Meeting",                  300,  3600, "neutral",      1),
]

CHROME_SESSIONS = [
    # (tab_name, website, domain, min_sec, max_sec, category, weight)
    ("GitHub",             "GitHub",        "github.com",        60,  1800, "productive",   5),
    ("Stack Overflow",     "Stack Overflow","stackoverflow.com",  30,   900, "productive",   5),
    ("YouTube — Video",    "YouTube",       "youtube.com",       120,  3600, "distracting",  4),
    ("Google Search",      "Google",        "google.com",         15,   300, "neutral",      4),
    ("MDN Web Docs",       "MDN Web Docs",  "developer.mozilla.org", 60, 600, "productive", 3),
    ("Reddit",             "Reddit",        "reddit.com",         60,  1200, "distracting",  2),
    ("Gmail",              "Gmail",         "gmail.com",          30,   600, "neutral",      3),
    ("Netflix",            "Netflix",       "netflix.com",       300,  5400, "distracting",  1),
    ("LinkedIn",           "LinkedIn",      "linkedin.com",       60,   900, "neutral",      2),
    ("Coursera",           "Coursera",      "coursera.org",       60,  1800, "productive",   2),
    ("LeetCode",           "LeetCode",      "leetcode.com",       60,  3600, "productive",   2),
    ("Medium",             "Medium",        "medium.com",         60,   900, "productive",   2),
    ("Twitter",            "Twitter",       "twitter.com",        30,   900, "distracting",  2),
    ("Docs Python",        "Python Docs",   "docs.python.org",    60,   600, "productive",   2),
]

IDLE_PROFILE = [
    # (min_minutes, max_minutes) per idle period
    (5, 20), (10, 30), (5, 15), (15, 45),
]


def random_weighted(items):
    """Pick an item using weight as probability."""
    population = []
    for item in items:
        population.extend([item] * item[-1])
    return random.choice(population)


def seed_day(db: DatabaseManager, day: date, seed_random: random.Random):
    """Seed a single day's worth of realistic usage data."""
    day_str = day.strftime("%Y-%m-%d")

    # Work hours: 9 AM to 7 PM with some randomness
    start_hour = seed_random.randint(8, 10)
    end_hour = seed_random.randint(17, 20)
    current = datetime(day.year, day.month, day.day, start_hour, 0, 0)
    end_of_day = datetime(day.year, day.month, day.day, end_hour, 0, 0)

    session_count = seed_random.randint(15, 40)
    idle_intervals = seed_random.randint(2, 5)
    inserted_apps = 0
    inserted_chrome = 0
    inserted_idle = 0

    for _ in range(session_count):
        if current >= end_of_day:
            break

        # Occasionally insert an idle period
        if seed_random.random() < (idle_intervals / session_count):
            idle_min, idle_max = seed_random.choice(IDLE_PROFILE)
            idle_dur = seed_random.randint(idle_min * 60, idle_max * 60)
            idle_end = current + timedelta(seconds=idle_dur)
            if idle_end < end_of_day:
                db.insert_idle_log(current, idle_end, float(idle_dur))
                current = idle_end
                inserted_idle += 1
            continue

        # App session
        profile = random_weighted(APP_SESSIONS)
        app_name, title, min_s, max_s, category, _ = profile
        duration = float(seed_random.randint(min_s, max_s))
        session_end = current + timedelta(seconds=duration)
        if session_end > end_of_day:
            session_end = end_of_day
            duration = (session_end - current).total_seconds()
        if duration > 0:
            db.insert_app_usage(app_name, title, current, session_end, duration, category)
            inserted_apps += 1

        # If it's Chrome, also add a Chrome tab session
        if "Chrome" in app_name and seed_random.random() < 0.8:
            tab_profile = random_weighted(CHROME_SESSIONS)
            t_name, website, domain, t_min, t_max, t_cat, _ = tab_profile
            t_dur = float(min(seed_random.randint(t_min, t_max), int(duration)))
            t_end = current + timedelta(seconds=t_dur)
            if t_end <= session_end and t_dur > 0:
                db.insert_chrome_tab(
                    t_name, website, domain, current, t_end, t_dur, t_cat)
                inserted_chrome += 1

        current = session_end

    db.update_daily_summary(day_str)
    return inserted_apps, inserted_chrome, inserted_idle


def main():
    parser = argparse.ArgumentParser(description="Seed demo data into the tracker database")
    parser.add_argument("--db", default="screen_time.db",
                        help="Database path (default: screen_time.db)")
    parser.add_argument("--days", type=int, default=7,
                        help="Number of past days to seed (default: 7)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducibility (default: 42)")
    args = parser.parse_args()

    db_path = args.db if os.path.isabs(args.db) else os.path.join(PROJECT_ROOT, args.db)
    rng = random.Random(args.seed)

    print(f"Seeding {args.days} days of demo data into: {db_path}")
    print("─" * 55)

    db = DatabaseManager(db_path)
    today = date.today()
    total_apps = total_chrome = total_idle = 0

    for i in range(args.days, 0, -1):
        day = today - timedelta(days=i)
        apps, chrome, idle = seed_day(db, day, rng)
        total_apps += apps
        total_chrome += chrome
        total_idle += idle
        summary = db.get_daily_summary(day.strftime("%Y-%m-%d"))
        score = summary["productivity_score"] if summary else 0
        print(
            f"  {day.strftime('%a %Y-%m-%d')}  "
            f"apps={apps:3d}  chrome={chrome:3d}  idle={idle:2d}  "
            f"score={score:5.1f}%"
        )

    # Seed a partial "today" session too
    apps, chrome, idle = seed_day(db, today, rng)
    total_apps += apps; total_chrome += chrome; total_idle += idle
    print(f"  {today.strftime('TODAY %Y-%m-%d')}  "
          f"apps={apps:3d}  chrome={chrome:3d}  idle={idle:2d}")

    print("─" * 55)
    print(f"Done! Inserted {total_apps} app sessions, "
          f"{total_chrome} Chrome tabs, {total_idle} idle periods.")
    print(f"\nNow launch the dashboard: python main.py")


if __name__ == "__main__":
    main()
