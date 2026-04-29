# Changelog

All notable changes to the Screen Time Tracker are documented here.

---

## [1.0.0] — 2026-04-23

### Added
- **AppTracker** — real-time active window monitoring via `win32gui` + `psutil`
- **ChromeTracker** — Chrome tab tracking by parsing foreground window titles
- **IdleDetector** — keyboard/mouse inactivity detection using `GetLastInputInfo` (Windows) with `pynput` fallback
- **TrackerController** — orchestrator wiring all trackers + notifications
- **DatabaseManager** — full SQLite CRUD with 5 tables and WAL journal mode
- **Notifier** — per-day deduplicated desktop alerts via `plyer` + `win10toast` fallback
- **ReportGenerator** — daily/weekly reports, CSV export, productivity recommendations
- **GUI Dashboard** — PyQt5 dark-mode app with 5 pages:
  - Dashboard (metric cards + 3 charts)
  - Apps (table + bar chart)
  - Chrome (table + pie chart)
  - Reports (weekly chart + summary table + CSV export)
  - Settings (configurable thresholds + idle timeout)
- **System tray** — minimize to tray; close button hides instead of quitting
- **Charts** — 4 matplotlib chart types embedded in PyQt5:
  - Horizontal bar chart (top apps, color-coded by category)
  - Donut pie chart (Chrome tab distribution)
  - Hourly area line chart (activity over time)
  - Grouped bar chart (weekly active vs idle)
- **Dark theme** — GitHub-inspired palette with 250-line stylesheet
- **Productivity scoring** — Productive% = productive_time / total_active × 100
- **Demo data seeder** — `scripts/seed_demo_data.py` for showcasing the dashboard
- **Comprehensive test suite** — 75 unit + integration tests
- **Mock mode** — all trackers gracefully degrade on non-Windows systems
- **Headless mode** — `python main.py --no-gui` for background-only tracking
- **Windows auto-start** — registry-based startup via `utils/autostart.py`
- **Install script** — `install.bat` for one-click setup on Windows

### Architecture
- All tracking runs in daemon background threads; UI updates via 30s QTimer
- Callback-based session boundary detection (no continuous writes per tick)
- WAL + foreign keys on SQLite for concurrent read/write safety
- Settings hot-reload without restart

---

## [Unreleased]

### Planned
- Firefox & Edge tab tracking via accessibility APIs
- Website blocking when threshold exceeded  
- Pomodoro / Focus mode integration
- Multi-profile support
- Weekly email digest
- ML-based productivity pattern recognition
