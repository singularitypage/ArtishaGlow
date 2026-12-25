"""Страница «Настройки»: автозапуск, диалект яркости, журнал и hex-консоль."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, icons, protocol
from ..controller import GlowController
from ..theme import ACCENT, MUTED, MUTED_2, SUCCESS, TEXT, WARNING
from .widgets import (
    BrandMark,
    MenuSelect,
    SettingRow,
    ToggleSwitch,
    make_label,
    signals_blocked,
)


class SettingsPage(QWidget):
    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self._build_ui()
        self.controller.log_added.connect(self._on_log_added)
        self.controller.log_cleared.connect(self._on_logs_cleared)
        self.log_view.setPlainText(self.controller.logs_text())
        self._scroll_log_to_end()
        self.refresh()

    # ----------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 28)
        root.setSpacing(16)

        titles = QVBoxLayout()
        titles.setSpacing(3)
        title = QLabel("Настройки")
        title.setProperty("role", "pageTitle")
        sub = QLabel("Поведение приложения, совместимость с прошивками и диагностика.")
        sub.setProperty("role", "pageSub")
        sub.setWordWrap(True)
        titles.addWidget(title)
        titles.addWidget(sub)
        root.addLayout(titles)

        # --- Поведение ---
        behavior = self._card("Поведение приложения")
        self.auto_connect_sw = ToggleSwitch(True)
        self.auto_connect_sw.setAccessibleName("Автоподключение при запуске")
        self.auto_connect_sw.toggled.connect(lambda v: self.controller.set_setting("auto_connect", bool(v)))
        behavior.layout().addWidget(
            SettingRow(
                "Автоподключение при запуске",
                "Искать ленту и гирлянду и подключаться к ним сразу после открытия приложения.",
                self.auto_connect_sw,
            )
        )
        self.tray_sw = ToggleSwitch(True)
        self.tray_sw.setAccessibleName("Сворачивать в трей при закрытии")
        self.tray_sw.toggled.connect(lambda v: self.controller.set_setting("minimize_to_tray", bool(v)))
        behavior.layout().addWidget(
            SettingRow(
                "Сворачивать в трей при закрытии",
                "Окно прячется, а приложение и расписание продолжают работать. Выход — через меню значка в трее.",
                self.tray_sw,
            )
        )
        self.autostart_sw = ToggleSwitch(False)
        self.autostart_sw.setAccessibleName("Запускать при входе в Windows")
        self.autostart_sw.toggled.connect(self._on_autostart_toggled)
        behavior.layout().addWidget(
            SettingRow(
                "Запускать при входе в Windows",
                "Добавляет приложение в автозагрузку текущего пользователя и запускает его свёрнутым в трей. Без прав администратора.",
                self.autostart_sw,
                last=True,
            )
        )
        root.addWidget(behavior)

        # --- Совместимость яркости ---
        compat = QFrame()
        compat.setProperty("card", True)
        cl = QVBoxLayout(compat)
        cl.setContentsMargins(20, 16, 20, 17)
        cl.setSpacing(9)
        ch = QHBoxLayout()
        ccol = QVBoxLayout()
        ccol.setSpacing(3)
        c_title = QLabel("Команда яркости гирлянды")
        c_title.setProperty("role", "cardTitle")
        c_text = QLabel(
            "У разных прошивок MELK — разные кадры яркости. «Авто» отправляет все известные варианты: "
            "лишние устройство молча игнорирует. Для более отзывчивого слайдера можно выбрать конкретный диалект, если он работает на вашей гирлянде."
        )
        c_text.setProperty("role", "caption")
        c_text.setWordWrap(True)
        ccol.addWidget(c_title)
        ccol.addWidget(c_text)
        ch.addLayout(ccol, 1)
        self.dialect_select = MenuSelect(list(protocol.BRIGHTNESS_DIALECTS.items()), "auto")
        self.dialect_select.setFixedWidth(355)
        self.dialect_select.setMinimumHeight(36)
        self.dialect_select.valueChanged.connect(lambda v: self.controller.set_setting("brightness_dialect", v))
        ch.addWidget(self.dialect_select, 0, Qt.AlignmentFlag.AlignVCenter)
        cl.addLayout(ch)
        warn = QLabel(
            "Boost — эксперимент: приложение отправляет значения яркости до 255, но часть прошивок ограничивает их сотней. "
            "Если яркость не выросла, это ограничение контроллера, а не приложения."
        )
        warn.setProperty("role", "caption")
        warn.setWordWrap(True)
        cl.addWidget(warn)
        root.addWidget(compat)

        # --- Журнал ---
        log_card = QFrame()
        log_card.setProperty("card", True)
        ll = QVBoxLayout(log_card)
        ll.setContentsMargins(20, 16, 20, 17)
        ll.setSpacing(10)
        lh = QHBoxLayout()
        lttl = QLabel("Журнал и диагностика")
        lttl.setProperty("role", "cardTitle")
        lh.addWidget(lttl)
        lh.addStretch(1)
        lh.addWidget(make_label("последние 800 строк этой сессии", "caption"))
        ll.addLayout(lh)
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("logView")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(800)
        self.log_view.setMinimumHeight(190)
        self.log_view.setMaximumHeight(250)
        self.log_view.setPlaceholderText("Здесь появятся подключения, отправленные команды и ошибки.")
        ll.addWidget(self.log_view)

        lrow = QHBoxLayout()
        lrow.setSpacing(8)
        copy_btn = QPushButton("Копировать журнал")
        copy_btn.setIcon(QIcon(icons.pixmap("copy", "#C2D7E8", 15)))
        copy_btn.setProperty("kind", "secondary")
        copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_btn.clicked.connect(self._copy_log)
        lrow.addWidget(copy_btn)
        clear_btn = QPushButton("Очистить")
        clear_btn.setProperty("kind", "ghost")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self.controller.clear_logs)
        lrow.addWidget(clear_btn)
        folder_btn = QPushButton("Открыть папку данных")
        folder_btn.setIcon(QIcon(icons.pixmap("folder-open", "#C2D7E8", 15)))
        folder_btn.setProperty("kind", "secondary")
        folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        folder_btn.clicked.connect(self._open_data_dir)
        lrow.addWidget(folder_btn)
        lrow.addStretch(1)
        ll.addLayout(lrow)
        root.addWidget(log_card)

        # --- Инженерная консоль ---
        raw_card = QFrame()
        raw_card.setProperty("card", True)
        rl = QVBoxLayout(raw_card)
        rl.setContentsMargins(20, 16, 20, 17)
        rl.setSpacing(8)
        rh = QHBoxLayout()
        rttl = QLabel("Инженерная консоль")
        rttl.setProperty("role", "cardTitle")
        rh.addWidget(rttl)
        rb = QLabel("ДЛЯ ЭНТУЗИАСТОВ")
        rb.setProperty("role", "badge")
        rb.setProperty("tone", "warn")
        rh.addWidget(rb)
        rh.addStretch(1)
        rl.addLayout(rh)
        rtext = QLabel(
            "Отправляет сырые hex-байты в характеристику FFF3 без изменений. Полезно для экспериментов; "
            "не отправляйте незнакомые команды и особенно сброс настройки."
        )
        rtext.setProperty("role", "caption")
        rtext.setWordWrap(True)
        rl.addWidget(rtext)
        rrow = QHBoxLayout()
        rrow.setSpacing(8)
        self.raw_target = MenuSelect([("garland", "Гирлянда"), ("strip", "Лента")], "garland")
        self.raw_target.setFixedWidth(145)
        self.raw_target.setFixedHeight(36)
        rrow.addWidget(self.raw_target)
        self.raw_input = QLineEdit()
        self.raw_input.setPlaceholderText("7e 00 05 03 ff 8c 1a 00 ef")
        self.raw_input.setAccessibleName("Hex-команда")
        self.raw_input.returnPressed.connect(self._send_raw)
        rrow.addWidget(self.raw_input, 1)
        send_btn = QPushButton("Отправить")
        send_btn.setProperty("kind", "secondary")
        send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        send_btn.clicked.connect(self._send_raw)
        rrow.addWidget(send_btn)
        rl.addLayout(rrow)
        self.raw_status = QLabel("")
        self.raw_status.setProperty("role", "caption")
        self.raw_status.setWordWrap(True)
        self.raw_status.hide()
        rl.addWidget(self.raw_status)
        root.addWidget(raw_card)

        # --- О программе ---
        about = QFrame()
        about.setProperty("card", True)
        al = QHBoxLayout(about)
        al.setContentsMargins(20, 15, 20, 15)
        al.setSpacing(12)
        al.addWidget(BrandMark(42))
        acol = QVBoxLayout()
        acol.setSpacing(2)
        at = QLabel(f"Artisha Glow {__version__}")
        at.setProperty("role", "cardTitle")
        ad = QLabel(
            "Локальный Windows-пульт для ELK-BLEDOM и MELK-OA10. Работает напрямую через Bluetooth LE — без аккаунта, облака и рекламы. "
            "Протоколы собраны из открытых исследований; иконки — Lucide (ISC)."
        )
        ad.setProperty("role", "caption")
        ad.setWordWrap(True)
        acol.addWidget(at)
        acol.addWidget(ad)
        al.addLayout(acol, 1)
        readme_btn = QPushButton("Открыть README")
        readme_btn.setProperty("kind", "secondary")
        readme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        readme_btn.clicked.connect(self._open_readme)
        al.addWidget(readme_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(about)

        root.addStretch(1)

    def _card(self, _title: str = "") -> QFrame:
        card = QFrame()
        card.setProperty("card", True)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 7, 20, 7)
        lay.setSpacing(0)
        return card

    # ----------------------------------------------------------------- handlers
    def _on_autostart_toggled(self, checked: bool) -> None:
        self.controller.set_autostart(bool(checked))

    def _copy_log(self) -> None:
        QApplication.clipboard().setText(self.controller.logs_text())
        self.controller.toast.emit("Журнал скопирован в буфер обмена.", "success")

    def _open_data_dir(self) -> None:
        d = self.controller.store.path.parent
        try:
            d.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(d.resolve())))
        except Exception as exc:
            self.controller.toast.emit(f"Не удалось открыть папку: {exc}", "error")

    def _readme_path(self) -> Path | None:
        candidates: list[Path] = []
        if getattr(sys, "frozen", False):
            candidates.append(Path(sys.executable).resolve().parent / "README.md")
        else:
            candidates.append(Path(__file__).resolve().parents[2] / "README.md")
        for p in candidates:
            if p.exists():
                return p
        return None

    def _open_readme(self) -> None:
        p = self._readme_path()
        if p is None:
            self.controller.toast.emit("README не найден рядом с приложением.", "warning")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _send_raw(self) -> None:
        try:
            data = protocol.parse_hex(self.raw_input.text())
        except ValueError as exc:
            self.raw_status.setText(str(exc))
            self.raw_status.setStyleSheet("color: #FF8392; font-size: 12px;")
            self.raw_status.show()
            return
        role = self.raw_target.value()
        ok = self.controller.send_raw(role, data)
        if ok:
            self.raw_status.setText(f"Отправлено: {len(data)} байт → {protocol.ROLE_NAMES[role]} (TX в журнале).")
            self.raw_status.setStyleSheet("color: #55E0B3; font-size: 12px;")
            self.raw_status.show()
        else:
            self.raw_status.setText("Нет соединения с выбранным устройством.")
            self.raw_status.setStyleSheet("color: #FF8392; font-size: 12px;")
            self.raw_status.show()

    # ------------------------------------------------------------------ logging
    def _on_log_added(self, _level: str, line: str) -> None:
        self.log_view.appendPlainText(line)
        self._scroll_log_to_end()

    def _on_logs_cleared(self) -> None:
        self.log_view.clear()

    def _scroll_log_to_end(self) -> None:
        bar = self.log_view.verticalScrollBar()
        bar.setValue(bar.maximum())

    # ------------------------------------------------------------------ refresh
    def refresh(self) -> None:
        c = self.controller
        s = c.settings
        self.auto_connect_sw.set_checked_silent(bool(s.get("auto_connect", True)))
        self.tray_sw.set_checked_silent(bool(s.get("minimize_to_tray", True)))
        self.autostart_sw.set_checked_silent(bool(s.get("autostart", False)))
        self.dialect_select.set_value(s.get("brightness_dialect", "auto"), emit=False)
