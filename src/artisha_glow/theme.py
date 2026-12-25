"""Тёмная тема Artisha Glow: палитра, шрифты и глобальная таблица стилей."""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

# Палитра
BG = "#0B1D2F"
SIDEBAR = "#071A2C"
SURFACE = "#10283E"
SURFACE_2 = "#15334D"
SURFACE_3 = "#1B3F5C"
HOVER = "#1F4765"
BORDER = "#21445E"
BORDER_STRONG = "#2C5B7A"
TEXT = "#F2F8FC"
TEXT_SOFT = "#C2D7E8"
MUTED = "#84A4C0"
MUTED_2 = "#5E819D"
ACCENT = "#63D7FF"
ACCENT_HI = "#A8ECFF"
ACCENT_LO = "#2CB6EF"
ACCENT_DARK = "#05253A"
SUCCESS = "#55E0B3"
WARNING = "#FFD27D"
DANGER = "#FF8392"
BLUE = "#8BD3FF"
VIOLET = "#97B0FF"
PINK = "#FF8DC5"
ON_ACCENT_TEXT = "#042338"

FONT_UI = "Segoe UI Variable Text"
FONT_DISPLAY = "Segoe UI Variable Display"
FONT_NUM = "Bahnschrift"
FONT_MONO = "Cascadia Mono"


def rgba(hex_color: str, alpha: int) -> str:
    c = QColor(hex_color)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


def _qss() -> str:
    return """
* { outline: 0; }
QWidget {
    color: @TEXT@;
    font-family: "@FONT_UI@";
    font-size: 13px;
    background-color: transparent;
}
QMainWindow, QDialog { background-color: @BG@; }
QWidget#appSurface { background-color: @BG@; }
QFrame#sidebar { background-color: @SIDEBAR@; border-right: 1px solid @BORDER@; }
QToolTip {
    background-color: #0E2B43;
    color: @TEXT@;
    border: 1px solid @BORDER_STRONG@;
    padding: 6px 8px 6px 8px;
    border-radius: 8px;
    font-size: 12px;
}
QFrame[card="true"] {
    background-color: @SURFACE@;
    border: 1px solid @BORDER@;
    border-radius: 20px;
}
QFrame[subcard="true"] {
    background-color: @SURFACE_2@;
    border: 1px solid @BORDER@;
    border-radius: 14px;
}
QFrame#divider { background-color: @BORDER@; border: none; max-height: 1px; min-height: 1px; }
QLabel[role="pageTitle"] {
    font-family: "@FONT_DISPLAY@";
    font-size: 31px;
    font-weight: 600;
    color: @TEXT@;
}
QLabel[role="pageSub"] { color: @MUTED@; font-size: 13px; }
QLabel[role="cardTitle"] { font-size: 15px; font-weight: 600; color: @TEXT@; }
QLabel[role="section"] {
    font-family: "@FONT_UI@";
    color: @MUTED_2@;
    font-size: 11px;
    font-weight: 600;
}
QLabel[role="caption"] { color: @MUTED@; font-size: 12px; }
QLabel[role="micro"] { color: @MUTED_2@; font-size: 11px; }
QLabel[role="body"] { color: @TEXT_SOFT@; font-size: 13px; }
QLabel[role="num"] { font-family: "@FONT_NUM@"; font-size: 36px; color: @TEXT@; }
QLabel[role="numSmall"] { font-family: "@FONT_NUM@"; font-size: 22px; color: @TEXT@; }
QLabel[role="time"] { font-family: "@FONT_NUM@"; font-size: 30px; color: @TEXT@; }
QLabel[role="badge"] {
    background-color: @SURFACE_3@;
    color: @TEXT_SOFT@;
    border: 1px solid @BORDER@;
    border-radius: 9px;
    padding: 3px 8px 3px 8px;
    font-size: 11px;
}
QLabel[role="badge"][tone="accent"] { background-color: rgba(99,215,255,0.12); color: @ACCENT_HI@; border-color: rgba(99,215,255,0.28); }
QLabel[role="badge"][tone="good"] { background-color: rgba(85,224,179,0.11); color: @SUCCESS@; border-color: rgba(85,224,179,0.25); }
QLabel[role="badge"][tone="warn"] { background-color: rgba(255,210,125,0.11); color: @WARNING@; border-color: rgba(255,210,125,0.26); }
QLabel[role="badge"][tone="danger"] { background-color: rgba(255,131,146,0.11); color: @DANGER@; border-color: rgba(255,131,146,0.26); }
QLabel[role="badge"][tone="violet"] { background-color: rgba(151,176,255,0.12); color: #BECDFF; border-color: rgba(151,176,255,0.26); }
QLabel[role="dot"] { background-color: @MUTED_2@; border-radius: 4px; }
QLabel[role="dot"][tone="good"] { background-color: @SUCCESS@; }
QLabel[role="dot"][tone="warn"] { background-color: @WARNING@; }
QLabel[role="dot"][tone="danger"] { background-color: @DANGER@; }
QLabel#hexLabel { color: @MUTED@; font-family: "@FONT_MONO@"; font-size: 12px; }
QLabel#valueLabel { font-family: "@FONT_NUM@"; font-size: 38px; color: @TEXT@; }
QLabel#unitLabel { color: @MUTED@; font-size: 13px; }
QLabel#toast {
    background-color: #12344D;
    border: 1px solid @BORDER_STRONG@;
    border-radius: 14px;
    padding: 11px 18px 11px 18px;
    color: @TEXT@;
    font-size: 13px;
}
QLabel#toast[tone="success"] { border-color: rgba(85,224,179,0.45); }
QLabel#toast[tone="warning"] { border-color: rgba(255,210,125,0.50); }
QLabel#toast[tone="error"] { border-color: rgba(255,131,146,0.55); }

/* ---- buttons ---- */
QPushButton {
    color: @TEXT@;
    background-color: @SURFACE_2@;
    border: 1px solid @BORDER_STRONG@;
    border-radius: 11px;
    padding: 8px 14px 8px 14px;
    font-weight: 600;
    text-align: center;
}
QPushButton:hover { background-color: @HOVER@; border-color: #3A6C8C; }
QPushButton:pressed { background-color: #0D2C43; }
QPushButton:disabled { color: @MUTED_2@; background-color: #0A2135; border-color: #19374E; }
QPushButton[kind="primary"] {
    background-color: @ACCENT@;
    color: @ON_ACCENT_TEXT@;
    border: 1px solid #84E5FF;
    padding: 10px 18px 10px 18px;
    border-radius: 12px;
}
QPushButton[kind="primary"]:hover { background-color: @ACCENT_HI@; border-color: #C4F2FF; }
QPushButton[kind="primary"]:pressed { background-color: @ACCENT_LO@; }
QPushButton[kind="primary"]:disabled { background-color: #163750; border-color: #214C68; color: #62869F; }
QPushButton[kind="secondary"] { background-color: @SURFACE_2@; border: 1px solid @BORDER_STRONG@; }
QPushButton[kind="ghost"] { background-color: transparent; border: 1px solid transparent; color: @TEXT_SOFT@; font-weight: 500; }
QPushButton[kind="ghost"]:hover { background-color: @SURFACE_2@; border-color: @BORDER@; color: @TEXT@; }
QPushButton[kind="danger"] { background-color: #2D2638; border-color: #5D3A4F; color: #FFACB8; }
QPushButton[kind="danger"]:hover { background-color: #3B2B42; border-color: #7E4966; }
QPushButton[kind="icon"] { background-color: transparent; border: 1px solid transparent; border-radius: 10px; padding: 6px; }
QPushButton[kind="icon"]:hover { background-color: @SURFACE_3@; border-color: @BORDER@; }
QPushButton[kind="icon"][checked="true"] { background-color: rgba(99,215,255,0.12); border-color: rgba(99,215,255,0.32); }
QPushButton[kind="chip"] {
    background-color: @SURFACE_2@;
    border: 1px solid @BORDER@;
    border-radius: 10px;
    padding: 6px 10px 6px 10px;
    color: @TEXT_SOFT@;
    font-weight: 500;
    font-size: 12px;
}
QPushButton[kind="chip"]:hover { background-color: @HOVER@; border-color: @BORDER_STRONG@; color: @TEXT@; }
QPushButton[kind="chip"][active="true"] { background-color: rgba(99,215,255,0.14); border-color: rgba(99,215,255,0.42); color: @ACCENT_HI@; }
QPushButton[kind="chip"]:checked { background-color: rgba(99,215,255,0.14); border-color: rgba(99,215,255,0.42); color: @ACCENT_HI@; }
QPushButton[kind="seg"] {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 7px 12px 7px 12px;
    color: #B6D1E4;
    font-weight: 500;
}
QPushButton[kind="seg"]:hover { color: @TEXT@; background-color: @SURFACE_2@; }
QPushButton[kind="seg"]:checked { background-color: @SURFACE_3@; border-color: @BORDER_STRONG@; color: @TEXT@; font-weight: 600; }
QPushButton[kind="nav"] {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 10px 12px 10px 12px;
    text-align: left;
    color: @MUTED@;
    font-weight: 500;
}
QPushButton[kind="nav"]:hover { background-color: rgba(255,255,255,0.035); color: @TEXT_SOFT@; }
QPushButton[kind="nav"]:checked { background-color: @SURFACE_2@; border-color: @BORDER@; color: @TEXT@; font-weight: 600; }
QPushButton[kind="select"] {
    background-color: @SURFACE_2@;
    border: 1px solid @BORDER@;
    border-radius: 10px;
    padding: 7px 10px 7px 10px;
    color: @TEXT_SOFT@;
    font-weight: 500;
    font-size: 12px;
    text-align: left;
}
QPushButton[kind="select"]:hover { background-color: @HOVER@; border-color: @BORDER_STRONG@; color: @TEXT@; }
QPushButton[kind="select"]::menu-indicator { image: none; width: 0px; }
QPushButton#powerButton {
    border-radius: 16px;
    padding: 11px 20px 11px 16px;
    font-weight: 600;
    font-size: 13px;
    border: 1px solid rgba(99,215,255,0.40);
    background-color: rgba(99,215,255,0.12);
    color: @ACCENT_HI@;
}
QPushButton#powerButton:hover { background-color: rgba(99,215,255,0.20); border-color: rgba(99,215,255,0.62); }
QPushButton#powerButton[on="true"] {
    background-color: @ACCENT@;
    border-color: #A7ECFF;
    color: @ON_ACCENT_TEXT@;
}
QPushButton#powerButton[on="true"]:hover { background-color: @ACCENT_HI@; }
QPushButton#powerButton:disabled { color: @MUTED_2@; background-color: @SURFACE_2@; border-color: @BORDER@; }
QPushButton#sidebarConnect {
    background-color: transparent;
    border: 1px solid @BORDER@;
    border-radius: 12px;
    padding: 10px 12px 10px 12px;
    text-align: left;
    color: @TEXT_SOFT@;
    font-weight: 500;
    font-size: 12px;
}
QPushButton#sidebarConnect:hover { background-color: @SURFACE_2@; border-color: @BORDER_STRONG@; }
QPushButton#sidebarConnect:disabled { color: #97AAC0; background-color: #0A2237; border-color: @BORDER@; }
QPushButton#tinyChip {
    background-color: @SURFACE_2@;
    border: 1px solid @BORDER@;
    border-radius: 9px;
    padding: 7px 4px 7px 4px;
    color: @MUTED@;
    font-weight: 500;
    font-size: 11px;
}
QPushButton#tinyChip:hover { color: @TEXT@; border-color: @BORDER_STRONG@; }
QPushButton#tinyChip:checked { color: @ACCENT_HI@; border-color: rgba(99,215,255,0.45); background-color: rgba(99,215,255,0.12); }
QPushButton#tinyChip:disabled { color: @MUTED_2@; }

/* ---- device cards ---- */
QFrame#deviceCard {
    background-color: #0D2438;
    border: 1px solid @BORDER@;
    border-radius: 16px;
}
QFrame#deviceCard:hover { background-color: #123049; border-color: @BORDER_STRONG@; }
QFrame#deviceCard[selected="true"] { background-color: #173B57; border: 1px solid rgba(99,215,255,0.56); }
QFrame#deviceCard[connected="true"] QLabel#deviceState { color: @SUCCESS@; }
QFrame#deviceCard[connected="false"] QLabel#deviceState { color: @MUTED_2@; }
QFrame#deviceCard QLabel#deviceAlias { font-size: 14px; font-weight: 600; color: @TEXT@; }
QFrame#deviceCard QLabel#deviceBleName { font-size: 11px; color: @MUTED@; }
QFrame#deviceCard QLabel#deviceState { font-size: 11px; color: @MUTED@; }
QFrame#combinedCard {
    background-color: transparent;
    border: 1px dashed @BORDER_STRONG@;
    border-radius: 13px;
}
QFrame#combinedCard:hover { background-color: @SURFACE_2@; border-color: @BORDER_STRONG@; }
QFrame#combinedCard[selected="true"] { background-color: rgba(99,215,255,0.09); border: 1px solid rgba(99,215,255,0.46); }
QLabel#combinedTitle { font-size: 12px; font-weight: 600; color: @TEXT_SOFT@; }
QLabel#combinedHint { font-size: 11px; color: @MUTED@; }
QFrame#combinedCard[selected="true"] QLabel#combinedTitle { color: @ACCENT_HI@; }

/* ---- inputs ---- */
QLineEdit, QSpinBox, QPlainTextEdit {
    background-color: #071B2D;
    border: 1px solid @BORDER_STRONG@;
    border-radius: 11px;
    padding: 8px 11px 8px 11px;
    selection-background-color: @ACCENT@;
    selection-color: @ON_ACCENT_TEXT@;
    color: @TEXT@;
}
QLineEdit:focus, QSpinBox:focus, QPlainTextEdit:focus { border-color: rgba(99,215,255,0.70); }
QLineEdit:disabled, QSpinBox:disabled { color: @MUTED_2@; background-color: #061A2A; border-color: #15324B; }
QLineEdit#searchField { padding: 8px 12px 8px 32px; }
QSpinBox::up-button, QSpinBox::down-button { width: 0px; height: 0px; border: none; }
QPlainTextEdit#logView {
    font-family: "@FONT_MONO@";
    font-size: 11px;
    background-color: #051726;
    border: 1px solid @BORDER@;
    border-radius: 13px;
    padding: 10px;
    color: #B3CEE3;
}
QMenu {
    background-color: #0F293F;
    border: 1px solid @BORDER_STRONG@;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item {
    padding: 8px 26px 8px 12px;
    border-radius: 7px;
    color: @TEXT_SOFT@;
}
QMenu::item:selected { background-color: @SURFACE_3@; color: @TEXT@; }
QMenu::item:disabled { color: @MUTED_2@; }
QMenu::indicator { width: 14px; height: 14px; }
QMenu::separator { height: 1px; background: @BORDER@; margin: 5px 6px 5px 6px; }

/* ---- scrollbars ---- */
QScrollArea { border: none; background-color: transparent; }
QScrollArea > QWidget > QWidget { background-color: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px 0 2px 0; }
QScrollBar::handle:vertical { background-color: #1D425D; border-radius: 4px; min-height: 36px; }
QScrollBar::handle:vertical:hover { background-color: #2D5A7A; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { height: 0px; background: transparent; }

/* ---- page-specific widgets ---- */
QFrame#banner {
    background-color: #152C3E;
    border: 1px solid rgba(255,210,125,0.32);
    border-radius: 13px;
}
QFrame#banner[level="info"] { background-color: #0C2942; border: 1px solid rgba(139,211,255,0.28); }
QLabel#bannerText { color: #EAD6A8; font-size: 12px; }
QFrame#banner[level="info"] QLabel#bannerText { color: #B4DDF5; }
QFrame#boostCard {
    background-color: #0B2237;
    border: 1px solid #25465F;
    border-radius: 12px;
}
QFrame#boostCard[on="true"] { background-color: #183044; border-color: rgba(255,210,125,0.42); }
QFrame#sceneCard {
    background-color: @SURFACE_2@;
    border: 1px solid @BORDER@;
    border-radius: 13px;
}
QFrame#sceneCard:hover { background-color: @SURFACE_3@; border-color: @BORDER_STRONG@; }
QPushButton#sceneButton { background-color: transparent; border: none; padding: 0; }
QPushButton#sceneButton:hover { background-color: transparent; }
QFrame#effectCard {
    background-color: @SURFACE@;
    border: 1px solid @BORDER@;
    border-radius: 14px;
}
QFrame#effectCard:hover { background-color: @SURFACE_2@; border-color: @BORDER_STRONG@; }
QFrame#effectCard[active="true"] { background-color: #143B58; border: 1px solid rgba(99,215,255,0.60); }
QLabel#effectName { font-size: 13px; font-weight: 600; color: @TEXT_SOFT@; }
QFrame#effectCard[active="true"] QLabel#effectName { color: @TEXT@; }
QLabel#effectSub { font-size: 11px; color: @MUTED@; }
QLabel#effectActive { color: @ACCENT_HI@; font-size: 10px; font-weight: 600; }
QFrame#tabBar { background-color: #071B2D; border: 1px solid @BORDER@; border-radius: 13px; }
QFrame#scheduleRow {
    background-color: @SURFACE@;
    border: 1px solid @BORDER@;
    border-radius: 16px;
}
QFrame#scheduleRow:hover { background-color: #123049; border-color: @BORDER_STRONG@; }
QFrame#scheduleRow[enabled="false"] QLabel#scheduleTime { color: @MUTED_2@; }
QLabel#scheduleTime { font-family: "@FONT_NUM@"; font-size: 30px; color: @TEXT@; }
QLabel#scheduleDays { color: @MUTED@; font-size: 12px; }
QLabel#quickTimerRow { color: @TEXT_SOFT@; font-size: 13px; }
QFrame#settingRow { background-color: transparent; border: none; border-bottom: 1px solid @BORDER@; }
QFrame#settingRow[last="true"] { border-bottom: none; }
QLabel#settingTitle { font-size: 13px; font-weight: 600; color: @TEXT@; }
QLabel#settingSub { font-size: 12px; color: @MUTED@; }
QFrame#emptyState { background-color: @SURFACE@; border: 1px dashed @BORDER_STRONG@; border-radius: 18px; }
QLabel#emptyTitle { font-size: 15px; font-weight: 600; color: @TEXT_SOFT@; }
QLabel#emptyText { font-size: 12px; color: @MUTED@; }
QFrame#scanRow { background-color: @SURFACE@; border: 1px solid @BORDER@; border-radius: 14px; }
QFrame#scanRow:hover { border-color: @BORDER_STRONG@; background-color: @SURFACE_2@; }
QLabel#dialogTitle { font-family: "@FONT_DISPLAY@"; font-size: 24px; font-weight: 600; }
QLabel#dialogSub { color: @MUTED@; font-size: 12px; }
QLabel#errorLabel { color: @DANGER@; font-size: 12px; }
QFrame#dayChip { border-radius: 10px; background-color: @SURFACE_2@; border: 1px solid @BORDER@; }
QFrame#dayChip[checked="true"] { background-color: rgba(99,215,255,0.14); border-color: rgba(99,215,255,0.45); }
""".replace("@FONT_UI@", FONT_UI).replace("@FONT_DISPLAY@", FONT_DISPLAY).replace("@FONT_NUM@", FONT_NUM).replace("@FONT_MONO@", FONT_MONO).replace("@BG@", BG).replace("@SIDEBAR@", SIDEBAR).replace("@SURFACE_3@", SURFACE_3).replace("@SURFACE_2@", SURFACE_2).replace("@SURFACE@", SURFACE).replace("@HOVER@", HOVER).replace("@BORDER_STRONG@", BORDER_STRONG).replace("@BORDER@", BORDER).replace("@TEXT_SOFT@", TEXT_SOFT).replace("@TEXT@", TEXT).replace("@MUTED_2@", MUTED_2).replace("@MUTED@", MUTED).replace("@ACCENT_HI@", ACCENT_HI).replace("@ACCENT_LO@", ACCENT_LO).replace("@ACCENT@", ACCENT).replace("@SUCCESS@", SUCCESS).replace("@WARNING@", WARNING).replace("@DANGER@", DANGER).replace("@ON_ACCENT_TEXT@", ON_ACCENT_TEXT)


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(BG))
    palette.setColor(QPalette.WindowText, QColor(TEXT))
    palette.setColor(QPalette.Base, QColor("#071B2D"))
    palette.setColor(QPalette.AlternateBase, QColor(SURFACE))
    palette.setColor(QPalette.Text, QColor(TEXT))
    palette.setColor(QPalette.Button, QColor(SURFACE_2))
    palette.setColor(QPalette.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.Highlight, QColor(ACCENT))
    palette.setColor(QPalette.HighlightedText, QColor(ON_ACCENT_TEXT))
    palette.setColor(QPalette.ToolTipBase, QColor("#0E2B43"))
    palette.setColor(QPalette.ToolTipText, QColor(TEXT))
    palette.setColor(QPalette.PlaceholderText, QColor(MUTED_2))
    app.setPalette(palette)
    font = QFont(FONT_UI)
    font.setPointSize(10)
    app.setFont(font)
    app.setStyleSheet(_qss())
