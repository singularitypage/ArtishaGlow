"""Левая панель: выбор устройства, навигация и общий статус связи."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import icons, protocol
from ..controller import GlowController
from ..theme import ACCENT, ACCENT_HI, MUTED, MUTED_2, SUCCESS, TEXT, WARNING
from .widgets import BrandMark, CombinedCard, DeviceCard, make_icon_button, signals_blocked

NAV_ITEMS: list[tuple[str, str, str]] = [
    ("control", "Пульт", "sliders-horizontal"),
    ("effects", "Эффекты", "sparkles"),
    ("schedule", "Расписание", "clock-3"),
    ("sensors", "Датчики", "activity"),
    ("settings", "Настройки", "settings"),
]


class Sidebar(QFrame):
    nav_requested = Signal(str)
    scan_requested = Signal()

    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self.setObjectName("sidebar")
        self.setFixedWidth(296)
        self._nav_buttons: dict[str, QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 22, 18, 16)
        lay.setSpacing(0)

        # Логотип
        brand = QHBoxLayout()
        brand.setContentsMargins(4, 0, 4, 0)
        brand.setSpacing(11)
        brand.addWidget(BrandMark(40))
        bcol = QVBoxLayout()
        bcol.setSpacing(0)
        btitle = QLabel("Artisha Glow")
        btitle.setStyleSheet(
            'font-family: "Segoe UI Variable Display"; font-size: 19px; font-weight: 600; color: #F2F8FC;'
        )
        bsub = QLabel("Bluetooth-свет")
        bsub.setProperty("role", "caption")
        bcol.addWidget(btitle)
        bcol.addWidget(bsub)
        brand.addLayout(bcol, 1)
        lay.addLayout(brand)
        lay.addSpacing(24)

        # Устройства
        dev_head = QHBoxLayout()
        dev_head.setContentsMargins(4, 0, 0, 0)
        dev_lbl = QLabel("УСТРОЙСТВА")
        dev_lbl.setProperty("role", "section")
        dev_head.addWidget(dev_lbl)
        dev_head.addStretch(1)
        scan_btn = make_icon_button("radar", "Найти устройства", 16, MUTED)
        scan_btn.setFixedSize(30, 30)
        scan_btn.clicked.connect(self.scan_requested.emit)
        dev_head.addWidget(scan_btn)
        lay.addLayout(dev_head)
        lay.addSpacing(7)

        self.strip_card = DeviceCard(protocol.ROLE_STRIP, "Лента")
        self.strip_card.clicked.connect(lambda: self.controller.set_selected(protocol.ROLE_STRIP))
        lay.addWidget(self.strip_card)
        lay.addSpacing(8)
        self.garland_card = DeviceCard(protocol.ROLE_GARLAND, "Гирлянда")
        self.garland_card.clicked.connect(lambda: self.controller.set_selected(protocol.ROLE_GARLAND))
        lay.addWidget(self.garland_card)
        lay.addSpacing(8)
        self.combined_card = CombinedCard()
        self.combined_card.clicked.connect(lambda: self.controller.set_selected(protocol.ROLE_BOTH))
        lay.addWidget(self.combined_card)
        lay.addSpacing(20)

        sep = QFrame()
        sep.setObjectName("divider")
        sep.setFixedHeight(1)
        lay.addWidget(sep)
        lay.addSpacing(15)

        # Навигация
        nav_lbl = QLabel("РАЗДЕЛЫ")
        nav_lbl.setProperty("role", "section")
        nav_lbl.setContentsMargins(4, 0, 0, 0)
        lay.addWidget(nav_lbl)
        lay.addSpacing(7)
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        for key, label, icon_name in NAV_ITEMS:
            btn = QPushButton("   " + label)
            btn.setProperty("kind", "nav")
            btn.setCheckable(True)
            btn.setFixedHeight(44)
            btn.setIconSize(QSize(19, 19))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            btn.clicked.connect(lambda checked=False, k=key: self.nav_requested.emit(k))
            self._nav_group.addButton(btn)
            self._nav_buttons[key] = btn
            lay.addWidget(btn)
            lay.addSpacing(3)

        lay.addStretch(1)

        self.connect_btn = QPushButton("Найти и подключить")
        self.connect_btn.setObjectName("sidebarConnect")
        self.connect_btn.setIconSize(QSize(17, 17))
        self.connect_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.connect_btn.clicked.connect(lambda: self.controller.connect_target(protocol.ROLE_BOTH))
        lay.addWidget(self.connect_btn)
        lay.addSpacing(9)
        self.timers_hint = QLabel("")
        self.timers_hint.setProperty("role", "micro")
        self.timers_hint.setContentsMargins(4, 0, 0, 0)
        lay.addWidget(self.timers_hint)

    def set_active_page(self, page: str) -> None:
        for key, btn in self._nav_buttons.items():
            active = key == page
            if btn.isChecked() != active:
                btn.setChecked(active)
            # активная иконка — янтарная, остальные приглушённые
            icon_name = next(ic for k, _, ic in NAV_ITEMS if k == key)
            color = ACCENT_HI if active else MUTED
            btn.setIcon(QIcon(icons.pixmap(icon_name, color, 19, 1.9)))
            btn.setAccessibleName("Раздел " + btn.text().strip())

    def _connect_text(self) -> tuple[str, str]:
        c = self.controller
        online = sum(1 for r in protocol.ROLES if c.connected.get(r))
        if c.scanning:
            return "Поиск устройств…", "radar"
        if any(c.connecting.get(r) for r in protocol.ROLES):
            return "Подключение…", "refresh-cw"
        if online == 2:
            return "2 из 2 в сети", "wifi"
        if online == 1:
            return "1 из 2 в сети · подключить", "wifi"
        return "Найти и подключить", "radar"

    def refresh(self) -> None:
        c = self.controller
        selected = c.ui.get("selected", protocol.ROLE_GARLAND)
        for role, card in ((protocol.ROLE_STRIP, self.strip_card), (protocol.ROLE_GARLAND, self.garland_card)):
            ctrl = c.data["controls"][role]
            dev = c.data["devices"][role]
            card.refresh(
                connected=bool(c.connected.get(role)),
                connecting=bool(c.connecting.get(role)),
                power=bool(ctrl.get("power")),
                color=ctrl.get("color", "#63D7FF"),
                selected=selected == role,
                ble_name=dev.get("ble_name") or "",
                address=dev.get("address") or "",
                model_id=dev.get("model_id") or "",
            )
        online = sum(1 for r in protocol.ROLES if c.connected.get(r))
        self.combined_card.refresh(selected == "both", online)
        self.set_active_page(c.ui.get("page", "control"))

        text, icon_name = self._connect_text()
        self.connect_btn.setText(text)
        color = SUCCESS if online == 2 and not c.scanning and not any(c.connecting.values()) else (WARNING if c.scanning or any(c.connecting.values()) else (ACCENT if online < 2 else SUCCESS))
        self.connect_btn.setIcon(QIcon(icons.pixmap(icon_name, color, 17)))
        self.connect_btn.setToolTip(
            "Все устройства в сети. Для поиска других нажмите значок радара рядом с «Устройства»."
            if online == 2
            else "Найти и подключить ленту и гирлянду"
        )
        self.connect_btn.setEnabled(online < 2 and not c.scanning and not any(c.connecting.values()))

        # Подсказка о ближайшем таймере
        hints: list[str] = []
        q = c.data.get("quick_timers") or []
        if q:
            try:
                nearest = min(float(x.get("due", 0)) for x in q)
                import time

                hints.append("Таймер через " + _short_countdown(nearest - time.time()))
            except Exception:
                pass
        sched = c.data.get("schedules") or []
        if sched:
            hints.append("правил: " + str(len(sched)))
        self.timers_hint.setText(" · ".join(hints) if hints else "")


def _short_countdown(seconds: float) -> str:
    s = max(0, int(seconds))
    if s >= 3600:
        return f"{s // 3600} ч {s % 3600 // 60:02d} мин"
    if s >= 60:
        return f"{s // 60} мин"
    return f"{s} с"
