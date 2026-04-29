"""
reports/report_generator.py
Generates daily usage reports and exports them as CSV files.
"""

import csv
import logging
import os
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generates and exports usage reports from the database."""

    def __init__(self, db_manager, export_dir: str = "reports/exports"):
        self.db = db_manager
        self.export_dir = export_dir
        os.makedirs(self.export_dir, exist_ok=True)

    # ─────────────────────────────────────────────
    # Daily Report
    # ─────────────────────────────────────────────

    def generate_daily_report(self, target_date: str = None) -> Dict:
        """
        Build a comprehensive daily report dictionary.

        Returns a dict with:
          - date, summary, top_apps, top_websites,
            productivity_score, hourly_usage, recommendations
        """
        if target_date is None:
            target_date = date.today().strftime("%Y-%m-%d")

        # Refresh summary in DB
        self.db.update_daily_summary(target_date)

        summary = self.db.get_daily_summary(target_date) or {}
        top_apps = self.db.get_app_usage_by_date(target_date)[:10]
        top_websites = self.db.get_chrome_tabs_by_date(target_date)[:10]
        hourly = self.db.get_hourly_app_usage_today()

        # Build recommendations
        recommendations = self._build_recommendations(summary, top_websites)

        return {
            "date": target_date,
            "summary": summary,
            "top_apps": top_apps,
            "top_websites": top_websites,
            "hourly_usage": hourly,
            "productivity_score": summary.get("productivity_score", 0),
            "recommendations": recommendations,
        }

    def _build_recommendations(self, summary: Dict, top_websites: List[Dict]) -> List[str]:
        """Generate actionable recommendations based on usage data."""
        recs = []
        total_active = summary.get("total_active_time", 0)
        productivity_score = summary.get("productivity_score", 0)
        distracting_time = summary.get("distracting_time", 0)

        if total_active > 6 * 3600:
            recs.append("🧘 You've been at your screen for over 6 hours. Take a longer break!")
        elif total_active > 3 * 3600:
            recs.append("⏰ Consider the 20-20-20 rule: every 20 min, look at something 20ft away.")

        if productivity_score < 30:
            recs.append("📉 Productivity score is low. Try blocking distracting sites.")
        elif productivity_score > 70:
            recs.append("🏆 Great productivity score today! Keep it up.")

        for site in top_websites:
            if site.get("category") == "distracting" and site.get("total_duration", 0) > 3600:
                recs.append(
                    f"⚠️ You spent {site['total_duration']//60:.0f} minutes on {site['domain']}. "
                    "Consider setting a time limit."
                )
            if len(recs) >= 4:
                break

        if not recs:
            recs.append("✅ Looking good! Keep monitoring your habits.")

        return recs

    # ─────────────────────────────────────────────
    # Weekly Report
    # ─────────────────────────────────────────────

    def generate_weekly_report(self) -> Dict:
        """Build a 7-day summary report."""
        today = date.today()
        start = (today - timedelta(days=6)).strftime("%Y-%m-%d")
        end = today.strftime("%Y-%m-%d")

        weekly_summaries = self.db.get_weekly_summary()
        app_usage = self.db.get_app_usage_range(start, end)

        total_active = sum(s.get("total_active_time", 0) for s in weekly_summaries)
        total_idle = sum(s.get("total_idle_time", 0) for s in weekly_summaries)
        avg_productivity = (
            sum(s.get("productivity_score", 0) for s in weekly_summaries)
            / len(weekly_summaries)
            if weekly_summaries
            else 0
        )

        return {
            "start_date": start,
            "end_date": end,
            "daily_summaries": weekly_summaries,
            "total_active_seconds": total_active,
            "total_idle_seconds": total_idle,
            "average_productivity_score": round(avg_productivity, 1),
            "app_usage": app_usage,
        }

    # ─────────────────────────────────────────────
    # CSV Export
    # ─────────────────────────────────────────────

    def export_daily_csv(self, target_date: str = None) -> str:
        """Export raw app + chrome data for a date to CSV. Returns file path."""
        if target_date is None:
            target_date = date.today().strftime("%Y-%m-%d")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{target_date}_{timestamp}.csv"
        filepath = os.path.join(self.export_dir, filename)

        apps = self.db.get_all_apps_raw(target_date)
        chrome = self.db.get_all_chrome_raw(target_date)

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)

            # App usage section
            writer.writerow(["=== APP USAGE ==="])
            if apps:
                writer.writerow(apps[0].keys())
                for row in apps:
                    writer.writerow(row.values())
            else:
                writer.writerow(["No app usage data for this date"])

            writer.writerow([])  # blank line

            # Chrome usage section
            writer.writerow(["=== CHROME TAB USAGE ==="])
            if chrome:
                writer.writerow(chrome[0].keys())
                for row in chrome:
                    writer.writerow(row.values())
            else:
                writer.writerow(["No Chrome usage data for this date"])

        logger.info(f"CSV exported: {filepath}")
        return filepath

    def export_summary_csv(self, days: int = 7) -> str:
        """Export daily summary for last N days to CSV. Returns file path."""
        summaries = self.db.get_weekly_summary()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"summary_{days}day_{timestamp}.csv"
        filepath = os.path.join(self.export_dir, filename)

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if summaries:
                writer.writerow(summaries[0].keys())
                for row in summaries:
                    writer.writerow(row.values())
            else:
                writer.writerow(["No summary data available"])

        logger.info(f"Summary CSV exported: {filepath}")
        return filepath
