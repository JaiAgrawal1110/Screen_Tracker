"""
gui/dashboard.py
Main PyQt5 application window with dark mode sidebar navigation,
metric cards, charts, tables, and settings panel.
"""

import logging
import os
import sys
from datetime import date, datetime
from typing import Optional, Dict, List

from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QSize
from PyQt5.QtGui import QIcon, QFont, QColor
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QSplitter, QSystemTrayIcon,
    QMenu, QAction, QProgressBar, QSpacerItem, QSizePolicy,
    QGridLayout, QComboBox, QSpinBox, QCheckBox, QFileDialog,
    QMessageBox, QTabWidget, QStatusBar,
)

from gui.theme import Colors, apply_dark_theme
from gui.charts import (
    TopAppsBarChart, ChromeTabPieChart,
    HourlyUsageLineChart, WeeklyBarChart,
)
from utils.helpers import format_duration, format_duration_short, seconds_to_hours

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# Reusable Widgets
# ─────────────────────────────────────────────────────────────

class MetricCard(QFrame):
    """A card widget showing a single metric with label and value."""

    def __init__(self, label: str, value: str = "—",
                 color: str = Colors.ACCENT_BLUE,
                 icon: str = ""):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumHeight(100)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        # Icon + label row
        header = QHBoxLayout()
        if icon:
            icon_label = QLabel(icon)
            icon_label.setStyleSheet(f"font-size: 18px; color: {color};")
            header.addWidget(icon_label)
        self.label = QLabel(label)
        self.label.setObjectName("metric-label")
        self.label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 11px; font-weight: 600;")
        header.addWidget(self.label)
        header.addStretch()
        layout.addLayout(header)

        # Value
        self.value_label = QLabel(value)
        self.value_label.setObjectName("metric-value")
        self.value_label.setStyleSheet(f"font-size: 26px; font-weight: 700; color: {color};")
        layout.addWidget(self.value_label)

    def set_value(self, value: str):
        self.value_label.setText(value)


class SectionHeader(QLabel):
    def __init__(self, text: str):
        super().__init__(text)
        self.setObjectName("section-header")
        self.setStyleSheet(
            f"font-size: 14px; font-weight: 700; color: {Colors.TEXT_PRIMARY};"
            f"padding-bottom: 6px; border-bottom: 1px solid {Colors.BORDER};"
            "margin-bottom: 8px;"
        )


class SidebarButton(QPushButton):
    def __init__(self, icon: str, text: str, page_index: int):
        super().__init__(f"  {icon}  {text}")
        self.page_index = page_index
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(42)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {Colors.TEXT_SECONDARY};
                border: none;
                border-radius: 8px;
                text-align: left;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 500;
                margin: 2px 8px;
            }}
            QPushButton:checked {{
                background-color: {Colors.BG_CARD};
                color: {Colors.ACCENT_BLUE};
                border-left: 3px solid {Colors.ACCENT_BLUE};
            }}
            QPushButton:hover:!checked {{
                background-color: {Colors.BG_HOVER};
                color: {Colors.TEXT_PRIMARY};
            }}
        """)


# ─────────────────────────────────────────────────────────────
# Page: Dashboard
# ─────────────────────────────────────────────────────────────

class DashboardPage(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db = db_manager
        self._init_ui()

    def _init_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(20, 16, 20, 20)
        main_layout.setSpacing(16)

        # ── Header ──
        header = QHBoxLayout()
        title = QLabel("📊 Dashboard")
        title.setStyleSheet(f"font-size: 20px; font-weight: 700; color: {Colors.TEXT_PRIMARY};")
        today_label = QLabel(date.today().strftime("%A, %B %d %Y"))
        today_label.setStyleSheet(f"font-size: 12px; color: {Colors.TEXT_SECONDARY};")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(today_label)
        main_layout.addLayout(header)

        # ── Metric Cards Row ──
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)

        self.card_active   = MetricCard("SCREEN TIME TODAY", "—", Colors.ACCENT_BLUE, "⏱")
        self.card_idle     = MetricCard("IDLE TIME",          "—", Colors.TEXT_SECONDARY, "😴")
        self.card_chrome   = MetricCard("BROWSING TIME",      "—", Colors.ACCENT_ORANGE, "🌐")
        self.card_score    = MetricCard("PRODUCTIVITY",       "—%", Colors.ACCENT_GREEN, "🏆")

        for card in [self.card_active, self.card_idle, self.card_chrome, self.card_score]:
            cards_layout.addWidget(card)
        main_layout.addLayout(cards_layout)

        # ── Charts Row ──
        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        # Left: Bar chart
        bar_card = QFrame()
        bar_card.setObjectName("card")
        bar_layout = QVBoxLayout(bar_card)
        bar_layout.addWidget(SectionHeader("Top Applications"))
        self.bar_chart = TopAppsBarChart()
        bar_layout.addWidget(self.bar_chart)
        charts_row.addWidget(bar_card, 3)

        # Right: Pie chart
        pie_card = QFrame()
        pie_card.setObjectName("card")
        pie_layout = QVBoxLayout(pie_card)
        pie_layout.addWidget(SectionHeader("Chrome Tabs"))
        self.pie_chart = ChromeTabPieChart()
        pie_layout.addWidget(self.pie_chart)
        charts_row.addWidget(pie_card, 2)

        main_layout.addLayout(charts_row)

        # ── Line Chart ──
        line_card = QFrame()
        line_card.setObjectName("card")
        line_layout = QVBoxLayout(line_card)
        line_layout.addWidget(SectionHeader("Activity Over Time"))
        self.line_chart = HourlyUsageLineChart()
        line_layout.addWidget(self.line_chart)
        main_layout.addWidget(line_card)

        # ── Recommendations ──
        rec_card = QFrame()
        rec_card.setObjectName("card")
        rec_layout = QVBoxLayout(rec_card)
        rec_layout.addWidget(SectionHeader("💡 Insights & Recommendations"))
        self.rec_labels: List[QLabel] = []
        for _ in range(4):
            lbl = QLabel()
            lbl.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 12px; padding: 2px 0;")
            lbl.setWordWrap(True)
            rec_layout.addWidget(lbl)
            self.rec_labels.append(lbl)
        main_layout.addWidget(rec_card)

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def refresh(self):
        """Refresh all dashboard widgets with latest data."""
        try:
            today = date.today().strftime("%Y-%m-%d")
            self.db.update_daily_summary(today)
            summary = self.db.get_daily_summary(today)

            if summary:
                self.card_active.set_value(
                    format_duration(summary.get("total_active_time", 0)))
                self.card_idle.set_value(
                    format_duration(summary.get("total_idle_time", 0)))
                self.card_chrome.set_value(
                    format_duration(summary.get("total_chrome_time", 0)))
                score = summary.get("productivity_score", 0)
                self.card_score.set_value(f"{score:.0f}%")
                # Color the score card
                color = (Colors.ACCENT_GREEN if score >= 60
                         else Colors.ACCENT_ORANGE if score >= 30
                         else Colors.ACCENT_RED)
                self.card_score.value_label.setStyleSheet(
                    f"font-size: 26px; font-weight: 700; color: {color};")

            # Update charts
            apps_data   = self.db.get_app_usage_today()
            chrome_data = self.db.get_chrome_tabs_today()
            hourly_data = self.db.get_hourly_app_usage_today()

            self.bar_chart.update_data(apps_data)
            self.pie_chart.update_data(chrome_data)
            self.line_chart.update_data(hourly_data)

            # Recommendations
            from reports.report_generator import ReportGenerator
            gen = ReportGenerator(self.db)
            report = gen.generate_daily_report(today)
            recs = report.get("recommendations", [])
            for i, lbl in enumerate(self.rec_labels):
                lbl.setText(recs[i] if i < len(recs) else "")

        except Exception as e:
            logger.error(f"Dashboard refresh error: {e}", exc_info=True)


# ─────────────────────────────────────────────────────────────
# Page: Apps
# ─────────────────────────────────────────────────────────────

class AppsPage(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db = db_manager
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(16)

        # Header
        header = QHBoxLayout()
        header.addWidget(SectionHeader("📱 Application Usage"))
        header.addStretch()
        self.date_label = QLabel(date.today().strftime("%Y-%m-%d"))
        self.date_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 12px;")
        header.addWidget(self.date_label)
        layout.addLayout(header)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Application", "Time Spent", "Sessions", "Category"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

        # Bar chart
        chart_card = QFrame()
        chart_card.setObjectName("card")
        chart_card.setMaximumHeight(280)
        c_layout = QVBoxLayout(chart_card)
        self.bar_chart = TopAppsBarChart()
        c_layout.addWidget(self.bar_chart)
        layout.addWidget(chart_card)

    def refresh(self):
        try:
            data = self.db.get_app_usage_today()
            self.table.setRowCount(len(data))
            for row, item in enumerate(data):
                self.table.setItem(row, 0, QTableWidgetItem(item["app_name"]))
                self.table.setItem(row, 1, QTableWidgetItem(
                    format_duration(item["total_duration"])))
                self.table.setItem(row, 2, QTableWidgetItem(str(item["session_count"])))

                cat = item.get("category", "neutral")
                cat_item = QTableWidgetItem(cat.capitalize())
                cat_colors = {
                    "productive": Colors.ACCENT_GREEN,
                    "distracting": Colors.ACCENT_RED,
                    "neutral": Colors.TEXT_SECONDARY,
                }
                cat_item.setForeground(QColor(cat_colors.get(cat, Colors.TEXT_SECONDARY)))
                self.table.setItem(row, 3, cat_item)

            self.bar_chart.update_data(data)
        except Exception as e:
            logger.error(f"Apps page refresh error: {e}")


# ─────────────────────────────────────────────────────────────
# Page: Chrome Tabs
# ─────────────────────────────────────────────────────────────

class ChromePage(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db = db_manager
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("🌐 Chrome Tab Usage"))

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Domain", "Time Spent", "Visits", "Category"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

        pie_card = QFrame()
        pie_card.setObjectName("card")
        pie_card.setMaximumHeight(300)
        p_layout = QVBoxLayout(pie_card)
        self.pie_chart = ChromeTabPieChart()
        p_layout.addWidget(self.pie_chart)
        layout.addWidget(pie_card)

    def refresh(self):
        try:
            data = self.db.get_chrome_tabs_today()
            self.table.setRowCount(len(data))
            for row, item in enumerate(data):
                self.table.setItem(row, 0, QTableWidgetItem(item["domain"]))
                self.table.setItem(row, 1, QTableWidgetItem(
                    format_duration(item["total_duration"])))
                self.table.setItem(row, 2, QTableWidgetItem(str(item["visit_count"])))

                cat = item.get("category", "neutral")
                cat_item = QTableWidgetItem(cat.capitalize())
                cat_colors = {
                    "productive": Colors.ACCENT_GREEN,
                    "distracting": Colors.ACCENT_RED,
                    "neutral": Colors.TEXT_SECONDARY,
                }
                cat_item.setForeground(QColor(cat_colors.get(cat, Colors.TEXT_SECONDARY)))
                self.table.setItem(row, 3, cat_item)

            self.pie_chart.update_data(data)
        except Exception as e:
            logger.error(f"Chrome page refresh error: {e}")


# ─────────────────────────────────────────────────────────────
# Page: Reports
# ─────────────────────────────────────────────────────────────

class ReportsPage(QWidget):
    def __init__(self, db_manager, report_generator):
        super().__init__()
        self.db = db_manager
        self.gen = report_generator
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(16)

        layout.addWidget(SectionHeader("📈 Reports"))

        # Export buttons row
        btn_row = QHBoxLayout()
        self.btn_export_today = QPushButton("📥 Export Today CSV")
        self.btn_export_today.setObjectName("primary")
        self.btn_export_today.setFixedHeight(36)
        self.btn_export_today.clicked.connect(self._export_today)

        self.btn_export_summary = QPushButton("📊 Export Weekly Summary CSV")
        self.btn_export_summary.setFixedHeight(36)
        self.btn_export_summary.clicked.connect(self._export_summary)

        btn_row.addWidget(self.btn_export_today)
        btn_row.addWidget(self.btn_export_summary)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # Weekly chart
        weekly_card = QFrame()
        weekly_card.setObjectName("card")
        wc_layout = QVBoxLayout(weekly_card)
        wc_layout.addWidget(SectionHeader("7-Day Overview"))
        self.weekly_chart = WeeklyBarChart()
        wc_layout.addWidget(self.weekly_chart)
        layout.addWidget(weekly_card)

        # Daily summary table
        layout.addWidget(SectionHeader("Daily Summaries"))
        self.summary_table = QTableWidget()
        self.summary_table.setColumnCount(6)
        self.summary_table.setHorizontalHeaderLabels(
            ["Date", "Active Time", "Idle Time", "Productive", "Distracting", "Score"])
        self.summary_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.summary_table.setAlternatingRowColors(True)
        self.summary_table.verticalHeader().setVisible(False)
        self.summary_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.summary_table)

    def refresh(self):
        try:
            weekly = self.db.get_weekly_summary()
            self.weekly_chart.update_data(weekly)

            self.summary_table.setRowCount(len(weekly))
            for row, s in enumerate(sorted(weekly, key=lambda x: x["date"], reverse=True)):
                self.summary_table.setItem(row, 0, QTableWidgetItem(s["date"]))
                self.summary_table.setItem(row, 1, QTableWidgetItem(
                    format_duration(s.get("total_active_time", 0))))
                self.summary_table.setItem(row, 2, QTableWidgetItem(
                    format_duration(s.get("total_idle_time", 0))))
                self.summary_table.setItem(row, 3, QTableWidgetItem(
                    format_duration(s.get("productive_time", 0))))
                self.summary_table.setItem(row, 4, QTableWidgetItem(
                    format_duration(s.get("distracting_time", 0))))
                score = s.get("productivity_score", 0)
                score_item = QTableWidgetItem(f"{score:.1f}%")
                color = (Colors.ACCENT_GREEN if score >= 60
                         else Colors.ACCENT_ORANGE if score >= 30
                         else Colors.ACCENT_RED)
                score_item.setForeground(QColor(color))
                self.summary_table.setItem(row, 5, score_item)
        except Exception as e:
            logger.error(f"Reports page refresh error: {e}")

    def _export_today(self):
        try:
            path = self.gen.export_daily_csv()
            QMessageBox.information(self, "Export Successful",
                                    f"Report exported to:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "Export Failed", str(e))

    def _export_summary(self):
        try:
            path = self.gen.export_summary_csv()
            QMessageBox.information(self, "Export Successful",
                                    f"Summary exported to:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "Export Failed", str(e))


# ─────────────────────────────────────────────────────────────
# Page: Settings
# ─────────────────────────────────────────────────────────────

class SettingsPage(QWidget):
    settings_changed = pyqtSignal(dict)

    def __init__(self, settings: Dict):
        super().__init__()
        self.settings = settings.copy()
        self._init_ui()

    def _init_ui(self):
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(20)

        layout.addWidget(SectionHeader("⚙️ Settings"))

        # ── Thresholds ──
        thresh_card = QFrame()
        thresh_card.setObjectName("card")
        tl = QVBoxLayout(thresh_card)
        tl.addWidget(QLabel("Notification Thresholds", styleSheet=
            f"font-size: 13px; font-weight: 600; color: {Colors.TEXT_PRIMARY};"))
        tl.addSpacing(8)

        thresholds = self.settings.get("thresholds", {})
        grid = QGridLayout()
        grid.setSpacing(10)

        thresh_fields = [
            ("YouTube limit (minutes):", "youtube_minutes", 60),
            ("Instagram limit (minutes):", "instagram_minutes", 60),
            ("Netflix limit (minutes):", "netflix_minutes", 90),
            ("Total screen time limit (minutes):", "total_screen_minutes", 120),
        ]

        self._thresh_spins: Dict[str, QSpinBox] = {}
        for row, (label, key, default) in enumerate(thresh_fields):
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            spin = QSpinBox()
            spin.setRange(1, 600)
            spin.setValue(thresholds.get(key, default))
            spin.setSuffix(" min")
            self._thresh_spins[key] = spin
            grid.addWidget(lbl, row, 0)
            grid.addWidget(spin, row, 1)

        tl.addLayout(grid)
        layout.addWidget(thresh_card)

        # ── Idle timeout ──
        idle_card = QFrame()
        idle_card.setObjectName("card")
        il = QVBoxLayout(idle_card)
        il.addWidget(QLabel("Idle Detection", styleSheet=
            f"font-size: 13px; font-weight: 600; color: {Colors.TEXT_PRIMARY};"))
        idle_row = QHBoxLayout()
        idle_row.addWidget(QLabel("Idle timeout (seconds):",
                                   styleSheet=f"color: {Colors.TEXT_SECONDARY};"))
        self._idle_spin = QSpinBox()
        self._idle_spin.setRange(30, 3600)
        self._idle_spin.setValue(self.settings.get("idle_timeout_seconds", 300))
        self._idle_spin.setSuffix(" s")
        idle_row.addWidget(self._idle_spin)
        idle_row.addStretch()
        il.addLayout(idle_row)
        layout.addWidget(idle_card)

        # ── Notifications ──
        notif_card = QFrame()
        notif_card.setObjectName("card")
        nl = QVBoxLayout(notif_card)
        nl.addWidget(QLabel("Notifications", styleSheet=
            f"font-size: 13px; font-weight: 600; color: {Colors.TEXT_PRIMARY};"))
        self._notif_check = QCheckBox("Enable desktop notifications")
        self._notif_check.setChecked(self.settings.get("notifications_enabled", True))
        nl.addWidget(self._notif_check)
        layout.addWidget(notif_card)

        # ── Save button ──
        btn_row = QHBoxLayout()
        save_btn = QPushButton("💾 Save Settings")
        save_btn.setObjectName("primary")
        save_btn.setFixedHeight(38)
        save_btn.setFixedWidth(180)
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _save(self):
        """Collect values and emit settings_changed signal."""
        thresholds = {key: spin.value() for key, spin in self._thresh_spins.items()}
        self.settings["thresholds"] = thresholds
        self.settings["idle_timeout_seconds"] = self._idle_spin.value()
        self.settings["notifications_enabled"] = self._notif_check.isChecked()

        from utils.helpers import save_settings, invalidate_settings_cache
        if save_settings(self.settings):
            invalidate_settings_cache()
            self.settings_changed.emit(self.settings)
            QMessageBox.information(self, "Settings Saved", "Settings saved successfully!")
        else:
            QMessageBox.warning(self, "Error", "Failed to save settings.")


# ─────────────────────────────────────────────────────────────
# Main Window
# ─────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    """Main application window with sidebar navigation."""

    def __init__(self, db_manager, report_generator, tracker_controller,
                 settings: Dict):
        super().__init__()
        self.db = db_manager
        self.gen = report_generator
        self.tracker = tracker_controller
        self.settings = settings

        self.setWindowTitle("Screen Time Tracker")
        self.setMinimumSize(1100, 700)
        self.resize(1280, 800)

        self._init_ui()
        self._init_tray()
        self._init_timers()

        # Initial refresh
        self._current_page = 0
        self._refresh_current_page()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_h = QHBoxLayout(central)
        main_h.setContentsMargins(0, 0, 0, 0)
        main_h.setSpacing(0)

        # ── Sidebar ──
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # App logo / title
        logo_widget = QWidget()
        logo_widget.setStyleSheet(f"background-color: {Colors.BG_SIDEBAR};")
        logo_layout = QVBoxLayout(logo_widget)
        logo_layout.setContentsMargins(16, 20, 16, 16)
        logo_title = QLabel("⏱ Screen Tracker")
        logo_title.setStyleSheet(
            f"font-size: 15px; font-weight: 700; color: {Colors.TEXT_PRIMARY}; "
            "letter-spacing: 0.5px;")
        logo_sub = QLabel("Activity Monitor")
        logo_sub.setStyleSheet(f"font-size: 11px; color: {Colors.TEXT_MUTED};")
        logo_layout.addWidget(logo_title)
        logo_layout.addWidget(logo_sub)
        sidebar_layout.addWidget(logo_widget)

        # Divider
        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet(f"color: {Colors.BORDER};")
        sidebar_layout.addWidget(div)
        sidebar_layout.addSpacing(8)

        # Nav buttons
        self._nav_buttons: List[SidebarButton] = []
        nav_items = [
            ("📊", "Dashboard", 0),
            ("📱", "Apps",      1),
            ("🌐", "Chrome",    2),
            ("📈", "Reports",   3),
            ("⚙️", "Settings",  4),
        ]
        for icon, text, idx in nav_items:
            btn = SidebarButton(icon, text, idx)
            btn.clicked.connect(lambda checked, i=idx: self._switch_page(i))
            sidebar_layout.addWidget(btn)
            self._nav_buttons.append(btn)

        sidebar_layout.addStretch()

        # Tracking status + Start/Stop
        status_widget = QWidget()
        status_widget.setStyleSheet(
            f"background-color: {Colors.BG_SIDEBAR}; border-top: 1px solid {Colors.BORDER};")
        sl = QVBoxLayout(status_widget)
        sl.setContentsMargins(12, 12, 12, 12)

        self.status_dot = QLabel("● Tracking Active")
        self.status_dot.setStyleSheet(
            f"color: {Colors.ACCENT_GREEN}; font-size: 12px; font-weight: 600;")
        sl.addWidget(self.status_dot)

        self.toggle_btn = QPushButton("⏹ Stop Tracking")
        self.toggle_btn.setObjectName("danger")
        self.toggle_btn.setFixedHeight(34)
        self.toggle_btn.clicked.connect(self._toggle_tracking)
        sl.addWidget(self.toggle_btn)

        sidebar_layout.addWidget(status_widget)

        # ── Content stack (manual switching) ──
        self.content_area = QWidget()
        self.content_area.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        content_layout = QVBoxLayout(self.content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)

        # Create pages
        self.dashboard_page = DashboardPage(self.db)
        self.apps_page      = AppsPage(self.db)
        self.chrome_page    = ChromePage(self.db)
        self.reports_page   = ReportsPage(self.db, self.gen)
        self.settings_page  = SettingsPage(self.settings)
        self.settings_page.settings_changed.connect(self._on_settings_changed)

        self._pages = [
            self.dashboard_page,
            self.apps_page,
            self.chrome_page,
            self.reports_page,
            self.settings_page,
        ]

        # Stack all pages, hide all but first
        for i, page in enumerate(self._pages):
            content_layout.addWidget(page)
            page.setVisible(i == 0)

        main_h.addWidget(sidebar)
        main_h.addWidget(self.content_area)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Screen Time Tracker — Ready")

        # Set first button active
        self._nav_buttons[0].setChecked(True)

    def _switch_page(self, index: int):
        for i, (btn, page) in enumerate(zip(self._nav_buttons, self._pages)):
            btn.setChecked(i == index)
            page.setVisible(i == index)
        self._current_page = index
        self._refresh_current_page()

    def _refresh_current_page(self):
        page = self._pages[self._current_page]
        if hasattr(page, "refresh"):
            try:
                page.refresh()
            except Exception as e:
                logger.error(f"Page {self._current_page} refresh error: {e}")
        self.status_bar.showMessage(
            f"Last updated: {datetime.now().strftime('%H:%M:%S')}")

    def _toggle_tracking(self):
        if self.tracker.is_running:
            self.tracker.stop()
            self.status_dot.setText("● Tracking Stopped")
            self.status_dot.setStyleSheet(
                f"color: {Colors.ACCENT_RED}; font-size: 12px; font-weight: 600;")
            self.toggle_btn.setText("▶ Start Tracking")
            self.toggle_btn.setObjectName("success")
            self.toggle_btn.style().unpolish(self.toggle_btn)
            self.toggle_btn.style().polish(self.toggle_btn)
        else:
            self.tracker.start()
            self.status_dot.setText("● Tracking Active")
            self.status_dot.setStyleSheet(
                f"color: {Colors.ACCENT_GREEN}; font-size: 12px; font-weight: 600;")
            self.toggle_btn.setText("⏹ Stop Tracking")
            self.toggle_btn.setObjectName("danger")
            self.toggle_btn.style().unpolish(self.toggle_btn)
            self.toggle_btn.style().polish(self.toggle_btn)

    def _on_settings_changed(self, new_settings: Dict):
        self.settings = new_settings
        if hasattr(self, "tracker") and self.tracker:
            self.tracker.update_settings(new_settings)
        logger.info("Settings updated in main window")

    def _init_timers(self):
        # Auto-refresh every 30 seconds
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self._refresh_current_page)
        self.refresh_timer.start(30_000)

    def _init_tray(self):
        """Set up system tray icon."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self)
        # Use a default icon; a real .ico can be set here
        self.tray.setIcon(self.style().standardIcon(
            self.style().SP_ComputerIcon))
        self.tray.setToolTip("Screen Time Tracker")

        tray_menu = QMenu()
        show_action   = QAction("Show Dashboard", self)
        toggle_action = QAction("Stop Tracking", self)
        quit_action   = QAction("Quit", self)

        show_action.triggered.connect(self.show)
        toggle_action.triggered.connect(self._toggle_tracking)
        quit_action.triggered.connect(QApplication.quit)

        tray_menu.addAction(show_action)
        tray_menu.addAction(toggle_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)

        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(
            lambda reason: self.show() if reason == QSystemTrayIcon.DoubleClick else None)
        self.tray.show()

    def closeEvent(self, event):
        """Minimize to tray on close instead of quitting."""
        if QSystemTrayIcon.isSystemTrayAvailable() and hasattr(self, "tray"):
            event.ignore()
            self.hide()
            self.tray.showMessage(
                "Screen Time Tracker",
                "Still running in the system tray. Right-click to quit.",
                QSystemTrayIcon.Information, 3000,
            )
        else:
            event.accept()
