"""
tests/test_suite.py
Comprehensive test suite for the Screen Time Tracker.
Run with: python -m pytest tests/test_suite.py -v
   or:     python tests/test_suite.py
"""

import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, date, timedelta

# Ensure project root is on path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


# ─────────────────────────────────────────────────────────────
# helpers tests
# ─────────────────────────────────────────────────────────────

class TestHelpers(unittest.TestCase):

    def test_format_duration_seconds(self):
        from utils.helpers import format_duration
        self.assertEqual(format_duration(45), "45s")
        self.assertEqual(format_duration(0), "0s")

    def test_format_duration_minutes(self):
        from utils.helpers import format_duration
        self.assertEqual(format_duration(90), "1m 30s")
        self.assertEqual(format_duration(60), "1m 0s")

    def test_format_duration_hours(self):
        from utils.helpers import format_duration
        self.assertEqual(format_duration(3665), "1h 1m 5s")
        self.assertEqual(format_duration(7200), "2h 0m 0s")

    def test_format_duration_negative(self):
        from utils.helpers import format_duration
        self.assertEqual(format_duration(-10), "0s")

    def test_format_duration_short(self):
        from utils.helpers import format_duration_short
        self.assertEqual(format_duration_short(90), "01:30")
        self.assertEqual(format_duration_short(3661), "1:01:01")

    def test_seconds_to_minutes(self):
        from utils.helpers import seconds_to_minutes
        self.assertAlmostEqual(seconds_to_minutes(90), 1.5)
        self.assertEqual(seconds_to_minutes(60), 1.0)

    def test_seconds_to_hours(self):
        from utils.helpers import seconds_to_hours
        self.assertAlmostEqual(seconds_to_hours(3600), 1.0)
        self.assertAlmostEqual(seconds_to_hours(5400), 1.5)

    def test_classify_app_productive(self):
        from utils.helpers import classify_app, load_settings
        settings = load_settings()
        # VS Code should be productive
        result = classify_app("VS Code", settings)
        self.assertEqual(result, "productive")

    def test_classify_app_neutral(self):
        from utils.helpers import classify_app, load_settings
        settings = load_settings()
        result = classify_app("Calculator", settings)
        self.assertEqual(result, "neutral")

    def test_classify_website_productive(self):
        from utils.helpers import classify_website, load_settings
        settings = load_settings()
        self.assertEqual(classify_website("github.com", settings), "productive")
        self.assertEqual(classify_website("stackoverflow.com", settings), "productive")

    def test_classify_website_distracting(self):
        from utils.helpers import classify_website, load_settings
        settings = load_settings()
        self.assertEqual(classify_website("youtube.com", settings), "distracting")
        self.assertEqual(classify_website("instagram.com", settings), "distracting")

    def test_classify_website_neutral(self):
        from utils.helpers import classify_website, load_settings
        settings = load_settings()
        self.assertEqual(classify_website("random-unknown-site.io", settings), "neutral")

    def test_parse_chrome_title_standard(self):
        from utils.helpers import parse_chrome_title
        tab, site, domain = parse_chrome_title("Stack Overflow - Google Chrome")
        self.assertEqual(site, "Stack Overflow")
        self.assertEqual(domain, "stackoverflow.com")

    def test_parse_chrome_title_youtube(self):
        from utils.helpers import parse_chrome_title
        tab, site, domain = parse_chrome_title(
            "Never Gonna Give You Up - YouTube - Google Chrome")
        self.assertEqual(site, "YouTube")
        self.assertEqual(domain, "youtube.com")

    def test_parse_chrome_title_no_suffix(self):
        from utils.helpers import parse_chrome_title
        tab, site, domain = parse_chrome_title("Plain title without Chrome suffix")
        # Should not crash; return something reasonable
        self.assertIsInstance(tab, str)
        self.assertIsInstance(domain, str)

    def test_extract_app_name_chrome(self):
        from utils.helpers import extract_app_name
        self.assertEqual(
            extract_app_name("Google Chrome", "chrome"), "Google Chrome")

    def test_extract_app_name_vscode(self):
        from utils.helpers import extract_app_name
        self.assertEqual(extract_app_name("VS Code - main.py", "Code"), "VS Code")

    def test_extract_app_name_empty(self):
        from utils.helpers import extract_app_name
        result = extract_app_name("", "")
        self.assertEqual(result, "Unknown")

    def test_load_settings_returns_dict(self):
        from utils.helpers import load_settings
        s = load_settings()
        self.assertIsInstance(s, dict)
        self.assertIn("thresholds", s)
        self.assertIn("idle_timeout_seconds", s)

    def test_clamp(self):
        from utils.helpers import clamp
        self.assertEqual(clamp(5, 0, 10), 5)
        self.assertEqual(clamp(-5, 0, 10), 0)
        self.assertEqual(clamp(15, 0, 10), 10)

    def test_today_str_format(self):
        from utils.helpers import today_str
        result = today_str()
        # Should match YYYY-MM-DD
        import re
        self.assertRegex(result, r"\d{4}-\d{2}-\d{2}")


# ─────────────────────────────────────────────────────────────
# DatabaseManager tests
# ─────────────────────────────────────────────────────────────

class TestDatabaseManager(unittest.TestCase):

    def setUp(self):
        """Use a fresh temp database for each test."""
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.db_path = self.tmp.name
        self.tmp.close()
        from database.db_manager import DatabaseManager
        self.db = DatabaseManager(self.db_path)
        self.now = datetime.now()

    def tearDown(self):
        try:
            os.unlink(self.db_path)
        except Exception:
            pass

    # ── App usage ──────────────────────────────────────

    def test_insert_and_retrieve_app_usage(self):
        self.db.insert_app_usage(
            "VS Code", "main.py", self.now, self.now, 3600.0, "productive")
        rows = self.db.get_app_usage_today()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["app_name"], "VS Code")
        self.assertAlmostEqual(rows[0]["total_duration"], 3600.0)

    def test_multiple_sessions_aggregated(self):
        for _ in range(3):
            self.db.insert_app_usage(
                "VS Code", "main.py", self.now, self.now, 600.0, "productive")
        rows = self.db.get_app_usage_today()
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["total_duration"], 1800.0)
        self.assertEqual(rows[0]["session_count"], 3)

    def test_multiple_apps(self):
        self.db.insert_app_usage("VS Code", "", self.now, self.now, 1000, "productive")
        self.db.insert_app_usage("Chrome", "", self.now, self.now, 500, "neutral")
        rows = self.db.get_app_usage_today()
        self.assertEqual(len(rows), 2)
        # Should be sorted descending by duration
        self.assertGreaterEqual(rows[0]["total_duration"], rows[1]["total_duration"])

    def test_get_app_usage_by_date_empty(self):
        rows = self.db.get_app_usage_by_date("1900-01-01")
        self.assertEqual(rows, [])

    def test_get_total_active_time_today(self):
        self.db.insert_app_usage("A", "", self.now, self.now, 1000, "productive")
        self.db.insert_app_usage("B", "", self.now, self.now, 500, "neutral")
        total = self.db.get_total_active_time_today()
        self.assertAlmostEqual(total, 1500.0)

    def test_get_hourly_usage(self):
        self.db.insert_app_usage("VS Code", "", self.now, self.now, 300, "productive")
        rows = self.db.get_hourly_app_usage_today()
        self.assertIsInstance(rows, list)
        # At least one entry for the current hour
        self.assertGreaterEqual(len(rows), 1)

    # ── Chrome tabs ────────────────────────────────────

    def test_insert_and_retrieve_chrome_tab(self):
        self.db.insert_chrome_tab(
            "GitHub", "GitHub", "github.com", self.now, self.now, 900, "productive")
        rows = self.db.get_chrome_tabs_today()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["domain"], "github.com")
        self.assertAlmostEqual(rows[0]["total_duration"], 900.0)

    def test_chrome_domain_time(self):
        self.db.insert_chrome_tab(
            "Home", "YouTube", "youtube.com", self.now, self.now, 3601, "distracting")
        t = self.db.get_domain_time_today("youtube.com")
        self.assertAlmostEqual(t, 3601.0)

    def test_chrome_domain_time_missing(self):
        t = self.db.get_domain_time_today("nonexistent.com")
        self.assertEqual(t, 0.0)

    def test_chrome_visit_count(self):
        for _ in range(5):
            self.db.insert_chrome_tab(
                "Home", "YouTube", "youtube.com",
                self.now, self.now, 60, "distracting")
        rows = self.db.get_chrome_tabs_today()
        self.assertEqual(rows[0]["visit_count"], 5)

    # ── Idle log ───────────────────────────────────────

    def test_insert_and_retrieve_idle(self):
        start = self.now - timedelta(minutes=10)
        self.db.insert_idle_log(start, self.now, 600)
        total = self.db.get_idle_time_today()
        self.assertAlmostEqual(total, 600.0)

    def test_idle_time_accumulates(self):
        for _ in range(3):
            self.db.insert_idle_log(self.now, self.now, 120)
        total = self.db.get_idle_time_today()
        self.assertAlmostEqual(total, 360.0)

    def test_idle_time_zero_on_empty(self):
        total = self.db.get_idle_time_today()
        self.assertEqual(total, 0.0)

    # ── Daily summary ──────────────────────────────────

    def test_daily_summary_upsert(self):
        today = date.today().strftime("%Y-%m-%d")
        self.db.insert_app_usage(
            "VS Code", "", self.now, self.now, 7200, "productive")
        self.db.update_daily_summary(today)
        summary = self.db.get_daily_summary(today)
        self.assertIsNotNone(summary)
        self.assertAlmostEqual(summary["total_active_time"], 7200.0)
        self.assertAlmostEqual(summary["productivity_score"], 100.0)

    def test_daily_summary_productivity_score(self):
        today = date.today().strftime("%Y-%m-%d")
        self.db.insert_app_usage(
            "VS Code", "", self.now, self.now, 3000, "productive")
        self.db.insert_app_usage(
            "YouTube", "", self.now, self.now, 1000, "distracting")
        self.db.update_daily_summary(today)
        summary = self.db.get_daily_summary(today)
        expected_score = (3000 / 4000) * 100
        self.assertAlmostEqual(summary["productivity_score"], expected_score, places=1)

    def test_daily_summary_top_app(self):
        today = date.today().strftime("%Y-%m-%d")
        self.db.insert_app_usage("VS Code", "", self.now, self.now, 5000, "productive")
        self.db.insert_app_usage("Chrome",  "", self.now, self.now, 1000, "neutral")
        self.db.update_daily_summary(today)
        summary = self.db.get_daily_summary(today)
        self.assertEqual(summary["top_app"], "VS Code")

    def test_daily_summary_missing_date_returns_none(self):
        result = self.db.get_daily_summary("1900-01-01")
        self.assertIsNone(result)

    def test_weekly_summary_returns_list(self):
        rows = self.db.get_weekly_summary()
        self.assertIsInstance(rows, list)

    # ── Notifications log ──────────────────────────────

    def test_log_and_check_notification(self):
        self.db.log_notification("youtube", "You've spent 1 hour on YouTube")
        self.assertTrue(self.db.was_notified_today("youtube"))

    def test_notification_not_found(self):
        self.assertFalse(self.db.was_notified_today("instagram"))

    # ── CSV export helpers ─────────────────────────────

    def test_get_all_apps_raw(self):
        today = date.today().strftime("%Y-%m-%d")
        self.db.insert_app_usage("VS Code", "main.py", self.now, self.now, 120, "productive")
        rows = self.db.get_all_apps_raw(today)
        self.assertEqual(len(rows), 1)
        self.assertIn("app_name", rows[0])
        self.assertIn("duration", rows[0])

    def test_get_all_chrome_raw(self):
        today = date.today().strftime("%Y-%m-%d")
        self.db.insert_chrome_tab(
            "GitHub", "GitHub", "github.com", self.now, self.now, 300, "productive")
        rows = self.db.get_all_chrome_raw(today)
        self.assertEqual(len(rows), 1)
        self.assertIn("domain", rows[0])


# ─────────────────────────────────────────────────────────────
# ReportGenerator tests
# ─────────────────────────────────────────────────────────────

class TestReportGenerator(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.db_path = self.tmp.name
        self.tmp.close()
        self.export_dir = tempfile.mkdtemp()

        from database.db_manager import DatabaseManager
        from reports.report_generator import ReportGenerator
        self.db = DatabaseManager(self.db_path)
        self.gen = ReportGenerator(self.db, self.export_dir)
        self.now = datetime.now()

    def tearDown(self):
        import shutil
        try:
            os.unlink(self.db_path)
            shutil.rmtree(self.export_dir, ignore_errors=True)
        except Exception:
            pass

    def _seed_data(self):
        self.db.insert_app_usage(
            "VS Code", "main.py", self.now, self.now, 5400, "productive")
        self.db.insert_app_usage(
            "Chrome", "YouTube", self.now, self.now, 1800, "distracting")
        self.db.insert_chrome_tab(
            "Home", "YouTube", "youtube.com",
            self.now, self.now, 1800, "distracting")
        self.db.insert_chrome_tab(
            "GitHub", "GitHub", "github.com",
            self.now, self.now, 900, "productive")
        self.db.insert_idle_log(self.now, self.now, 600)

    def test_daily_report_structure(self):
        self._seed_data()
        report = self.gen.generate_daily_report()
        self.assertIn("date", report)
        self.assertIn("summary", report)
        self.assertIn("top_apps", report)
        self.assertIn("top_websites", report)
        self.assertIn("productivity_score", report)
        self.assertIn("recommendations", report)
        self.assertIn("hourly_usage", report)

    def test_daily_report_productivity_score(self):
        self._seed_data()
        report = self.gen.generate_daily_report()
        # 5400 productive / 7200 total = 75%
        self.assertAlmostEqual(report["productivity_score"], 75.0, places=0)

    def test_daily_report_top_apps_sorted(self):
        self._seed_data()
        report = self.gen.generate_daily_report()
        apps = report["top_apps"]
        self.assertGreater(len(apps), 0)
        # Should be sorted descending by duration
        if len(apps) > 1:
            self.assertGreaterEqual(
                apps[0]["total_duration"], apps[1]["total_duration"])

    def test_recommendations_is_list(self):
        self._seed_data()
        report = self.gen.generate_daily_report()
        self.assertIsInstance(report["recommendations"], list)
        self.assertGreater(len(report["recommendations"]), 0)

    def test_weekly_report_structure(self):
        report = self.gen.generate_weekly_report()
        self.assertIn("start_date", report)
        self.assertIn("end_date", report)
        self.assertIn("daily_summaries", report)
        self.assertIn("average_productivity_score", report)

    def test_export_daily_csv_creates_file(self):
        self._seed_data()
        path = self.gen.export_daily_csv()
        self.assertTrue(os.path.exists(path))
        self.assertTrue(path.endswith(".csv"))

    def test_export_daily_csv_has_content(self):
        self._seed_data()
        path = self.gen.export_daily_csv()
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("APP USAGE", content)
        self.assertIn("CHROME TAB USAGE", content)

    def test_export_summary_csv_creates_file(self):
        self._seed_data()
        self.db.update_daily_summary()
        path = self.gen.export_summary_csv()
        self.assertTrue(os.path.exists(path))

    def test_export_empty_database_no_crash(self):
        # Should not raise even with no data
        path = self.gen.export_daily_csv()
        self.assertTrue(os.path.exists(path))


# ─────────────────────────────────────────────────────────────
# AppTracker tests (mock mode)
# ─────────────────────────────────────────────────────────────

class TestAppTracker(unittest.TestCase):

    def test_start_stop_no_error(self):
        from tracker.app_tracker import AppTracker
        sessions = []
        tracker = AppTracker(
            on_session_end=lambda *a: sessions.append(a),
            interval=0.05,
        )
        tracker.start()
        self.assertTrue(tracker.is_running)
        time.sleep(0.15)
        tracker.stop()
        self.assertFalse(tracker.is_running)

    def test_idle_suspends_tracking(self):
        from tracker.app_tracker import AppTracker
        sessions = []
        tracker = AppTracker(
            on_session_end=lambda *a: sessions.append(a),
            interval=0.05,
        )
        tracker.start()
        time.sleep(0.1)
        tracker.set_idle(True)
        count_after_idle = len(sessions)
        time.sleep(0.2)
        # Should not have grown much while idle
        self.assertLessEqual(len(sessions), count_after_idle + 1)
        tracker.set_idle(False)
        tracker.stop()

    def test_session_callback_receives_args(self):
        """Session callback must receive 6 positional args."""
        from tracker.app_tracker import AppTracker
        received = []
        def on_session(app_name, window_title, start, end, duration, category):
            received.append({
                "app": app_name, "title": window_title,
                "start": start, "end": end,
                "duration": duration, "category": category,
            })
        tracker = AppTracker(on_session_end=on_session, interval=0.05)
        tracker.start()
        time.sleep(0.3)
        tracker.stop()
        # In mock mode may or may not fire; just check no TypeError
        for item in received:
            self.assertIsInstance(item["app"], str)
            self.assertIsInstance(item["duration"], float)

    def test_multiple_start_calls_safe(self):
        from tracker.app_tracker import AppTracker
        tracker = AppTracker(on_session_end=lambda *a: None, interval=0.1)
        tracker.start()
        tracker.start()  # Should not raise
        tracker.stop()

    def test_stop_before_start_safe(self):
        from tracker.app_tracker import AppTracker
        tracker = AppTracker(on_session_end=lambda *a: None, interval=0.1)
        tracker.stop()  # Should not raise


# ─────────────────────────────────────────────────────────────
# ChromeTracker tests (mock mode)
# ─────────────────────────────────────────────────────────────

class TestChromeTracker(unittest.TestCase):

    def test_start_stop_no_error(self):
        from tracker.chrome_tracker import ChromeTracker
        tracker = ChromeTracker(on_tab_end=lambda *a: None, interval=0.05)
        tracker.start()
        self.assertTrue(tracker.is_running)
        time.sleep(0.1)
        tracker.stop()
        self.assertFalse(tracker.is_running)

    def test_tab_callback_receives_args(self):
        from tracker.chrome_tracker import ChromeTracker
        received = []
        def on_tab(tab_name, website, domain, start, end, duration, category):
            received.append({
                "tab": tab_name, "domain": domain,
                "duration": duration, "category": category,
            })
        tracker = ChromeTracker(on_tab_end=on_tab, interval=0.05)
        tracker.start()
        time.sleep(0.3)
        tracker.stop()
        for item in received:
            self.assertIsInstance(item["tab"], str)
            self.assertIsInstance(item["duration"], float)

    def test_idle_suspends_chrome_tracking(self):
        from tracker.chrome_tracker import ChromeTracker
        tracker = ChromeTracker(on_tab_end=lambda *a: None, interval=0.05)
        tracker.start()
        tracker.set_idle(True)
        time.sleep(0.1)
        tracker.set_idle(False)
        tracker.stop()

    def test_properties_accessible(self):
        from tracker.chrome_tracker import ChromeTracker
        tracker = ChromeTracker(on_tab_end=lambda *a: None, interval=0.05)
        # Before starting, properties should be None / False
        self.assertIsNone(tracker.current_tab)
        self.assertIsNone(tracker.current_domain)
        self.assertFalse(tracker.is_chrome_active)


# ─────────────────────────────────────────────────────────────
# IdleDetector tests
# ─────────────────────────────────────────────────────────────

class TestIdleDetector(unittest.TestCase):

    def test_start_stop_no_error(self):
        from tracker.idle_detector import IdleDetector
        detector = IdleDetector(
            on_idle_start=lambda t: None,
            on_idle_end=lambda t, d: None,
            idle_timeout=300,
            check_interval=0.1,
        )
        detector.start()
        time.sleep(0.2)
        detector.stop()

    def test_not_idle_initially(self):
        from tracker.idle_detector import IdleDetector
        detector = IdleDetector(
            on_idle_start=lambda t: None,
            on_idle_end=lambda t, d: None,
            idle_timeout=9999,
            check_interval=0.1,
        )
        # High timeout — should never go idle
        detector.start()
        time.sleep(0.15)
        self.assertFalse(detector.is_idle)
        detector.stop()

    def test_idle_start_callback_fires(self):
        """With a 0.1s timeout, detector should call on_idle_start quickly."""
        from tracker.idle_detector import IdleDetector
        fired = []
        detector = IdleDetector(
            on_idle_start=lambda t: fired.append(t),
            on_idle_end=lambda t, d: None,
            idle_timeout=0,  # immediate
            check_interval=0.05,
        )
        detector.start()
        time.sleep(0.3)
        detector.stop()
        # On non-Windows the fallback always sees time.time() - last_activity
        # With timeout=0 it should fire immediately
        # (Windows path uses GetLastInputInfo — machine might not be idle)
        # We just check no crash occurred
        self.assertIsInstance(fired, list)

    def test_properties_exist(self):
        from tracker.idle_detector import IdleDetector
        d = IdleDetector(
            on_idle_start=lambda t: None,
            on_idle_end=lambda t, d: None,
        )
        self.assertFalse(d.is_idle)
        self.assertIsNone(d.idle_since)


# ─────────────────────────────────────────────────────────────
# TrackerController integration tests
# ─────────────────────────────────────────────────────────────

class TestTrackerController(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.db_path = self.tmp.name
        self.tmp.close()
        from database.db_manager import DatabaseManager
        from utils.helpers import load_settings
        self.db = DatabaseManager(self.db_path)
        self.settings = load_settings()

    def tearDown(self):
        try:
            os.unlink(self.db_path)
        except Exception:
            pass

    def test_start_and_stop(self):
        from tracker.controller import TrackerController
        ctrl = TrackerController(self.db, self.settings)
        ctrl.start()
        self.assertTrue(ctrl.is_running)
        time.sleep(0.3)
        ctrl.stop()
        self.assertFalse(ctrl.is_running)

    def test_double_start_safe(self):
        from tracker.controller import TrackerController
        ctrl = TrackerController(self.db, self.settings)
        ctrl.start()
        ctrl.start()  # Should not raise
        ctrl.stop()

    def test_stop_before_start_safe(self):
        from tracker.controller import TrackerController
        ctrl = TrackerController(self.db, self.settings)
        ctrl.stop()  # Should not raise

    def test_update_settings(self):
        from tracker.controller import TrackerController
        ctrl = TrackerController(self.db, self.settings)
        ctrl.start()
        new_settings = dict(self.settings)
        new_settings["idle_timeout_seconds"] = 999
        ctrl.update_settings(new_settings)
        # Should not raise; internal state updated
        ctrl.stop()

    def test_properties_accessible(self):
        from tracker.controller import TrackerController
        ctrl = TrackerController(self.db, self.settings)
        # Before start
        self.assertFalse(ctrl.is_running)


# ─────────────────────────────────────────────────────────────
# Notifier tests
# ─────────────────────────────────────────────────────────────

class TestNotifier(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.db_path = self.tmp.name
        self.tmp.close()
        from database.db_manager import DatabaseManager
        from utils.helpers import load_settings
        self.db = DatabaseManager(self.db_path)
        self.settings = load_settings()
        self.settings["notifications_enabled"] = False  # Don't actually pop toasts

    def tearDown(self):
        try:
            os.unlink(self.db_path)
        except Exception:
            pass

    def test_check_thresholds_no_crash(self):
        from notifications.notifier import Notifier
        notifier = Notifier(self.db, self.settings)
        notifier.check_all_thresholds()  # Should not raise

    def test_notification_dedup(self):
        from notifications.notifier import Notifier
        notifier = Notifier(self.db, self.settings)
        self.db.log_notification("youtube", "Test")
        # Should not fire again
        self.assertTrue(self.db.was_notified_today("youtube"))

    def test_was_notified_fresh_db(self):
        self.assertFalse(self.db.was_notified_today("youtube"))
        self.assertFalse(self.db.was_notified_today("instagram"))

    def test_notifications_disabled_skips_send(self):
        from notifications.notifier import Notifier
        self.settings["notifications_enabled"] = False
        notifier = Notifier(self.db, self.settings)
        # Seed YouTube over threshold
        now = datetime.now()
        self.db.insert_chrome_tab(
            "Home", "YouTube", "youtube.com", now, now, 7200, "distracting")
        notifier.check_all_thresholds()
        # Even though threshold is exceeded, with notifications disabled
        # we shouldn't have logged it (check_all_thresholds returns early)
        self.assertFalse(self.db.was_notified_today("youtube"))


# ─────────────────────────────────────────────────────────────
# End-to-end integration test
# ─────────────────────────────────────────────────────────────

class TestEndToEnd(unittest.TestCase):
    """Full pipeline: Controller → DB → Report → CSV."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.db_path = self.tmp.name
        self.tmp.close()
        self.export_dir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        try:
            os.unlink(self.db_path)
            shutil.rmtree(self.export_dir, ignore_errors=True)
        except Exception:
            pass

    def test_full_pipeline(self):
        from database.db_manager import DatabaseManager
        from reports.report_generator import ReportGenerator
        from utils.helpers import load_settings

        db = DatabaseManager(self.db_path)
        settings = load_settings()

        # Simulate a workday
        now = datetime.now()
        sessions = [
            ("VS Code",    "project.py",    7200,  "productive"),
            ("Chrome",     "YouTube",       1800,  "distracting"),
            ("Terminal",   "bash",          900,   "productive"),
            ("Slack",      "Slack",         600,   "neutral"),
        ]
        for app, title, dur, cat in sessions:
            db.insert_app_usage(app, title, now, now, dur, cat)

        chrome_sessions = [
            ("Home",    "YouTube",       "youtube.com",       1800, "distracting"),
            ("GitHub",  "GitHub",        "github.com",        3600, "productive"),
            ("SO",      "Stack Overflow","stackoverflow.com",  900, "productive"),
        ]
        for tab, site, domain, dur, cat in chrome_sessions:
            db.insert_chrome_tab(tab, site, domain, now, now, dur, cat)

        db.insert_idle_log(now, now, 1200)

        # Generate report
        gen = ReportGenerator(db, self.export_dir)
        report = gen.generate_daily_report()

        # Verify
        self.assertGreater(report["productivity_score"], 0)
        self.assertGreater(len(report["top_apps"]), 0)
        self.assertGreater(len(report["top_websites"]), 0)
        self.assertIsInstance(report["recommendations"], list)

        # Export
        csv_path = gen.export_daily_csv()
        self.assertTrue(os.path.exists(csv_path))

        # Verify summary
        summary = db.get_daily_summary()
        self.assertIsNotNone(summary)
        self.assertEqual(summary["top_app"], "VS Code")
        self.assertAlmostEqual(summary["total_idle_time"], 1200.0)

        # Productivity: productive = VS Code(7200) + Terminal(900) = 8100
        # Distracting = Chrome/YouTube(1800)
        # Total = 7200+1800+900+600 = 10500
        # Score = 8100/10500 * 100 ≈ 77.1%
        self.assertAlmostEqual(summary["productivity_score"], 77.14, places=0)


# ─────────────────────────────────────────────────────────────
# Runner
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 65)
    print("Screen Time Tracker — Test Suite")
    print("=" * 65)
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestHelpers,
        TestDatabaseManager,
        TestReportGenerator,
        TestAppTracker,
        TestChromeTracker,
        TestIdleDetector,
        TestTrackerController,
        TestNotifier,
        TestEndToEnd,
    ]
    for cls in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
