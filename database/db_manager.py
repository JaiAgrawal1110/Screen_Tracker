"""
database/db_manager.py
Manages all SQLite database operations for the Screen Time Tracker.
"""

import sqlite3
import logging
import os
from datetime import datetime, date
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Handles all database operations using SQLite."""

    def __init__(self, db_path: str = "screen_time.db"):
        self.db_path = db_path
        self._ensure_db_directory()
        self.init_database()
        logger.info(f"Database initialized at: {db_path}")

    def _ensure_db_directory(self):
        """Create database directory if it doesn't exist."""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def init_database(self):
        """Initialize all database tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Apps usage table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS apps_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    app_name TEXT NOT NULL,
                    window_title TEXT,
                    start_time DATETIME NOT NULL,
                    end_time DATETIME,
                    duration REAL DEFAULT 0,
                    category TEXT DEFAULT 'unknown',
                    date TEXT NOT NULL
                )
            """)

            # Chrome tabs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chrome_tabs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tab_name TEXT NOT NULL,
                    website TEXT,
                    domain TEXT,
                    start_time DATETIME NOT NULL,
                    end_time DATETIME,
                    duration REAL DEFAULT 0,
                    category TEXT DEFAULT 'unknown',
                    date TEXT NOT NULL
                )
            """)

            # Idle log table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS idle_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idle_start DATETIME NOT NULL,
                    idle_end DATETIME,
                    duration REAL DEFAULT 0,
                    date TEXT NOT NULL
                )
            """)

            # Daily summary table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_summary (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT UNIQUE NOT NULL,
                    total_active_time REAL DEFAULT 0,
                    total_idle_time REAL DEFAULT 0,
                    total_chrome_time REAL DEFAULT 0,
                    productive_time REAL DEFAULT 0,
                    distracting_time REAL DEFAULT 0,
                    productivity_score REAL DEFAULT 0,
                    top_app TEXT,
                    top_website TEXT,
                    updated_at DATETIME
                )
            """)

            # Notifications log table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notifications_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    notification_type TEXT,
                    message TEXT,
                    triggered_at DATETIME,
                    date TEXT
                )
            """)

            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_apps_date ON apps_usage(date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_chrome_date ON chrome_tabs(date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_idle_date ON idle_log(date)")

            conn.commit()
            logger.info("Database tables initialized successfully")

    # ─────────────────────────────────────────────
    # App Usage Methods
    # ─────────────────────────────────────────────

    def insert_app_usage(self, app_name: str, window_title: str,
                         start_time: datetime, end_time: datetime,
                         duration: float, category: str = "unknown") -> int:
        """Insert a new app usage record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO apps_usage
                    (app_name, window_title, start_time, end_time, duration, category, date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                app_name, window_title,
                start_time.isoformat(), end_time.isoformat(),
                duration, category,
                start_time.strftime("%Y-%m-%d")
            ))
            return cursor.lastrowid

    def get_app_usage_today(self) -> List[Dict]:
        """Get all app usage for today."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT app_name,
                       SUM(duration) as total_duration,
                       COUNT(*) as session_count,
                       category
                FROM apps_usage
                WHERE date = ?
                GROUP BY app_name
                ORDER BY total_duration DESC
            """, (today,))
            return [dict(row) for row in cursor.fetchall()]

    def get_app_usage_by_date(self, target_date: str) -> List[Dict]:
        """Get app usage for a specific date."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT app_name,
                       SUM(duration) as total_duration,
                       COUNT(*) as session_count,
                       category
                FROM apps_usage
                WHERE date = ?
                GROUP BY app_name
                ORDER BY total_duration DESC
            """, (target_date,))
            return [dict(row) for row in cursor.fetchall()]

    def get_app_usage_range(self, start_date: str, end_date: str) -> List[Dict]:
        """Get app usage across a date range."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT app_name, date,
                       SUM(duration) as total_duration,
                       category
                FROM apps_usage
                WHERE date BETWEEN ? AND ?
                GROUP BY app_name, date
                ORDER BY date, total_duration DESC
            """, (start_date, end_date))
            return [dict(row) for row in cursor.fetchall()]

    def get_hourly_app_usage_today(self) -> List[Dict]:
        """Get hourly breakdown of app usage today."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT strftime('%H', start_time) as hour,
                       SUM(duration) as total_duration
                FROM apps_usage
                WHERE date = ?
                GROUP BY hour
                ORDER BY hour
            """, (today,))
            return [dict(row) for row in cursor.fetchall()]

    # ─────────────────────────────────────────────
    # Chrome Tab Methods
    # ─────────────────────────────────────────────

    def insert_chrome_tab(self, tab_name: str, website: str, domain: str,
                          start_time: datetime, end_time: datetime,
                          duration: float, category: str = "unknown") -> int:
        """Insert a new Chrome tab usage record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO chrome_tabs
                    (tab_name, website, domain, start_time, end_time, duration, category, date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                tab_name, website, domain,
                start_time.isoformat(), end_time.isoformat(),
                duration, category,
                start_time.strftime("%Y-%m-%d")
            ))
            return cursor.lastrowid

    def get_chrome_tabs_today(self) -> List[Dict]:
        """Get all Chrome tab usage for today."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT domain,
                       SUM(duration) as total_duration,
                       COUNT(*) as visit_count,
                       category
                FROM chrome_tabs
                WHERE date = ?
                GROUP BY domain
                ORDER BY total_duration DESC
            """, (today,))
            return [dict(row) for row in cursor.fetchall()]

    def get_chrome_tabs_by_date(self, target_date: str) -> List[Dict]:
        """Get Chrome tab usage for a specific date."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT domain,
                       SUM(duration) as total_duration,
                       COUNT(*) as visit_count,
                       category
                FROM chrome_tabs
                WHERE date = ?
                GROUP BY domain
                ORDER BY total_duration DESC
            """, (target_date,))
            return [dict(row) for row in cursor.fetchall()]

    def get_domain_time_today(self, domain: str) -> float:
        """Get total time spent on a specific domain today."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) as total
                FROM chrome_tabs
                WHERE date = ? AND domain LIKE ?
            """, (today, f"%{domain}%"))
            row = cursor.fetchone()
            return row["total"] if row else 0.0

    # ─────────────────────────────────────────────
    # Idle Log Methods
    # ─────────────────────────────────────────────

    def insert_idle_log(self, idle_start: datetime, idle_end: datetime,
                        duration: float) -> int:
        """Insert an idle period record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO idle_log (idle_start, idle_end, duration, date)
                VALUES (?, ?, ?, ?)
            """, (
                idle_start.isoformat(), idle_end.isoformat(),
                duration, idle_start.strftime("%Y-%m-%d")
            ))
            return cursor.lastrowid

    def get_idle_time_today(self) -> float:
        """Get total idle time for today in seconds."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) as total
                FROM idle_log
                WHERE date = ?
            """, (today,))
            row = cursor.fetchone()
            return row["total"] if row else 0.0

    # ─────────────────────────────────────────────
    # Daily Summary Methods
    # ─────────────────────────────────────────────

    def update_daily_summary(self, target_date: str = None):
        """Recalculate and update the daily summary for a given date."""
        if target_date is None:
            target_date = date.today().strftime("%Y-%m-%d")

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Total active app time
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM apps_usage WHERE date = ?
            """, (target_date,))
            total_active = cursor.fetchone()[0]

            # Total idle time
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM idle_log WHERE date = ?
            """, (target_date,))
            total_idle = cursor.fetchone()[0]

            # Total Chrome time
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM chrome_tabs WHERE date = ?
            """, (target_date,))
            total_chrome = cursor.fetchone()[0]

            # Productive time
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM apps_usage
                WHERE date = ? AND category = 'productive'
            """, (target_date,))
            productive_time = cursor.fetchone()[0]

            # Distracting time
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM apps_usage
                WHERE date = ? AND category = 'distracting'
            """, (target_date,))
            distracting_time = cursor.fetchone()[0]

            # Also add chrome distracting time
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM chrome_tabs
                WHERE date = ? AND category = 'distracting'
            """, (target_date,))
            distracting_time += cursor.fetchone()[0]

            # Productivity score
            productivity_score = 0.0
            if total_active > 0:
                productivity_score = (productive_time / total_active) * 100

            # Top app
            cursor.execute("""
                SELECT app_name FROM apps_usage WHERE date = ?
                GROUP BY app_name ORDER BY SUM(duration) DESC LIMIT 1
            """, (target_date,))
            row = cursor.fetchone()
            top_app = row[0] if row else None

            # Top website
            cursor.execute("""
                SELECT domain FROM chrome_tabs WHERE date = ?
                GROUP BY domain ORDER BY SUM(duration) DESC LIMIT 1
            """, (target_date,))
            row = cursor.fetchone()
            top_website = row[0] if row else None

            # Upsert daily summary
            cursor.execute("""
                INSERT INTO daily_summary
                    (date, total_active_time, total_idle_time, total_chrome_time,
                     productive_time, distracting_time, productivity_score,
                     top_app, top_website, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    total_active_time = excluded.total_active_time,
                    total_idle_time = excluded.total_idle_time,
                    total_chrome_time = excluded.total_chrome_time,
                    productive_time = excluded.productive_time,
                    distracting_time = excluded.distracting_time,
                    productivity_score = excluded.productivity_score,
                    top_app = excluded.top_app,
                    top_website = excluded.top_website,
                    updated_at = excluded.updated_at
            """, (
                target_date, total_active, total_idle, total_chrome,
                productive_time, distracting_time, productivity_score,
                top_app, top_website, datetime.now().isoformat()
            ))

    def get_daily_summary(self, target_date: str = None) -> Optional[Dict]:
        """Get the daily summary for a given date."""
        if target_date is None:
            target_date = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM daily_summary WHERE date = ?", (target_date,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_weekly_summary(self) -> List[Dict]:
        """Get daily summaries for the last 7 days."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM daily_summary
                ORDER BY date DESC LIMIT 7
            """)
            return [dict(row) for row in cursor.fetchall()]

    # ─────────────────────────────────────────────
    # Notifications Log
    # ─────────────────────────────────────────────

    def log_notification(self, notification_type: str, message: str):
        """Log a sent notification."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now()
            cursor.execute("""
                INSERT INTO notifications_log (notification_type, message, triggered_at, date)
                VALUES (?, ?, ?, ?)
            """, (notification_type, message, now.isoformat(), now.strftime("%Y-%m-%d")))

    def was_notified_today(self, notification_type: str) -> bool:
        """Check if a specific notification was already sent today."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM notifications_log
                WHERE date = ? AND notification_type = ?
            """, (today, notification_type))
            count = cursor.fetchone()[0]
            return count > 0

    # ─────────────────────────────────────────────
    # Export / Report Helpers
    # ─────────────────────────────────────────────

    def get_all_apps_raw(self, target_date: str) -> List[Dict]:
        """Get raw app usage records for a date (for CSV export)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM apps_usage WHERE date = ? ORDER BY start_time
            """, (target_date,))
            return [dict(row) for row in cursor.fetchall()]

    def get_all_chrome_raw(self, target_date: str) -> List[Dict]:
        """Get raw Chrome tab records for a date (for CSV export)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM chrome_tabs WHERE date = ? ORDER BY start_time
            """, (target_date,))
            return [dict(row) for row in cursor.fetchall()]

    def get_total_active_time_today(self) -> float:
        """Get total active time (non-idle) for today in seconds."""
        today = date.today().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) FROM apps_usage WHERE date = ?
            """, (today,))
            return cursor.fetchone()[0]
