"""HELHa look & feel: UI stylesheet and diagram drawing palette."""
from PyQt5.QtGui import QColor, QFont

# HELHa palette (helha.be, Informatique industrielle — Charleroi):
# logo teal #009790, logo slate #3F4A56, body text #424D58, light grey #F5F5F5,
# link blue #004372, call-to-action red #D85252.
ACCENT = "#009790"
ACCENT_LIGHT = "#1BAEA6"
ACCENT_DARK = "#00736E"
ACCENT_PALE = "#E3F4F3"
SLATE = "#3F4A56"
SLATE_2 = "#4D5966"
LINK_BLUE = "#004372"
CTA_RED = "#D85252"
GREY_BG = "#F5F5F5"
GREY_LINE = "#D4D4D4"
TEXT = "#2F3742"
TEXT_MUTED = "#6B7480"


class DiagramStyle:
    """Colours used to draw diagram elements. `mode` is 'helha' or 'nb' (black & white)."""

    def __init__(self, mode="helha"):
        self.set_mode(mode)

    def set_mode(self, mode):
        self.mode = mode
        nb = mode == "nb"
        self.line = QColor("#000000" if nb else "#1F2328")
        self.text = QColor("#000000" if nb else "#2F3742")
        self.muted = QColor("#333333" if nb else "#5D6874")
        white = QColor("#FFFFFF")
        self.class_fill = white
        self.class_head = white if nb else QColor("#DFF1F0")
        self.object_fill = white
        self.object_head = white if nb else QColor("#EEF2F5")
        self.usecase_fill = white if nb else QColor("#E3F4F3")
        self.system_fill = white if nb else QColor("#F7F6F3")
        self.system_border = QColor("#000000" if nb else "#8A8F98")
        self.action_fill = white if nb else QColor("#EEF2F5")
        self.action_border = QColor("#000000" if nb else "#3F4A56")
        self.decision_fill = white if nb else QColor("#E3F4F3")
        self.state_fill = white if nb else QColor("#EEF2F5")
        self.note_fill = white if nb else QColor("#FFF7E1")
        self.note_border = QColor("#000000" if nb else "#B08A2E")
        self.lane_head = white if nb else QColor("#EEF1F4")
        self.lifeline_head = white
        self.activation_fill = white if nb else QColor("#EEF2F5")
        self.fragment_tag = white if nb else QColor("#E3F4F3")
        self.select = QColor(ACCENT)
        self.font_size = 9.5

    def font(self, bold=False, italic=False, underline=False, size_delta=0.0):
        f = QFont("DejaVu Sans")
        # pixel sizes keep measurements identical on screen, in PNG, SVG and PDF exports
        f.setPixelSize(max(6, round((self.font_size + size_delta) * 96 / 72)))
        f.setBold(bold)
        f.setItalic(italic)
        f.setUnderline(underline)
        return f


STYLE = DiagramStyle()


STYLESHEET = f"""
QMainWindow, QDialog {{ background: {GREY_BG}; }}
QWidget {{ font-family: "DejaVu Sans", "Noto Sans", sans-serif; font-size: 10pt; color: {TEXT}; }}
QToolTip {{ background: {SLATE}; color: white; border: 0; padding: 5px 8px; }}

/* header toolbar */
QToolBar#header {{ background: {SLATE}; border: 0; padding: 4px 8px; spacing: 2px; }}
QToolBar#header QToolButton {{ color: #E8EAED; background: transparent; border: 0; border-radius: 6px;
    padding: 5px 9px; }}
QToolBar#header QToolButton:hover {{ background: {SLATE_2}; color: white; }}
QToolBar#header QToolButton:pressed, QToolBar#header QToolButton:checked {{ background: {ACCENT}; color: white; }}
QToolBar#header QToolButton:disabled {{ color: #6B7280; }}
QToolBar#header QToolButton::menu-indicator {{ image: none; }}
QToolBar#header::separator {{ background: #5A6673; width: 1px; margin: 6px 6px; }}
QLabel#brand {{ color: white; font-size: 13pt; font-weight: bold; padding: 0 4px 0 2px; }}
QLabel#brandTag {{ color: {ACCENT_LIGHT}; font-size: 8.5pt; font-weight: bold; letter-spacing: 1px; padding-right: 14px; }}

QMenuBar {{ background: {SLATE}; color: #E8EAED; border: 0; }}
QMenuBar::item {{ background: transparent; padding: 5px 10px; color: #E8EAED; }}
QMenuBar::item:selected {{ background: {ACCENT}; color: white; border-radius: 4px; }}
QMenu {{ background: white; border: 1px solid {GREY_LINE}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px 6px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {ACCENT_PALE}; color: {ACCENT_DARK}; }}
QMenu::separator {{ height: 1px; background: {GREY_LINE}; margin: 4px 6px; }}

QDockWidget {{ titlebar-close-icon: none; font-weight: bold; }}
QDockWidget::title {{ background: white; padding: 8px 10px; border-bottom: 2px solid {ACCENT}; text-align: left; }}

/* palette */
QWidget#palette {{ background: white; }}
QLabel.section {{ color: {ACCENT}; font-size: 8pt; font-weight: bold; letter-spacing: 1px; padding: 10px 4px 4px 4px; }}
QToolButton.tool {{ background: white; border: 1px solid transparent; border-radius: 8px; padding: 4px;
    font-size: 8pt; color: {TEXT}; }}
QToolButton.tool:hover {{ background: {ACCENT_PALE}; border-color: #9FD8D4; }}
QToolButton.tool:checked {{ background: {ACCENT}; color: white; border-color: {ACCENT_DARK}; }}

/* tabs */
QTabWidget::pane {{ border: 0; background: white; }}
QTabBar::tab {{ background: transparent; color: {TEXT_MUTED}; padding: 8px 16px; border: 0;
    border-bottom: 3px solid transparent; margin-right: 2px; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 3px solid {ACCENT}; }}
QTabBar::tab:hover {{ color: {ACCENT_DARK}; }}
QTabWidget#diagrams > QTabBar {{ background: white; }}

/* inputs */
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QTableWidget {{ background: white;
    border: 1px solid {GREY_LINE}; border-radius: 6px; padding: 4px 6px; selection-background-color: {ACCENT}; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QTableWidget:focus {{ border: 1px solid {ACCENT}; }}
QComboBox::drop-down {{ border: 0; width: 20px; }}
QTableWidget {{ gridline-color: #EEF0F3; padding: 0; }}
QHeaderView::section {{ background: {GREY_BG}; border: 0; border-bottom: 1px solid {GREY_LINE}; padding: 4px;
    font-size: 8.5pt; color: {TEXT_MUTED}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border: 1px solid {ACCENT_DARK}; border-radius: 3px; }}
QCheckBox::indicator:unchecked {{ background: white; border: 1px solid #B8BDC6; border-radius: 3px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; }}

QPushButton {{ background: white; border: 1px solid {GREY_LINE}; border-radius: 6px; padding: 6px 12px; }}
QPushButton:hover {{ border-color: {ACCENT}; color: {ACCENT_DARK}; }}
QPushButton:pressed {{ background: {ACCENT_PALE}; }}
QPushButton.primary {{ background: {ACCENT}; color: white; border: 1px solid {ACCENT_DARK}; font-weight: bold; }}
QPushButton.primary:hover {{ background: {ACCENT_LIGHT}; color: white; }}
QPushButton.small {{ padding: 2px 8px; min-width: 22px; }}

QScrollArea {{ border: 0; background: transparent; }}
QStatusBar {{ background: white; border-top: 1px solid {GREY_LINE}; color: {TEXT_MUTED}; }}
QStatusBar QLabel {{ color: {TEXT_MUTED}; padding: 0 8px; }}
QLabel#control {{ color: {TEXT}; }}

QGroupBox {{ border: 1px solid {GREY_LINE}; border-radius: 8px; margin-top: 14px; padding-top: 6px; background: white; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {ACCENT}; font-size: 8pt;
    font-weight: bold; letter-spacing: 1px; }}

QListWidget {{ background: white; border: 1px solid {GREY_LINE}; border-radius: 6px; }}
QListWidget::item {{ padding: 6px; }}
QListWidget::item:selected {{ background: {ACCENT_PALE}; color: {ACCENT_DARK}; }}

/* start page */
QWidget#start {{ background: {GREY_BG}; }}
QFrame#card {{ background: white; border: 1px solid {GREY_LINE}; border-radius: 12px; }}
QFrame#card:hover {{ border: 1px solid {ACCENT}; }}
QLabel#cardTitle {{ font-weight: bold; font-size: 11pt; }}
QLabel#cardQuestion {{ color: {ACCENT_DARK}; font-size: 9pt; }}
QLabel#cardDesc {{ color: {TEXT_MUTED}; font-size: 8.5pt; }}
QLabel.h2 {{ color: {ACCENT}; font-size: 8.5pt; font-weight: bold; letter-spacing: 1px; }}
"""
