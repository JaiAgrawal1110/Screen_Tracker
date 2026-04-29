"""
gui/theme.py
Dark mode theme definitions and stylesheet for the PyQt5 GUI.
"""

from PyQt5.QtGui import QColor, QPalette, QFont
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt


# ─────────────────────────────────────────────────────────────
# Color Palette
# ─────────────────────────────────────────────────────────────

class Colors:
    # Backgrounds
    BG_DARKEST   = "#0D1117"
    BG_DARK      = "#161B22"
    BG_CARD      = "#21262D"
    BG_HOVER     = "#30363D"
    BG_SIDEBAR   = "#010409"

    # Accents
    ACCENT_BLUE    = "#58A6FF"
    ACCENT_GREEN   = "#3FB950"
    ACCENT_ORANGE  = "#F0883E"
    ACCENT_RED     = "#F85149"
    ACCENT_PURPLE  = "#BC8CFF"
    ACCENT_YELLOW  = "#E3B341"

    # Text
    TEXT_PRIMARY   = "#E6EDF3"
    TEXT_SECONDARY = "#8B949E"
    TEXT_MUTED     = "#484F58"
    TEXT_LINK      = "#58A6FF"

    # Borders
    BORDER         = "#30363D"
    BORDER_FOCUS   = "#58A6FF"

    # Charts
    CHART_COLORS = [
        "#58A6FF", "#3FB950", "#F0883E",
        "#BC8CFF", "#E3B341", "#F85149",
        "#79C0FF", "#56D364", "#FFA657",
    ]


# ─────────────────────────────────────────────────────────────
# Stylesheets
# ─────────────────────────────────────────────────────────────

MAIN_STYLESHEET = f"""
/* ── Global ── */
QWidget {{
    background-color: {Colors.BG_DARK};
    color: {Colors.TEXT_PRIMARY};
    font-family: 'Segoe UI', 'Inter', Arial, sans-serif;
    font-size: 13px;
}}

/* ── Main Window ── */
QMainWindow {{
    background-color: {Colors.BG_DARKEST};
}}

/* ── Sidebar ── */
#sidebar {{
    background-color: {Colors.BG_SIDEBAR};
    border-right: 1px solid {Colors.BORDER};
    min-width: 220px;
    max-width: 220px;
}}

#sidebar QPushButton {{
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

#sidebar QPushButton:hover {{
    background-color: {Colors.BG_HOVER};
    color: {Colors.TEXT_PRIMARY};
}}

#sidebar QPushButton[active="true"] {{
    background-color: {Colors.BG_CARD};
    color: {Colors.ACCENT_BLUE};
    border-left: 3px solid {Colors.ACCENT_BLUE};
}}

/* ── Cards ── */
.card {{
    background-color: {Colors.BG_CARD};
    border: 1px solid {Colors.BORDER};
    border-radius: 12px;
    padding: 16px;
}}

QFrame#card {{
    background-color: {Colors.BG_CARD};
    border: 1px solid {Colors.BORDER};
    border-radius: 12px;
}}

/* ── Labels ── */
QLabel#title {{
    font-size: 22px;
    font-weight: 700;
    color: {Colors.TEXT_PRIMARY};
}}

QLabel#subtitle {{
    font-size: 12px;
    color: {Colors.TEXT_SECONDARY};
}}

QLabel#metric-value {{
    font-size: 28px;
    font-weight: 700;
    color: {Colors.TEXT_PRIMARY};
}}

QLabel#metric-label {{
    font-size: 12px;
    color: {Colors.TEXT_SECONDARY};
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

QLabel#section-header {{
    font-size: 15px;
    font-weight: 600;
    color: {Colors.TEXT_PRIMARY};
    padding-bottom: 4px;
    border-bottom: 1px solid {Colors.BORDER};
}}

/* ── Buttons ── */
QPushButton {{
    background-color: {Colors.BG_HOVER};
    color: {Colors.TEXT_PRIMARY};
    border: 1px solid {Colors.BORDER};
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {Colors.BG_CARD};
    border-color: {Colors.ACCENT_BLUE};
}}

QPushButton:pressed {{
    background-color: {Colors.BG_DARKEST};
}}

QPushButton#primary {{
    background-color: {Colors.ACCENT_BLUE};
    color: white;
    border: none;
    font-weight: 600;
}}

QPushButton#primary:hover {{
    background-color: #79C0FF;
}}

QPushButton#danger {{
    background-color: {Colors.ACCENT_RED};
    color: white;
    border: none;
    font-weight: 600;
}}

QPushButton#danger:hover {{
    background-color: #FF7B72;
}}

QPushButton#success {{
    background-color: {Colors.ACCENT_GREEN};
    color: white;
    border: none;
    font-weight: 600;
}}

/* ── Tables ── */
QTableWidget {{
    background-color: {Colors.BG_CARD};
    alternate-background-color: {Colors.BG_DARK};
    border: 1px solid {Colors.BORDER};
    border-radius: 8px;
    gridline-color: {Colors.BORDER};
    selection-background-color: {Colors.BG_HOVER};
}}

QTableWidget::item {{
    padding: 6px 12px;
    color: {Colors.TEXT_PRIMARY};
    border: none;
}}

QTableWidget::item:selected {{
    background-color: {Colors.BG_HOVER};
    color: {Colors.ACCENT_BLUE};
}}

QHeaderView::section {{
    background-color: {Colors.BG_DARKEST};
    color: {Colors.TEXT_SECONDARY};
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    padding: 8px 12px;
    border: none;
    border-bottom: 1px solid {Colors.BORDER};
}}

/* ── Scroll Bars ── */
QScrollBar:vertical {{
    background: {Colors.BG_DARKEST};
    width: 8px;
    margin: 0;
    border-radius: 4px;
}}

QScrollBar::handle:vertical {{
    background: {Colors.BG_HOVER};
    border-radius: 4px;
    min-height: 20px;
}}

QScrollBar::handle:vertical:hover {{
    background: {Colors.TEXT_MUTED};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
    background: none;
}}

QScrollBar:horizontal {{
    background: {Colors.BG_DARKEST};
    height: 8px;
    margin: 0;
    border-radius: 4px;
}}

QScrollBar::handle:horizontal {{
    background: {Colors.BG_HOVER};
    border-radius: 4px;
    min-width: 20px;
}}

/* ── Tab Widget ── */
QTabWidget::pane {{
    border: 1px solid {Colors.BORDER};
    background: {Colors.BG_DARK};
    border-radius: 8px;
}}

QTabBar::tab {{
    background: {Colors.BG_DARKEST};
    color: {Colors.TEXT_SECONDARY};
    padding: 8px 20px;
    border: 1px solid {Colors.BORDER};
    border-bottom: none;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
    font-size: 13px;
}}

QTabBar::tab:selected {{
    background: {Colors.BG_DARK};
    color: {Colors.ACCENT_BLUE};
    border-bottom: 2px solid {Colors.ACCENT_BLUE};
}}

QTabBar::tab:hover {{
    background: {Colors.BG_HOVER};
    color: {Colors.TEXT_PRIMARY};
}}

/* ── Progress Bar ── */
QProgressBar {{
    background-color: {Colors.BG_DARKEST};
    border: 1px solid {Colors.BORDER};
    border-radius: 6px;
    height: 10px;
    text-align: center;
    font-size: 11px;
    color: {Colors.TEXT_SECONDARY};
}}

QProgressBar::chunk {{
    background-color: {Colors.ACCENT_BLUE};
    border-radius: 6px;
}}

/* ── ComboBox ── */
QComboBox {{
    background-color: {Colors.BG_CARD};
    color: {Colors.TEXT_PRIMARY};
    border: 1px solid {Colors.BORDER};
    border-radius: 6px;
    padding: 6px 12px;
    min-width: 120px;
}}

QComboBox:hover {{
    border-color: {Colors.ACCENT_BLUE};
}}

QComboBox QAbstractItemView {{
    background-color: {Colors.BG_CARD};
    color: {Colors.TEXT_PRIMARY};
    border: 1px solid {Colors.BORDER};
    selection-background-color: {Colors.BG_HOVER};
}}

/* ── Spinbox / LineEdit ── */
QSpinBox, QLineEdit {{
    background-color: {Colors.BG_CARD};
    color: {Colors.TEXT_PRIMARY};
    border: 1px solid {Colors.BORDER};
    border-radius: 6px;
    padding: 6px 12px;
}}

QSpinBox:focus, QLineEdit:focus {{
    border-color: {Colors.ACCENT_BLUE};
    outline: none;
}}

/* ── CheckBox ── */
QCheckBox {{
    color: {Colors.TEXT_PRIMARY};
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {Colors.BORDER};
    border-radius: 4px;
    background: {Colors.BG_CARD};
}}

QCheckBox::indicator:checked {{
    background: {Colors.ACCENT_BLUE};
    border-color: {Colors.ACCENT_BLUE};
}}

/* ── Tooltip ── */
QToolTip {{
    background-color: {Colors.BG_CARD};
    color: {Colors.TEXT_PRIMARY};
    border: 1px solid {Colors.BORDER};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 12px;
}}

/* ── Status Bar ── */
QStatusBar {{
    background-color: {Colors.BG_DARKEST};
    color: {Colors.TEXT_SECONDARY};
    border-top: 1px solid {Colors.BORDER};
    font-size: 12px;
    padding: 4px 8px;
}}
"""


def apply_dark_theme(app: QApplication):
    """Apply dark palette and stylesheet to the application."""
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(Colors.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(Colors.TEXT_PRIMARY))
    palette.setColor(QPalette.Base, QColor(Colors.BG_CARD))
    palette.setColor(QPalette.AlternateBase, QColor(Colors.BG_DARKEST))
    palette.setColor(QPalette.ToolTipBase, QColor(Colors.BG_CARD))
    palette.setColor(QPalette.ToolTipText, QColor(Colors.TEXT_PRIMARY))
    palette.setColor(QPalette.Text, QColor(Colors.TEXT_PRIMARY))
    palette.setColor(QPalette.Button, QColor(Colors.BG_HOVER))
    palette.setColor(QPalette.ButtonText, QColor(Colors.TEXT_PRIMARY))
    palette.setColor(QPalette.BrightText, QColor(Colors.ACCENT_BLUE))
    palette.setColor(QPalette.Link, QColor(Colors.ACCENT_BLUE))
    palette.setColor(QPalette.Highlight, QColor(Colors.ACCENT_BLUE))
    palette.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor(Colors.TEXT_MUTED))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(Colors.TEXT_MUTED))

    app.setPalette(palette)
    app.setStyleSheet(MAIN_STYLESHEET)
