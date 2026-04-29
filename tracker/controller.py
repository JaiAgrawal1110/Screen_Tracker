"""
tracker/controller.py
Orchestrates AppTracker, ChromeTracker, IdleDetector, and Notifier.
Provides a clean start/stop/update interface used by the GUI.
"""

import logging
import threading
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class TrackerController:
    """
    High-level controller that wires together:
    - AppTracker      (active window monitoring)
    - ChromeTracker   (active Chrome tab monitoring)
    - IdleDetector    (keyboard/mouse inactivity)
    - Notifier        (threshold-based alerts)
    - DatabaseManager (persistence)
    """

    NOTIFICATION_CHECK_INTERVAL = 60  # seconds

    def __init__(self, db_manager, settings: Dict):
        self.db = db_manager
        self.settings = settings
        self._running = False

        # Lazy-initialised sub-components
        self._app_tracker    = None
        self._chrome_tracker = None
        self._idle_detector  = None
        self._notifier       = None

        # Notification timer thread
        self._notif_timer: Optional[threading.Timer] = None

    # ─────────────────────────────────────────────
    # Lifecycle
    # ─────────────────────────────────────────────

    def start(self):
        if self._running:
            logger.warning("TrackerController is already running")
            return
        self._running = True
        logger.info("TrackerController starting…")

        self._init_components()
        self._app_tracker.start()
        self._chrome_tracker.start()
        self._idle_detector.start()
        self._schedule_notification_check()
        logger.info("TrackerController started")

    def stop(self):
        if not self._running:
            return
        self._running = False
        logger.info("TrackerController stopping…")

        if self._notif_timer:
            self._notif_timer.cancel()

        if self._app_tracker:
            self._app_tracker.stop()
        if self._chrome_tracker:
            self._chrome_tracker.stop()
        if self._idle_detector:
            self._idle_detector.stop()

        # Final DB summary update
        try:
            self.db.update_daily_summary()
        except Exception as e:
            logger.error(f"Final summary update failed: {e}")

        logger.info("TrackerController stopped")

    def update_settings(self, new_settings: Dict):
        """Apply new settings at runtime."""
        self.settings = new_settings
        if self._idle_detector:
            self._idle_detector.idle_timeout = new_settings.get(
                "idle_timeout_seconds", 300)
        if self._notifier:
            self._notifier.settings = new_settings
        logger.info("TrackerController settings updated")

    # ─────────────────────────────────────────────
    # Private initialisation
    # ─────────────────────────────────────────────

    def _init_components(self):
        from tracker.app_tracker import AppTracker
        from tracker.chrome_tracker import ChromeTracker
        from tracker.idle_detector import IdleDetector
        from notifications.notifier import Notifier

        self._app_tracker = AppTracker(
            on_session_end=self._on_app_session_end,
            interval=self.settings.get("tracking_interval_seconds", 1),
            settings=self.settings,
        )
        self._chrome_tracker = ChromeTracker(
            on_tab_end=self._on_chrome_tab_end,
            interval=self.settings.get("tracking_interval_seconds", 1),
            settings=self.settings,
        )
        self._idle_detector = IdleDetector(
            on_idle_start=self._on_idle_start,
            on_idle_end=self._on_idle_end,
            idle_timeout=self.settings.get("idle_timeout_seconds", 300),
        )
        self._notifier = Notifier(self.db, self.settings)

    # ─────────────────────────────────────────────
    # Callbacks
    # ─────────────────────────────────────────────

    def _on_app_session_end(self, app_name: str, window_title: str,
                             start: datetime, end: datetime,
                             duration: float, category: str):
        """Persist completed app session to database."""
        try:
            self.db.insert_app_usage(
                app_name, window_title, start, end, duration, category)
            logger.debug(f"App session saved: {app_name} ({duration:.1f}s)")
        except Exception as e:
            logger.error(f"Failed to save app session: {e}")

    def _on_chrome_tab_end(self, tab_name: str, website: str, domain: str,
                            start: datetime, end: datetime,
                            duration: float, category: str):
        """Persist completed Chrome tab session to database."""
        try:
            self.db.insert_chrome_tab(
                tab_name, website, domain, start, end, duration, category)
            logger.debug(f"Chrome tab saved: {domain} ({duration:.1f}s)")
        except Exception as e:
            logger.error(f"Failed to save Chrome tab: {e}")

    def _on_idle_start(self, idle_start: datetime):
        """Notify trackers that the user is idle."""
        logger.info(f"Idle started at {idle_start.strftime('%H:%M:%S')}")
        if self._app_tracker:
            self._app_tracker.set_idle(True)
        if self._chrome_tracker:
            self._chrome_tracker.set_idle(True)

    def _on_idle_end(self, idle_end: datetime, duration: float):
        """Log idle period and resume tracking."""
        logger.info(f"Idle ended — duration: {duration:.0f}s")
        try:
            idle_start = datetime(
                idle_end.year, idle_end.month, idle_end.day,
                idle_end.hour, idle_end.minute, idle_end.second
            )
            from datetime import timedelta
            idle_start = idle_end - timedelta(seconds=duration)
            self.db.insert_idle_log(idle_start, idle_end, duration)
        except Exception as e:
            logger.error(f"Failed to save idle log: {e}")

        if self._app_tracker:
            self._app_tracker.set_idle(False)
        if self._chrome_tracker:
            self._chrome_tracker.set_idle(False)

    # ─────────────────────────────────────────────
    # Notification scheduling
    # ─────────────────────────────────────────────

    def _schedule_notification_check(self):
        """Schedule periodic notification threshold checks."""
        if not self._running:
            return
        try:
            if self._notifier:
                self._notifier.check_all_thresholds()
        except Exception as e:
            logger.error(f"Notification check error: {e}")
        finally:
            if self._running:
                self._notif_timer = threading.Timer(
                    self.NOTIFICATION_CHECK_INTERVAL,
                    self._schedule_notification_check,
                )
                self._notif_timer.daemon = True
                self._notif_timer.start()

    # ─────────────────────────────────────────────
    # Properties
    # ─────────────────────────────────────────────

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def current_app(self) -> Optional[str]:
        return self._app_tracker.current_app if self._app_tracker else None

    @property
    def current_tab(self) -> Optional[str]:
        return self._chrome_tracker.current_tab if self._chrome_tracker else None

    @property
    def is_idle(self) -> bool:
        return self._idle_detector.is_idle if self._idle_detector else False
