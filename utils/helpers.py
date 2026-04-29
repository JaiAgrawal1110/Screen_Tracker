"""
utils/helpers.py
Utility functions used across the Screen Time Tracker project.
"""

import json
import logging
import os
import re
from datetime import datetime, timedelta
from typing import Optional, Dict, Tuple
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Settings / Config
# ─────────────────────────────────────────────────────────────

_settings_cache: Optional[Dict] = None
_settings_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                               "config", "settings.json")


def load_settings() -> Dict:
    """Load application settings from JSON config file."""
    global _settings_cache
    if _settings_cache is not None:
        return _settings_cache
    try:
        with open(_settings_path, "r", encoding="utf-8") as f:
            _settings_cache = json.load(f)
            logger.debug("Settings loaded successfully")
            return _settings_cache
    except FileNotFoundError:
        logger.warning(f"Settings file not found at {_settings_path}, using defaults")
        return _get_default_settings()
    except json.JSONDecodeError as e:
        logger.error(f"Invalid settings JSON: {e}")
        return _get_default_settings()


def save_settings(settings: Dict) -> bool:
    """Save settings back to the JSON config file."""
    global _settings_cache
    try:
        os.makedirs(os.path.dirname(_settings_path), exist_ok=True)
        with open(_settings_path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4)
        _settings_cache = settings
        logger.info("Settings saved successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to save settings: {e}")
        return False


def invalidate_settings_cache():
    """Force reload of settings on next access."""
    global _settings_cache
    _settings_cache = None


def _get_default_settings() -> Dict:
    return {
        "thresholds": {
            "youtube_minutes": 60,
            "instagram_minutes": 60,
            "total_screen_minutes": 120
        },
        "idle_timeout_seconds": 300,
        "tracking_interval_seconds": 1,
        "notifications_enabled": True,
        "productive_apps": ["Code", "PyCharm", "python"],
        "productive_websites": ["github.com", "stackoverflow.com"],
        "distracting_apps": [],
        "distracting_websites": ["youtube.com", "instagram.com", "netflix.com"],
        "database_path": "screen_time.db"
    }


# ─────────────────────────────────────────────────────────────
# Time Formatting
# ─────────────────────────────────────────────────────────────

def format_duration(seconds: float) -> str:
    """Convert seconds to a human-readable string (e.g. '1h 23m 45s')."""
    if seconds < 0:
        seconds = 0
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"


def format_duration_short(seconds: float) -> str:
    """Short format: '1:23:45' or '23:45'."""
    if seconds < 0:
        seconds = 0
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def seconds_to_minutes(seconds: float) -> float:
    """Convert seconds to minutes, rounded to 2 decimal places."""
    return round(seconds / 60, 2)


def seconds_to_hours(seconds: float) -> float:
    """Convert seconds to hours, rounded to 2 decimal places."""
    return round(seconds / 3600, 2)


def today_str() -> str:
    """Return today's date as YYYY-MM-DD string."""
    return datetime.now().strftime("%Y-%m-%d")


def now_iso() -> str:
    """Return current datetime as ISO 8601 string."""
    return datetime.now().isoformat()


# ─────────────────────────────────────────────────────────────
# App / Window Name Parsing
# ─────────────────────────────────────────────────────────────

def extract_app_name(window_title: str, process_name: str) -> str:
    """Extract a clean app name from process name or window title."""
    if not process_name:
        return "Unknown"

    # Strip common executable suffixes
    name = process_name.replace(".exe", "").strip()

    # Prettify known process names
    name_map = {
        "Code": "VS Code",
        "code": "VS Code",
        "chrome": "Google Chrome",
        "firefox": "Firefox",
        "msedge": "Microsoft Edge",
        "ApplicationFrameHost": "Windows App",
        "explorer": "File Explorer",
        "notepad": "Notepad",
        "notepad++": "Notepad++",
        "powershell": "PowerShell",
        "cmd": "Command Prompt",
        "WindowsTerminal": "Windows Terminal",
        "pythonw": "Python",
        "python": "Python",
        "pycharm64": "PyCharm",
        "idea64": "IntelliJ IDEA",
        "devenv": "Visual Studio",
        "slack": "Slack",
        "discord": "Discord",
        "spotify": "Spotify",
        "vlc": "VLC Media Player",
        "mspaint": "Paint",
        "taskmgr": "Task Manager",
        "SnippingTool": "Snipping Tool",
        "msteams": "Microsoft Teams",
        "zoom": "Zoom",
    }
    return name_map.get(name, name.capitalize() if name else "Unknown")


def parse_chrome_title(window_title: str) -> Tuple[str, str, str]:
    """
    Parse Chrome window title to extract tab name, website, and domain.

    Chrome format: "<Tab Title> - Google Chrome"
    Returns: (tab_title, website_name, domain)
    """
    # Strip Chrome suffix
    suffixes = [" - Google Chrome", " - Chromium", " - Chrome"]
    tab_title = window_title
    for suffix in suffixes:
        if window_title.endswith(suffix):
            tab_title = window_title[: -len(suffix)]
            break

    # If it matches "Title - SiteName" pattern, extract site
    parts = tab_title.rsplit(" - ", 1)
    if len(parts) == 2:
        tab_name, website_name = parts[0].strip(), parts[1].strip()
    else:
        tab_name, website_name = tab_title.strip(), tab_title.strip()

    # Derive domain from website_name heuristics
    domain = _website_to_domain(website_name)

    return tab_name, website_name, domain


def _website_to_domain(website_name: str) -> str:
    """Heuristically map a website name to its domain."""
    mapping = {
        "YouTube": "youtube.com",
        "Instagram": "instagram.com",
        "Twitter": "twitter.com",
        "X": "twitter.com",
        "Facebook": "facebook.com",
        "GitHub": "github.com",
        "Stack Overflow": "stackoverflow.com",
        "Google": "google.com",
        "Gmail": "gmail.com",
        "Reddit": "reddit.com",
        "Netflix": "netflix.com",
        "LinkedIn": "linkedin.com",
        "Medium": "medium.com",
        "Wikipedia": "wikipedia.org",
        "Amazon": "amazon.com",
        "TikTok": "tiktok.com",
        "Twitch": "twitch.tv",
        "Spotify": "spotify.com",
        "Coursera": "coursera.org",
        "Udemy": "udemy.com",
        "LeetCode": "leetcode.com",
        "HackerRank": "hackerrank.com",
        "MDN Web Docs": "developer.mozilla.org",
    }
    return mapping.get(website_name, website_name.lower().replace(" ", "") + ".com")


# ─────────────────────────────────────────────────────────────
# Category Classification
# ─────────────────────────────────────────────────────────────

def classify_app(app_name: str, settings: Dict = None) -> str:
    """Classify an app as 'productive', 'distracting', or 'neutral'."""
    if settings is None:
        settings = load_settings()

    app_lower = app_name.lower()

    productive = [p.lower() for p in settings.get("productive_apps", [])]
    distracting = [d.lower() for d in settings.get("distracting_apps", [])]

    for p in productive:
        if p in app_lower:
            return "productive"

    for d in distracting:
        if d in app_lower:
            return "distracting"

    return "neutral"


def classify_website(domain: str, settings: Dict = None) -> str:
    """Classify a website domain as 'productive', 'distracting', or 'neutral'."""
    if settings is None:
        settings = load_settings()

    domain_lower = domain.lower()

    productive = [p.lower() for p in settings.get("productive_websites", [])]
    distracting = [d.lower() for d in settings.get("distracting_websites", [])]

    for p in productive:
        if p in domain_lower:
            return "productive"

    for d in distracting:
        if d in domain_lower:
            return "distracting"

    return "neutral"


# ─────────────────────────────────────────────────────────────
# Logging Setup
# ─────────────────────────────────────────────────────────────

def setup_logging(log_level: str = "INFO", log_file: str = "tracker.log"):
    """Configure application-wide logging."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, log_file)

    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logger.info(f"Logging initialized (level={log_level}, file={log_path})")


# ─────────────────────────────────────────────────────────────
# Misc
# ─────────────────────────────────────────────────────────────

def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp a value between min and max."""
    return max(min_val, min(max_val, value))


def get_project_root() -> str:
    """Return the absolute path of the project root directory."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
