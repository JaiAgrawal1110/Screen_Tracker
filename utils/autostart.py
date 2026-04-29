"""
utils/autostart.py
Manages Windows startup registry entry for the Screen Time Tracker.
Allows the app to auto-launch when Windows boots.
"""

import logging
import os
import sys

logger = logging.getLogger(__name__)

# Registry key for current-user startup programs
STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "ScreenTimeTracker"


def _get_registry():
    """Import winreg (Windows only)."""
    try:
        import winreg
        return winreg
    except ImportError:
        return None


def enable_autostart() -> bool:
    """
    Add the tracker to Windows startup via the registry.
    Uses pythonw.exe (no console window) to run main.py silently.
    Returns True on success.
    """
    winreg = _get_registry()
    if winreg is None:
        logger.warning("winreg not available — autostart only works on Windows")
        return False

    try:
        # Build command: pythonw.exe <path_to_main.py>
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(pythonw):
            pythonw = sys.executable  # fallback to python.exe

        main_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "main.py"
        )
        command = f'"{pythonw}" "{main_path}" --minimized'

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, STARTUP_KEY,
            0, winreg.KEY_SET_VALUE
        )
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
        winreg.CloseKey(key)
        logger.info(f"Autostart enabled: {command}")
        return True

    except Exception as e:
        logger.error(f"Failed to enable autostart: {e}")
        return False


def disable_autostart() -> bool:
    """
    Remove the tracker from Windows startup.
    Returns True on success (or if entry didn't exist).
    """
    winreg = _get_registry()
    if winreg is None:
        return False

    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, STARTUP_KEY,
            0, winreg.KEY_SET_VALUE
        )
        try:
            winreg.DeleteValue(key, APP_NAME)
            logger.info("Autostart disabled")
        except FileNotFoundError:
            pass  # Already not present
        winreg.CloseKey(key)
        return True

    except Exception as e:
        logger.error(f"Failed to disable autostart: {e}")
        return False


def is_autostart_enabled() -> bool:
    """Check whether autostart is currently registered."""
    winreg = _get_registry()
    if winreg is None:
        return False

    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, STARTUP_KEY,
            0, winreg.KEY_READ
        )
        try:
            winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except Exception:
        return False
