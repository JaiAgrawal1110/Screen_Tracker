"""
tracker/chrome_tracker.py
Tracks active Chrome tab by parsing the window title of the foreground
Chrome window. Fires a callback when the active tab changes.
"""

import logging
import threading
import time
from datetime import datetime
from typing import Optional, Callable, Dict, Tuple

logger = logging.getLogger(__name__)

try:
    import win32gui
    import win32process
    import psutil
    WINDOWS = True
except ImportError:
    WINDOWS = False
    logger.warning("win32gui not available — Chrome tracker running in mock mode")

CHROME_PROCESS_NAMES = {"chrome", "chromium", "chrome.exe", "chromium.exe"}


class ChromeTracker:
    """
    Monitors the active Chrome tab by polling the foreground window title.
    Detects tab switches and records time spent per tab.
    """

    def __init__(
        self,
        on_tab_end: Callable[[str, str, str, datetime, datetime, float, str], None],
        interval: float = 1.0,
        settings: Dict = None,
    ):
        """
        Args:
            on_tab_end: Callback(tab_name, website, domain, start, end, duration, category)
            interval:   Polling interval in seconds
            settings:   Loaded settings dict
        """
        self.on_tab_end = on_tab_end
        self.interval = interval
        self.settings = settings or {}

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._is_idle = False

        # Current tab session
        self._current_tab_name: Optional[str] = None
        self._current_website: Optional[str] = None
        self._current_domain: Optional[str] = None
        self._current_category: str = "neutral"
        self._session_start: Optional[datetime] = None
        self._chrome_active = False

    # ─────────────────────────────────────────────
    # Public control
    # ─────────────────────────────────────────────

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="ChromeTracker"
        )
        self._thread.start()
        logger.info("ChromeTracker started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        self._flush_session()
        logger.info("ChromeTracker stopped")

    def set_idle(self, idle: bool):
        if idle and not self._is_idle:
            self._flush_session()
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
                logger.error(f"ChromeTracker poll error: {e}", exc_info=True)
            time.sleep(self.interval)

    def _poll(self):
        """Sample foreground window; if Chrome, extract active tab info."""
        result = self._get_chrome_tab()

        if result is None:
            # Chrome is not the foreground window
            if self._chrome_active:
                self._flush_session()
                self._chrome_active = False
            return

        tab_name, website, domain = result
        self._chrome_active = True

        if tab_name != self._current_tab_name or domain != self._current_domain:
            self._flush_session()
            self._current_tab_name = tab_name
            self._current_website = website
            self._current_domain = domain
            self._current_category = self._classify(domain)
            self._session_start = datetime.now()
            logger.debug(f"Chrome tab: {tab_name} | {domain}")

    def _flush_session(self):
        """End current tab session and fire callback."""
        if (
            self._current_tab_name
            and self._session_start
            and self._chrome_active
        ):
            end_time = datetime.now()
            duration = (end_time - self._session_start).total_seconds()
            if duration >= 1.0:
                try:
                    self.on_tab_end(
                        self._current_tab_name,
                        self._current_website or "",
                        self._current_domain or "",
                        self._session_start,
                        end_time,
                        duration,
                        self._current_category,
                    )
                except Exception as e:
                    logger.error(f"on_tab_end callback error: {e}")

        self._current_tab_name = None
        self._current_website = None
        self._current_domain = None
        self._session_start = None

    # ─────────────────────────────────────────────
    # Windows API helpers
    # ─────────────────────────────────────────────

    def _get_chrome_tab(self) -> Optional[Tuple[str, str, str]]:
        """
        Return (tab_name, website, domain) if Chrome is the foreground window,
        else None.
        """
        if not WINDOWS:
            return self._mock_chrome_tab()

        try:
            hwnd = win32gui.GetForegroundWindow()
            window_title = win32gui.GetWindowText(hwnd)

            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                proc = psutil.Process(pid)
                proc_name = proc.name().lower()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                return None

            is_chrome = any(name in proc_name for name in CHROME_PROCESS_NAMES)
            if not is_chrome:
                return None

            # Must look like a Chrome window title
            if not any(
                window_title.endswith(s)
                for s in [" - Google Chrome", " - Chromium", " - Chrome"]
            ):
                return None

            from utils.helpers import parse_chrome_title
            tab_name, website, domain = parse_chrome_title(window_title)
            return tab_name, website, domain

        except Exception as e:
            logger.debug(f"get_chrome_tab error: {e}")
            return None

    def _mock_chrome_tab(self) -> Optional[Tuple[str, str, str]]:
        """Simulate Chrome tab data for non-Windows environments."""
        import random
        tabs = [
            ("Home", "YouTube", "youtube.com"),
            ("Explore · GitHub", "GitHub", "github.com"),
            ("Stack Overflow - Where Developers Learn", "Stack Overflow", "stackoverflow.com"),
            (None, None, None),  # Chrome not active
            ("Netflix", "Netflix", "netflix.com"),
        ]
        result = random.choice(tabs)
        return None if result[0] is None else result

    def _classify(self, domain: str) -> str:
        from utils.helpers import classify_website
        return classify_website(domain, self.settings)

    # ─────────────────────────────────────────────
    # Properties
    # ─────────────────────────────────────────────

    @property
    def current_tab(self) -> Optional[str]:
        return self._current_tab_name

    @property
    def current_domain(self) -> Optional[str]:
        return self._current_domain

    @property
    def is_chrome_active(self) -> bool:
        return self._chrome_active

    @property
    def is_running(self) -> bool:
        return self._running
