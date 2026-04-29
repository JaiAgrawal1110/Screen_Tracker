"""
main.py
Entry point for the Smart Screen Time & Chrome Tab Usage Tracker.

Usage:
    python main.py
    python main.py --no-gui    # headless mode (tracking only, no GUI)
    python main.py --help
"""

import argparse
import logging
import os
import sys
import signal
import threading

# ── Ensure the project root is on sys.path ──────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# ── Bootstrap logging FIRST ─────────────────────────────────
from utils.helpers import setup_logging, load_settings

settings = load_settings()
setup_logging(
    log_level=settings.get("log_level", "INFO"),
    log_file="tracker.log",
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Smart Screen Time & Chrome Tab Usage Tracker for Windows"
    )
    parser.add_argument(
        "--no-gui", action="store_true",
        help="Run in headless mode (background tracking only, no GUI)"
    )
    parser.add_argument(
        "--db", type=str, default=None,
        help="Override database file path"
    )
    return parser.parse_args()


def run_headless(db_manager, controller):
    """Run tracking without GUI — blocks until SIGINT/SIGTERM."""
    logger.info("Running in headless mode. Press Ctrl+C to stop.")
    stop_event = threading.Event()

    def _signal_handler(sig, frame):
        logger.info("Shutdown signal received")
        stop_event.set()

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    controller.start()
    try:
        stop_event.wait()
    finally:
        controller.stop()
        logger.info("Headless tracker stopped")


def run_gui(db_manager, controller, report_generator, settings):
    """Launch the PyQt5 GUI dashboard."""
    try:
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import Qt
        from gui.dashboard import MainWindow
        from gui.theme import apply_dark_theme
    except ImportError as e:
        logger.error(f"PyQt5 not available: {e}")
        print("\n❌ PyQt5 is required for the GUI. Install it with:")
        print("   pip install PyQt5")
        sys.exit(1)

    # High DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("Screen Time Tracker")
    app.setApplicationVersion("1.0.0")

    apply_dark_theme(app)

    # Start background tracking before showing window
    controller.start()

    window = MainWindow(
        db_manager=db_manager,
        report_generator=report_generator,
        tracker_controller=controller,
        settings=settings,
    )
    window.show()

    def _cleanup():
        logger.info("Application closing — stopping trackers…")
        controller.stop()

    app.aboutToQuit.connect(_cleanup)

    exit_code = app.exec_()
    sys.exit(exit_code)


def main():
    args = parse_args()

    logger.info("=" * 60)
    logger.info("Smart Screen Time & Chrome Tab Usage Tracker")
    logger.info("=" * 60)
    logger.info(f"Platform: {sys.platform}")
    logger.info(f"Python: {sys.version.split()[0]}")

    # ── Database ─────────────────────────────────────────────
    db_path = args.db or settings.get("database_path", "screen_time.db")
    if not os.path.isabs(db_path):
        db_path = os.path.join(PROJECT_ROOT, db_path)

    from database.db_manager import DatabaseManager
    logger.info(f"Opening database: {db_path}")
    db_manager = DatabaseManager(db_path)

    # ── Tracker Controller ────────────────────────────────────
    from tracker.controller import TrackerController
    controller = TrackerController(db_manager, settings)

    # ── Report Generator ──────────────────────────────────────
    from reports.report_generator import ReportGenerator
    export_dir = os.path.join(PROJECT_ROOT, settings.get("report_export_path",
                                                           "reports/exports"))
    report_generator = ReportGenerator(db_manager, export_dir)

    # ── Launch ────────────────────────────────────────────────
    if args.no_gui:
        run_headless(db_manager, controller)
    else:
        run_gui(db_manager, controller, report_generator, settings)


if __name__ == "__main__":
    main()
