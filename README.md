# ⏱ Smart Screen Time & Chrome Tab Usage Tracker for Windows

A production-quality Python desktop application that tracks your computer usage,
monitors Chrome tab activity, detects idle time, and visualizes your daily productivity
habits — all in a sleek dark-mode dashboard.

---

## 🖥️ Screenshots

> _Dashboard with live metrics, charts, and productivity score_

```
┌─────────────────────────────────────────────────────────────────┐
│  ⏱ Screen Tracker   │  📊 Dashboard            April 23, 2026  │
│  Activity Monitor   │                                           │
│                     │  [⏱ SCREEN TIME]  [😴 IDLE]  [🌐 BROWSE]│
│  📊  Dashboard      │   2h 34m           18m         45m        │
│  📱  Apps           │                                           │
│  🌐  Chrome         │  ┌ Top Apps ──────┐  ┌ Chrome Tabs ────┐  │
│  📈  Reports        │  │ VS Code ██████ │  │  🔵 GitHub 35%  │  │
│  ⚙️   Settings       │  │ Chrome  ████   │  │  🟠 YouTube 20% │  │
│                     │  │ Python  ██     │  │  🟢 SO 18%      │  │
│  ● Tracking Active  │  └───────────────┘  └─────────────────┘  │
│  [⏹ Stop Tracking]  │                                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## ✨ Features

### 📊 Tracking
- **Active application monitoring** — tracks every window switch in real time
- **Chrome tab tracking** — records which sites you visit and for how long
- **Idle detection** — keyboard/mouse inactivity detection (configurable timeout)
- **Session recording** — start time, end time, and duration per session

### 🗄️ Data Storage
- SQLite database (`screen_time.db`) — fully local, no cloud
- Tables: `apps_usage`, `chrome_tabs`, `idle_log`, `daily_summary`, `notifications_log`
- Automatic daily summaries recalculated on each refresh

### 🖥️ Dashboard GUI (Dark Mode)
- **Metric cards** — total screen time, idle time, browsing time, productivity score
- **Bar chart** — top apps color-coded by category (productive/distracting/neutral)
- **Pie chart** — Chrome tab usage distribution
- **Line chart** — hourly activity heatmap
- **Sidebar navigation** — Dashboard · Apps · Chrome · Reports · Settings
- **System tray** — minimizes to tray; tracking continues in background

### 🔔 Notifications
- Desktop alerts when thresholds are exceeded:
  - YouTube: 1 hour
  - Instagram: 1 hour
  - Netflix: 1.5 hours
  - Total screen time: 2 hours
- All thresholds configurable in Settings tab
- Each alert fires only once per day

### 📈 Reports
- Daily and weekly usage summaries
- Top apps and websites by time
- Productivity insights and recommendations
- **Export to CSV** — raw session data or aggregated summaries

### 🏆 Productivity Scoring
- Apps/sites classified as **Productive**, **Distracting**, or **Neutral**
- **Productivity Score** = Productive Time / Total Active Time × 100%
- Color-coded in the dashboard (green ≥ 60%, orange ≥ 30%, red < 30%)

---

## 📁 Project Structure

```
screen_time_tracker/
│
├── main.py                    # Entry point
│
├── tracker/
│   ├── app_tracker.py         # Active window polling (win32gui + psutil)
│   ├── chrome_tracker.py      # Chrome tab title parsing
│   ├── idle_detector.py       # GetLastInputInfo + pynput fallback
│   └── controller.py          # Orchestrates all trackers
│
├── database/
│   └── db_manager.py          # SQLite CRUD operations
│
├── gui/
│   ├── dashboard.py           # Main window, sidebar, all pages
│   ├── charts.py              # Matplotlib chart widgets
│   └── theme.py               # Dark mode colors & stylesheet
│
├── notifications/
│   └── notifier.py            # plyer / win10toast desktop alerts
│
├── reports/
│   └── report_generator.py    # Daily/weekly reports + CSV export
│
├── utils/
│   └── helpers.py             # Formatting, classification, settings I/O
│
├── config/
│   └── settings.json          # All configurable thresholds and options
│
├── assets/icons/              # App icons (.ico)
├── requirements.txt
└── README.md
```

---

## 🚀 Installation

### Prerequisites
- **Windows 10 or 11** (required for win32 APIs)
- **Python 3.9+**

### Step 1 — Clone / Download

```bash
git clone https://github.com/yourusername/screen-time-tracker.git
cd screen-time-tracker
```

### Step 2 — Create Virtual Environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note**: `pywin32` requires a post-install step on some systems:
> ```bash
> python -m pywin32_postinstall -install
> ```

### Step 4 — Run

```bash
python main.py
```

### Headless mode (no GUI)

```bash
python main.py --no-gui
```

### Custom database path

```bash
python main.py --db C:\Users\You\mydata.db
```

---

## ⚙️ Configuration

Edit `config/settings.json` or use the **Settings** tab in the GUI:

```json
{
    "thresholds": {
        "youtube_minutes": 60,
        "instagram_minutes": 60,
        "total_screen_minutes": 120
    },
    "idle_timeout_seconds": 300,
    "notifications_enabled": true,
    "productive_apps": ["Code", "PyCharm", "python"],
    "productive_websites": ["github.com", "stackoverflow.com"],
    "distracting_websites": ["youtube.com", "instagram.com", "netflix.com"]
}
```

---

## 🪟 Auto-Start with Windows (Optional)

To make the tracker start automatically when Windows boots:

1. Press `Win + R`, type `shell:startup`, press Enter
2. Create a shortcut to `pythonw.exe main.py` in that folder
   (use `pythonw` instead of `python` to suppress the console window)

Or use Task Scheduler for more control.

---

## 📦 Dependencies

| Package       | Purpose                        |
|---------------|--------------------------------|
| `pywin32`     | Win32 API — window & process   |
| `psutil`      | Process information            |
| `pynput`      | Keyboard/mouse listener        |
| `plyer`       | Cross-platform notifications   |
| `PyQt5`       | GUI framework                  |
| `matplotlib`  | Charts embedded in PyQt5       |
| `sqlite3`     | Database (stdlib — built in)   |

---

## 🔮 Future Improvements

- [ ] Firefox & Edge tab tracking (via accessibility APIs)
- [ ] Website blocking when limit exceeded
- [ ] Focus mode / Pomodoro timer integration
- [ ] Multi-user / profile support
- [ ] Cloud sync (optional)
- [ ] Weekly email digest
- [ ] Machine learning productivity pattern detection
- [ ] Mobile companion app

---

## 🧑‍💻 Contributing

Pull requests welcome! Please open an issue first to discuss major changes.

1. Fork the repo
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

```
Copyright (c) 2026 Your Name
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

---

## 🙏 Acknowledgements

- [pywin32](https://github.com/mhammond/pywin32) for Windows API access
- [PyQt5](https://riverbankcomputing.com/software/pyqt/) for the GUI framework
- [matplotlib](https://matplotlib.org/) for charting
- [plyer](https://plyer.readthedocs.io/) for cross-platform notifications
