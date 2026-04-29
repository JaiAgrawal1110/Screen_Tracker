"""
notifications/notifier.py
Sends Windows desktop notifications when usage thresholds are exceeded.
Uses plyer for cross-platform notifications with win10toast as fallback.
"""

import logging
import threading
from datetime import datetime, date
from typing import Dict, Optional

logger = logging.getLogger(__name__)

try:
    from plyer import notification as plyer_notify
    PLYER = True
except ImportError:
    PLYER = False
    logger.warning("plyer not available")

try:
    from win10toast import ToastNotifier
    WIN10TOAST = True
    _toaster = ToastNotifier()
except Exception:
    WIN10TOAST = False


class Notifier:
    """
    Sends threshold-based desktop notifications.
    Tracks which notifications have already fired today to avoid spam.
    """

    APP_ICON = None  # Path to .ico file; set dynamically in main

    def __init__(self, db_manager, settings: Dict):
        self.db = db_manager
        self.settings = settings
        self._sent_today: set = set()  # Keys of notifications sent this session
        self._lock = threading.Lock()
        self._today = date.today().strftime("%Y-%m-%d")
        # Restore sent notifications from DB for today
        self._restore_sent_today()

    def _restore_sent_today(self):
        """Load already-sent notification keys from DB so we don't re-send on restart."""
        try:
            for key in ["youtube", "instagram", "netflix", "total_screen"]:
                if self.db.was_notified_today(key):
                    self._sent_today.add(key)
        except Exception as e:
            logger.warning(f"Could not restore notification state: {e}")

    # ─────────────────────────────────────────────
    # Check thresholds
    # ─────────────────────────────────────────────

    def check_all_thresholds(self, db_manager=None):
        """
        Check all configured thresholds and fire notifications as needed.
        Call this periodically (e.g., every 60 seconds).
        """
        if db_manager:
            self.db = db_manager

        # Reset daily tracking if date changed
        today = date.today().strftime("%Y-%m-%d")
        if today != self._today:
            self._today = today
            with self._lock:
                self._sent_today.clear()

        thresholds = self.settings.get("thresholds", {})
        if not self.settings.get("notifications_enabled", True):
            return

        # Per-site thresholds
        site_checks = [
            ("youtube", "youtube.com", thresholds.get("youtube_minutes", 60),
             "YouTube", "⚠️ YouTube Limit Reached"),
            ("instagram", "instagram.com", thresholds.get("instagram_minutes", 60),
             "Instagram", "⚠️ Instagram Limit Reached"),
            ("netflix", "netflix.com", thresholds.get("netflix_minutes", 90),
             "Netflix", "⚠️ Netflix Limit Reached"),
        ]

        for key, domain, limit_minutes, site_name, title in site_checks:
            self._check_site_threshold(key, domain, limit_minutes, site_name, title)

        # Total screen time
        total_limit = thresholds.get("total_screen_minutes", 120)
        self._check_total_screen_time(total_limit)

    def _check_site_threshold(self, key: str, domain: str,
                               limit_minutes: int, site_name: str, title: str):
        """Fire a notification if time on a site exceeds the limit."""
        if key in self._sent_today:
            return
        try:
            time_seconds = self.db.get_domain_time_today(domain)
            time_minutes = time_seconds / 60
            if time_minutes >= limit_minutes:
                hours = int(limit_minutes // 60)
                mins = int(limit_minutes % 60)
                if hours > 0:
                    time_str = f"{hours}h" + (f" {mins}m" if mins else "")
                else:
                    time_str = f"{mins}m"
                message = f"You've spent {time_str} on {site_name} today. Consider taking a break!"
                self._send(title, message, key)
        except Exception as e:
            logger.error(f"Threshold check error for {domain}: {e}")

    def _check_total_screen_time(self, limit_minutes: int):
        """Fire a notification if total active screen time exceeds the limit."""
        key = "total_screen"
        if key in self._sent_today:
            return
        try:
            total_seconds = self.db.get_total_active_time_today()
            total_minutes = total_seconds / 60
            if total_minutes >= limit_minutes:
                hours = int(limit_minutes // 60)
                mins = int(limit_minutes % 60)
                if hours > 0:
                    time_str = f"{hours}h" + (f" {mins}m" if mins else "")
                else:
                    time_str = f"{mins}m"
                message = (
                    f"You've been active for {time_str} today. "
                    "Time to rest your eyes! 👀"
                )
                self._send("⚠️ Screen Time Limit Reached", message, key)
        except Exception as e:
            logger.error(f"Total screen time check error: {e}")

    # ─────────────────────────────────────────────
    # Send notification
    # ─────────────────────────────────────────────

    def _send(self, title: str, message: str, key: str):
        """Send a desktop notification and log it."""
        with self._lock:
            if key in self._sent_today:
                return
            self._sent_today.add(key)

        logger.info(f"Notification [{key}]: {title} — {message}")

        # Try plyer first
        if PLYER:
            try:
                plyer_notify.notify(
                    title=title,
                    message=message,
                    app_name="Screen Time Tracker",
                    app_icon=self.APP_ICON,
                    timeout=8,
                )
                self._log_to_db(key, message)
                return
            except Exception as e:
                logger.warning(f"plyer notification failed: {e}")

        # Fallback to win10toast
        if WIN10TOAST:
            try:
                threading.Thread(
                    target=lambda: _toaster.show_toast(
                        title, message, duration=8, threaded=False
                    ),
                    daemon=True,
                ).start()
                self._log_to_db(key, message)
                return
            except Exception as e:
                logger.warning(f"win10toast notification failed: {e}")

        logger.warning("No notification backend available — notification not shown")

    def _log_to_db(self, key: str, message: str):
        """Persist notification record to database."""
        try:
            self.db.log_notification(key, message)
        except Exception as e:
            logger.error(f"Failed to log notification: {e}")

    # ─────────────────────────────────────────────
    # Manual notification
    # ─────────────────────────────────────────────

    def send_custom(self, title: str, message: str):
        """Send a one-off custom notification (not rate-limited)."""
        self._send(title, message, key=f"custom_{datetime.now().timestamp()}")
