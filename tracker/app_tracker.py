"""
tracker/app_tracker.py
Tracks the currently active application window every second.
Uses win32gui + win32process on Windows (falls back to mock on other OS).
"""

import logging
import threading
import time
from datetime import datetime
from typing import Optional, Callable, Dict, Tuple

logger = logging.getLogger(__name__)

# Try importing Windows-specific libraries
try:
    import win32gui
    import win32process
    import psutil
    WINDOWS = True
except ImportError:
    WINDOWS = False
    logger.warning("win32gui/win32process not available — running in mock mode")


class AppTracker:
    """
    Continuously polls the active window every N seconds and records
    usage sessions to the database via a callback.
    """

    def __init__(
        self,
        on_session_end: Callable[[str, str, datetime, datetime, float, str], None],
        interval: float = 1.0,
        settings: Dict = None,
    ):
        """
        Args:
            on_session_end: Callback(app_name, window_title, start, end, duration, category)
            interval:       Polling interval in seconds
            settings:       Loaded settings dict
        """
        self.on_session_end = on_session_end
        self.interval = interval
        self.settings = settings or {}

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._is_idle = False

        # Current session state
        self._current_app: Optional[str] = None
        self._current_title: Optional[str] = None
        self._current_category: str = "neutral"
        self._session_start: Optional[datetime] = None

    # ─────────────────────────────────────────────
    # Public control
    # ─────────────────────────────────────────────

    def start(self):
        """Start tracking in a background thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True, name="AppTracker")
        self._thread.start()
        logger.info("AppTracker started")

    def stop(self):
        """Stop tracking and flush the current session."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        self._flush_session()
        logger.info("AppTracker stopped")

    def set_idle(self, idle: bool):
        """Called by IdleDetector to pause/resume tracking."""
        if idle and not self._is_idle:
            logger.debug("AppTracker: system went idle — flushing current session")
            self._flush_session()
        elif not idle and self._is_idle:
            logger.debug("AppTracker: system active again — starting new session")
        self._is_idle = idle

    # ─────────────────────────────────────────────
    # Internal loop
    # ─────────────────────────────────────────────

    def _run(self):
        while self._running:
            try:
                if not self._is_idle:
                    self._poll()
            except Exception as e:
                logger.error(f"AppTracker poll error: {e}", exc_info=True)
            time.sleep(self.interval)

    def _poll(self):
        """Sample the active window and detect session changes."""
        app_name, window_title = self._get_active_window()

        if app_name != self._current_app or window_title != self._current_title:
            # Window changed — flush old session
            self._flush_session()
            # Begin new session
            self._current_app = app_name
            self._current_title = window_title
            self._current_category = self._classify(app_name)
            self._session_start = datetime.now()
            logger.debug(f"New session: {app_name} | {window_title}")

    def _flush_session(self):
        """End the current session and fire the callback."""
        if self._current_app and self._session_start:
            end_time = datetime.now()
            duration = (end_time - self._session_start).total_seconds()
            if duration >= 1.0:  # Ignore sub-second blips
                try:
                    self.on_session_end(
                        self._current_app,
                        self._current_title or "",
                        self._session_start,
                        end_time,
                        duration,
                        self._current_category,
                    )
                except Exception as e:
                    logger.error(f"on_session_end callback error: {e}")
        self._current_app = None
        self._current_title = None
        self._session_start = None

    # ─────────────────────────────────────────────
    # Windows API helpers
    # ─────────────────────────────────────────────

    def _get_active_window(self) -> Tuple[str, str]:
        """Return (app_name, window_title) of the currently active window."""
        if not WINDOWS:
            return self._mock_window()

        try:
            hwnd = win32gui.GetForegroundWindow()
            window_title = win32gui.GetWindowText(hwnd)

            # Get process name from PID
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                proc = psutil.Process(pid)
                process_name = proc.name().replace(".exe", "")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                process_name = "Unknown"

            from utils.helpers import extract_app_name
            app_name = extract_app_name(window_title, process_name)
            return app_name, window_title

        except Exception as e:
            logger.debug(f"get_active_window error: {e}")
            return "Unknown", ""

    def _mock_window(self) -> Tuple[str, str]:
        """Return simulated window data for non-Windows environments."""
        import random
        apps = [
            ("VS Code", "main.py - screen_time_tracker - VS Code"),
            ("Google Chrome", "GitHub - Google Chrome"),
            ("Google Chrome", "Stack Overflow - Google Chrome"),
            ("Python", "Python 3.11.0 Shell"),
            ("File Explorer", "This PC"),
        ]
        return random.choice(apps)

    def _classify(self, app_name: str) -> str:
        """Classify app as productive/distracting/neutral."""
        from utils.helpers import classify_app
        return classify_app(app_name, self.settings)

    # ─────────────────────────────────────────────
    # Properties
    # ─────────────────────────────────────────────

    @property
    def current_app(self) -> Optional[str]:
        return self._current_app

    @property
    def current_title(self) -> Optional[str]:
        return self._current_title

    @property
    def is_running(self) -> bool:
        return self._running
