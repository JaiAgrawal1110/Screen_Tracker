"""
gui/charts.py
Matplotlib-based chart widgets embedded in PyQt5 for the dashboard.
"""

import logging
from typing import List, Dict, Tuple

import matplotlib
matplotlib.use("Qt5Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PyQt5.QtWidgets import QSizePolicy

from gui.theme import Colors

logger = logging.getLogger(__name__)

# Global matplotlib style
plt.rcParams.update({
    "figure.facecolor":  Colors.BG_CARD,
    "axes.facecolor":    Colors.BG_CARD,
    "axes.edgecolor":    Colors.BORDER,
    "axes.labelcolor":   Colors.TEXT_SECONDARY,
    "xtick.color":       Colors.TEXT_SECONDARY,
    "ytick.color":       Colors.TEXT_SECONDARY,
    "text.color":        Colors.TEXT_PRIMARY,
    "grid.color":        Colors.BORDER,
    "grid.alpha":        0.5,
    "font.family":       "DejaVu Sans",
    "font.size":         10,
    "axes.titlesize":    12,
    "axes.titleweight":  "bold",
    "axes.titlecolor":   Colors.TEXT_PRIMARY,
})


class BaseChart(FigureCanvas):
    """Base class for all chart widgets."""

    def __init__(self, width: int = 5, height: int = 3, dpi: int = 100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, tight_layout=True)
        self.fig.patch.set_facecolor(Colors.BG_CARD)
        super().__init__(self.fig)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet(f"background-color: {Colors.BG_CARD};")

    def clear(self):
        self.fig.clear()
        self.draw()


# ─────────────────────────────────────────────────────────────
# Bar Chart — Top Apps
# ─────────────────────────────────────────────────────────────

class TopAppsBarChart(BaseChart):
    """Horizontal bar chart showing top apps by time spent."""

    def __init__(self):
        super().__init__(width=5, height=3)
        self._ax = None

    def update_data(self, app_data: List[Dict]):
        """
        app_data: list of {app_name, total_duration, category}
        """
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        self._ax = ax

        if not app_data:
            ax.text(0.5, 0.5, "No data yet", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED, fontsize=12)
            self.draw()
            return

        # Take top 8
        data = app_data[:8]
        names = [d["app_name"][:20] for d in data]
        durations = [d["total_duration"] / 60 for d in data]  # minutes
        colors = [
            Colors.ACCENT_GREEN if d.get("category") == "productive"
            else Colors.ACCENT_RED if d.get("category") == "distracting"
            else Colors.ACCENT_BLUE
            for d in data
        ]

        bars = ax.barh(names[::-1], durations[::-1], color=colors[::-1],
                       height=0.6, edgecolor="none")

        # Value labels
        for bar, val in zip(bars, durations[::-1]):
            label = f"{val:.0f}m" if val < 60 else f"{val/60:.1f}h"
            ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                    label, va="center", color=Colors.TEXT_SECONDARY, fontsize=9)

        ax.set_xlabel("Minutes", color=Colors.TEXT_SECONDARY)
        ax.set_title("Top Apps Today", pad=10)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(Colors.BORDER)
        ax.spines["bottom"].set_color(Colors.BORDER)
        ax.grid(axis="x", alpha=0.3)
        ax.set_xlim(0, max(durations) * 1.2 if durations else 1)

        # Legend
        legend_items = [
            mpatches.Patch(color=Colors.ACCENT_GREEN, label="Productive"),
            mpatches.Patch(color=Colors.ACCENT_RED, label="Distracting"),
            mpatches.Patch(color=Colors.ACCENT_BLUE, label="Neutral"),
        ]
        ax.legend(handles=legend_items, loc="lower right",
                  facecolor=Colors.BG_CARD, edgecolor=Colors.BORDER,
                  labelcolor=Colors.TEXT_SECONDARY, fontsize=9)

        self.fig.tight_layout()
        self.draw()


# ─────────────────────────────────────────────────────────────
# Pie Chart — Chrome Tab Usage
# ─────────────────────────────────────────────────────────────

class ChromeTabPieChart(BaseChart):
    """Donut pie chart showing Chrome tab usage distribution."""

    def __init__(self):
        super().__init__(width=4, height=3)

    def update_data(self, tab_data: List[Dict]):
        """
        tab_data: list of {domain, total_duration}
        """
        self.fig.clear()
        ax = self.fig.add_subplot(111)

        if not tab_data:
            ax.text(0.5, 0.5, "No Chrome data yet", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED, fontsize=12)
            ax.axis("off")
            self.draw()
            return

        # Take top 6, group rest as "Other"
        data = tab_data[:6]
        labels = [d["domain"][:18] for d in data]
        sizes = [d["total_duration"] for d in data]

        if len(tab_data) > 6:
            other = sum(d["total_duration"] for d in tab_data[6:])
            if other > 0:
                labels.append("Other")
                sizes.append(other)

        chart_colors = Colors.CHART_COLORS[:len(labels)]

        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=None,
            colors=chart_colors,
            autopct="%1.1f%%",
            startangle=90,
            pctdistance=0.75,
            wedgeprops={"edgecolor": Colors.BG_CARD, "linewidth": 2,
                        "antialiased": True},
        )

        # Style percentage text
        for autotext in autotexts:
            autotext.set_color(Colors.TEXT_PRIMARY)
            autotext.set_fontsize(8)

        # Donut hole
        centre_circle = plt.Circle((0, 0), 0.55, fc=Colors.BG_CARD)
        ax.add_artist(centre_circle)

        ax.set_title("Chrome Tab Usage", pad=10)

        # Legend outside
        ax.legend(wedges, labels, loc="lower center", bbox_to_anchor=(0.5, -0.12),
                  ncol=3, facecolor=Colors.BG_CARD, edgecolor=Colors.BORDER,
                  labelcolor=Colors.TEXT_SECONDARY, fontsize=8)

        self.fig.tight_layout()
        self.draw()


# ─────────────────────────────────────────────────────────────
# Line Chart — Usage Over Time (hourly)
# ─────────────────────────────────────────────────────────────

class HourlyUsageLineChart(BaseChart):
    """Line chart showing active time per hour throughout the day."""

    def __init__(self):
        super().__init__(width=6, height=2.5)

    def update_data(self, hourly_data: List[Dict]):
        """
        hourly_data: list of {hour (str "HH"), total_duration (seconds)}
        """
        self.fig.clear()
        ax = self.fig.add_subplot(111)

        # Build full 24h dataset
        hour_map = {int(d["hour"]): d["total_duration"] / 60 for d in hourly_data}
        hours = list(range(24))
        values = [hour_map.get(h, 0) for h in hours]
        labels = [f"{h:02d}:00" for h in hours]

        if not any(v > 0 for v in values):
            ax.text(0.5, 0.5, "No hourly data yet", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED, fontsize=12)
            self.draw()
            return

        ax.fill_between(hours, values, alpha=0.15, color=Colors.ACCENT_BLUE)
        ax.plot(hours, values, color=Colors.ACCENT_BLUE, linewidth=2,
                marker="o", markersize=3, markerfacecolor=Colors.ACCENT_BLUE)

        ax.set_xticks(range(0, 24, 3))
        ax.set_xticklabels([f"{h:02d}h" for h in range(0, 24, 3)],
                           fontsize=8, color=Colors.TEXT_SECONDARY)
        ax.set_ylabel("Minutes", fontsize=9, color=Colors.TEXT_SECONDARY)
        ax.set_title("Activity by Hour", pad=8)
        ax.set_xlim(0, 23)
        ax.set_ylim(0, max(values) * 1.3 if max(values) > 0 else 5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(Colors.BORDER)
        ax.spines["bottom"].set_color(Colors.BORDER)
        ax.grid(axis="y", alpha=0.3)

        self.fig.tight_layout()
        self.draw()


# ─────────────────────────────────────────────────────────────
# Weekly Bar Chart
# ─────────────────────────────────────────────────────────────

class WeeklyBarChart(BaseChart):
    """Grouped bar chart for weekly active vs idle time."""

    def __init__(self):
        super().__init__(width=6, height=2.5)

    def update_data(self, weekly_data: List[Dict]):
        """
        weekly_data: list of {date, total_active_time, total_idle_time, productivity_score}
        """
        self.fig.clear()
        ax = self.fig.add_subplot(111)

        if not weekly_data:
            ax.text(0.5, 0.5, "No weekly data yet", ha="center", va="center",
                    transform=ax.transAxes, color=Colors.TEXT_MUTED, fontsize=12)
            self.draw()
            return

        data = sorted(weekly_data, key=lambda x: x["date"])
        dates = [d["date"][5:] for d in data]  # MM-DD
        active = [d["total_active_time"] / 3600 for d in data]  # hours
        idle = [d["total_idle_time"] / 3600 for d in data]

        x = range(len(dates))
        width = 0.35

        ax.bar([i - width/2 for i in x], active, width, label="Active",
               color=Colors.ACCENT_BLUE, edgecolor="none")
        ax.bar([i + width/2 for i in x], idle, width, label="Idle",
               color=Colors.BG_HOVER, edgecolor="none")

        ax.set_xticks(list(x))
        ax.set_xticklabels(dates, fontsize=9, color=Colors.TEXT_SECONDARY)
        ax.set_ylabel("Hours", fontsize=9, color=Colors.TEXT_SECONDARY)
        ax.set_title("Weekly Overview", pad=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(Colors.BORDER)
        ax.spines["bottom"].set_color(Colors.BORDER)
        ax.grid(axis="y", alpha=0.3)
        ax.legend(facecolor=Colors.BG_CARD, edgecolor=Colors.BORDER,
                  labelcolor=Colors.TEXT_SECONDARY, fontsize=9)

        self.fig.tight_layout()
        self.draw()
