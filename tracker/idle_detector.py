"""
tracker/idle_detector.py
Detects keyboard/mouse inactivity using pynput (cross-platform) or
win32api.GetLastInputInfo() on Windows.
Fires callbacks when system transitions to/from idle state.
"""

import logging
import threading
import time
from datetime import datetime
from typing import Callable, Optional, Dict

logger = logging.getLogger(__name__)

try:
    import ctypes
    import ctypes.wintypes
    WINDOWS = True
except ImportError:
    WINDOWS = False

try:
    from pynput import mouse, keyboard as pynput_keyboard
    PYNPUT = True
except ImportError:
    PYNPUT = False
    logger.warning("pynput not available — will use win32 idle detection fallback")


class IdleDetector:
    """
    Monitors user activity and fires callbacks when idle state changes.

    Strategy (Windows):
      1. Primary: win32api.GetLastInputInfo() — most reliable on Windows
      2. Fallback: pynput listener to track last activity timestamp
    """

    def __init__(
        self,
        on_idle_start: Callable[[datetime], None],
        on_idle_end: Callable[[datetime, float], None],
        idle_timeout: int = 300,
        check_interval: float = 5.0,
    ):
        """
        Args:
            on_idle_start:  Called when system becomes idle (receives idle_start time)
            on_idle_end:    Called when system becomes active (receives idle_end time, duration)
            idle_timeout:   Seconds of inactivity before marking as idle
            check_interval: How often to check idle state (seconds)
        """
        self.on_idle_start = on_idle_start
        self.on_idle_end = on_idle_end
        self.idle_timeout = idle_timeout
        self.check_interval = check_interval

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._is_idle = False
        self._idle_start: Optional[datetime] = None
        self._last_activity = time.time()

        # pynput listeners (fallback)
        self._mouse_listener = None
        self._keyboard_listener = None

    # ─────────────────────────────────────────────
    # Public control
    # ─────────────────────────────────────────────

    def start(self):
        if self._running:
            return
        self._running = True

        # Start pynput as activity reset mechanism (if available)
        if PYNPUT and not WINDOWS:
            self._start_pynput_listeners()

        self._thread = threading.Thread(
            target=self._monitor_loop, daemon=True, name="IdleDetector"
        )
        self._thread.start()
        logger.info(
            f"IdleDetector started (timeout={self.idle_timeout}s, "
            f"win32={'yes' if WINDOWS else 'no'}, "
            f"pynput={'yes' if PYNPUT else 'no'})"
        )

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=10)
        self._stop_pynput_listeners()
        logger.info("IdleDetector stopped")

    # ─────────────────────────────────────────────
    # Monitor loop
    # ─────────────────────────────────────────────

    def _monitor_loop(self):
        while self._running:
            try:
                idle_seconds = self._get_idle_seconds()
                self._evaluate_idle_state(idle_seconds)
            except Exception as e:
                logger.error(f"IdleDetector monitor error: {e}", exc_info=True)
            time.sleep(self.check_interval)

    def _evaluate_idle_state(self, idle_seconds: float):
        """Transition between idle/active states based on idle duration."""
        if idle_seconds >= self.idle_timeout and not self._is_idle:
            # Transition → IDLE
            self._is_idle = True
            self._idle_start = datetime.now()
            logger.info(f"System IDLE (inactive for {idle_seconds:.0f}s)")
            try:
                self.on_idle_start(self._idle_start)
            except Exception as e:
                logger.error(f"on_idle_start callback error: {e}")

        elif idle_seconds < self.idle_timeout and self._is_idle:
            # Transition → ACTIVE
            idle_end = datetime.now()
            duration = (
                (idle_end - self._idle_start).total_seconds()
                if self._idle_start
                else 0
            )
            self._is_idle = False
            logger.info(f"System ACTIVE again (was idle for {duration:.0f}s)")
            try:
                self.on_idle_end(idle_end, duration)
            except Exception as e:
                logger.error(f"on_idle_end callback error: {e}")
            self._idle_start = None

    # ─────────────────────────────────────────────
    # Idle time measurement
    # ─────────────────────────────────────────────

    def _get_idle_seconds(self) -> float:
        """Return seconds since last user input."""
        if WINDOWS:
            return self._win32_idle_seconds()
        else:
            return self._pynput_idle_seconds()

    def _win32_idle_seconds(self) -> float:
        """
        Use GetLastInputInfo to get milliseconds since last input on Windows.
        """
        try:
            class LASTINPUTINFO(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

            lii = LASTINPUTINFO()
            lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
            if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
                millis_since_boot = ctypes.windll.kernel32.GetTickCount()
                idle_millis = millis_since_boot - lii.dwTime
                return idle_millis / 1000.0
        except Exception as e:
            logger.debug(f"win32 idle detection error: {e}")
        return 0.0

    def _pynput_idle_seconds(self) -> float:
        """Calculate idle time from last pynput activity timestamp."""
        return time.time() - self._last_activity

    # ─────────────────────────────────────────────
    # pynput listeners (non-Windows fallback)
    # ─────────────────────────────────────────────

    def _start_pynput_listeners(self):
        if not PYNPUT:
            return
        try:
            def on_activity(*args, **kwargs):
                self._last_activity = time.time()

            self._mouse_listener = mouse.Listener(
                on_move=on_activity,
                on_click=on_activity,
                on_scroll=on_activity,
            )
            self._keyboard_listener = pynput_keyboard.Listener(
                on_press=on_activity
            )
            self._mouse_listener.start()
            self._keyboard_listener.start()
            logger.debug("pynput listeners started")
        except Exception as e:
            logger.warning(f"Could not start pynput listeners: {e}")

    def _stop_pynput_listeners(self):
        try:
            if self._mouse_listener:
                self._mouse_listener.stop()
            if self._keyboard_listener:
                self._keyboard_listener.stop()
        except Exception as e:
            logger.debug(f"pynput stop error: {e}")

    # ─────────────────────────────────────────────
    # Properties
    # ─────────────────────────────────────────────

    @property
    def is_idle(self) -> bool:
        return self._is_idle

    @property
    def idle_since(self) -> Optional[datetime]:
        return self._idle_start
