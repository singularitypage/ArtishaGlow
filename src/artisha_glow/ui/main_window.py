"""Главное окно Artisha Glow: сайдбар, страницы, трей и уведомления."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QColor, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QScrollArea,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .. import icons, protocol
from ..controller import GlowController
from ..theme import ACCENT, MUTED
from .control_page import ControlPage
from .dialogs import ScanDialog
from .effects_page import EffectsPage
from .schedule_page import SchedulePage
from .sensors_page import SensorsPage
from .settings_page import SettingsPage
from .sidebar import Sidebar
from .widgets import AppSurface, Toast

PAGES = ("control", "effects", "schedule", "sensors", "settings")


def _apply_dark_titlebar(widget: QWidget) -> None:
    """Тёмная системная рамка окна в Windows 10/11 (DwmSetWindowAttribute)."""
    if sys.platform != "win32":
        return
    try:
        hwnd = int(widget.winId())
        value = ctypes.c_int(1)
        try:
            dwmapi = ctypes.windll.dwmapi
            dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
        except Exception:
            pass
    except Exception:
        pass


def _wrap_in_scroll(page: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    area.setStyleSheet(
        "QScrollArea { background: transparent; border: none; } "
        "QScrollArea > QWidget { background: transparent; }"
    )
    area.setWidget(page)
    return area


class MainWindow(QMainWindow):
    def __init__(self, controller: GlowController, *, startup_minimized: bool = False):
        super().__init__()
        self.controller = controller
        self._quitting = False
        self._tray_hint_shown = False
        self._tray_ok = QSystemTrayIcon.isSystemTrayAvailable()
        self._current_page = "control"

        self.setWindowTitle("Artisha Glow")
        self.setMinimumSize(1180, 760)
        win = controller.ui.get("window", {})
        self.resize(int(win.get("width", 1360)), int(win.get("height", 860)))
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "app.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        self._center_on_screen()

        self.surface = AppSurface()
        self.setCentralWidget(self.surface)
        root = QHBoxLayout(self.surface)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = Sidebar(controller)
        root.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("QStackedWidget { background: transparent; }")
        root.addWidget(self.stack, 1)

        self.control_page = ControlPage(controller)
        self.effects_page = EffectsPage(controller)
        self.schedule_page = SchedulePage(controller)
        self.sensors_page = SensorsPage(controller)
        self.settings_page = SettingsPage(controller)
        self.pages: dict[str, QWidget] = {
            "control": self.control_page,
            "effects": self.effects_page,
            "schedule": self.schedule_page,
            "sensors": self.sensors_page,
            "settings": self.settings_page,
        }
        self._page_widgets: dict[str, QWidget] = {
            "control": _wrap_in_scroll(self.control_page),
            "effects": self.effects_page,
            "schedule": _wrap_in_scroll(self.schedule_page),
            "sensors": _wrap_in_scroll(self.sensors_page),
            "settings": _wrap_in_scroll(self.settings_page),
        }
        for key in PAGES:
            self.stack.addWidget(self._page_widgets[key])

        self.toast = Toast(self)
        self.control_page.open_effects.connect(lambda: self.show_page("effects"))
        self.sensors_page.open_mic_modes.connect(self._open_mic_modes)
        self.sidebar.nav_requested.connect(self.show_page)
        self.sidebar.scan_requested.connect(self.open_scan_dialog)
        self.controller.state_changed.connect(self._on_state_changed)
        self.controller.toast.connect(self.toast.show_message)
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.sensors_page.shutdown)

        self._build_tray()
        self._build_shortcuts()

        page = controller.ui.get("page", "control")
        if page not in PAGES:
            page = "control"
        self.show_page(page, save=False)
        self._on_state_changed()
        self._startup_minimized = startup_minimized
        self._maybe_start_hidden()

    # ------------------------------------------------------------------ window
    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + max(0, (geo.width() - self.width()) // 2)
        y = geo.y() + max(0, (geo.height() - self.height()) // 2)
        self.move(x, y)

    def _maybe_start_hidden(self) -> None:
        if self._startup_minimized and self._tray_ok:
            self.hide()
            # На всякий случай: hidden-окно всё равно должно существовать для winId.
            self._ensure_hidden_titlebar_hook()
        else:
            self.show()

    def _ensure_hidden_titlebar_hook(self) -> None:
        # DWM применим при первом показе; скрытому окну winId уже доступен.
        _apply_dark_titlebar(self)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        _apply_dark_titlebar(self)

    def show_page(self, page: str, save: bool = True) -> None:
        if page not in PAGES:
            return
        self._current_page = page
        self.stack.setCurrentWidget(self._page_widgets[page])
        self.sidebar.set_active_page(page)
        if save:
            self.controller.set_page(page)
        self.pages[page].refresh()

    def _on_state_changed(self) -> None:
        self.sidebar.refresh()
        for page in self.pages.values():
            page.refresh()
        self._update_ambient()
        if self._tray_ok:
            online = sum(1 for r in protocol.ROLES if self.controller.connected.get(r))
            self.tray.setToolTip(f"Artisha Glow · {online} из 2 в сети")

    def _update_ambient(self) -> None:
        c = self.controller
        selected = c.ui.get("selected", protocol.ROLE_GARLAND)
        if selected == protocol.ROLE_BOTH:
            role = protocol.ROLE_GARLAND if c.connected.get(protocol.ROLE_GARLAND) else protocol.ROLE_STRIP
        else:
            role = selected
        color = c.data["controls"].get(role, {}).get("color", ACCENT)
        self.surface.set_accent(color)

    def _open_mic_modes(self) -> None:
        self.controller.set_effects_target("garland")
        self.effects_page.open_tab("mic")
        self.show_page("effects")

    # ----------------------------------------------------------------- shortcuts
    def _build_shortcuts(self) -> None:
        for index, key in enumerate(PAGES, start=1):
            sc = QShortcut(QKeySequence(f"Ctrl+{index}"), self)
            sc.activated.connect(lambda k=key: self.show_page(k))
        sc = QShortcut(QKeySequence("Ctrl+R"), self)
        sc.activated.connect(self.open_scan_dialog)

    # ---------------------------------------------------------------------- tray
    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip("Artisha Glow · Bluetooth-свет")
        menu = QMenu(self)
        show_act = menu.addAction("Открыть Artisha Glow")
        show_act.triggered.connect(self._show_from_tray)
        menu.addSeparator()
        on_act = menu.addAction("Включить всё")
        on_act.triggered.connect(lambda: self.controller.set_power("both", True))
        off_act = menu.addAction("Выключить всё")
        off_act.triggered.connect(lambda: self.controller.set_power("both", False))
        menu.addSeparator()
        quit_act = menu.addAction("Выход")
        quit_act.triggered.connect(self._quit_app)
        self.tray.setContextMenu(menu)
        self._tray_menu = menu
        self.tray.activated.connect(self._on_tray_activated)
        if self._tray_ok:
            self.tray.show()

    def _on_tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self._show_from_tray()

    def _show_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_app(self) -> None:
        self._quitting = True
        self.sensors_page.shutdown()
        self.controller.shutdown()
        if self._tray_ok:
            self.tray.hide()
        QApplication.instance().quit()

    # --------------------------------------------------------------------- dialog
    def open_scan_dialog(self) -> None:
        dlg = ScanDialog(self.controller, self)
        dlg.exec()
        self._on_state_changed()

    # --------------------------------------------------------------------- events
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self.controller.set_window_size(self.width(), self.height())
        self.controller.flush_save()
        if not self._quitting and self.controller.settings.get("minimize_to_tray", True) and self._tray_ok:
            self.sensors_page.shutdown()
            event.ignore()
            self.hide()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                try:
                    self.tray.showMessage(
                        "Artisha Glow остаётся в трее",
                        "Таймеры и расписание продолжат работать. Нажмите на значок в трее, чтобы открыть окно или выйти.",
                        QSystemTrayIcon.MessageIcon.Information,
                        4000,
                    )
                except Exception:
                    pass
            return
        self._quitting = True
        self.sensors_page.shutdown()
        self.controller.shutdown()
        if self._tray_ok:
            self.tray.hide()
        event.accept()
