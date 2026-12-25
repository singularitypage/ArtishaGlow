"""Главная страница «Пульт»: цвет, яркость, Boost, сцены и питание."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import catalog, icons, protocol
from ..controller import QUICK_SCENES, GlowController
from ..theme import ACCENT, ACCENT_HI, ACCENT_LO, DANGER, MUTED, MUTED_2, SUCCESS, TEXT, WARNING
from .widgets import (
    ColorPicker,
    DeviceGlyph,
    EffectGlyph,
    SlimSlider as Slider,
    ToggleSwitch,
    make_label,
    repolish_widget,
    set_button_icon,
    set_prop,
    signals_blocked,
)

SWATCHES: list[tuple[str, str]] = [
    ("#FFE2BD", "Тёплый белый"),
    ("#FFB45E", "Янтарь"),
    ("#FF7A7A", "Коралл"),
    ("#D18BFF", "Лаванда"),
    ("#7C8CFF", "Индиго"),
    ("#58C7FF", "Небо"),
    ("#4DE3B0", "Мята"),
    ("#FFFFFF", "Белый"),
]


class SceneButton(QFrame):
    clicked = Signal()

    def __init__(self, scene: dict[str, Any], parent: QWidget | None = None):
        super().__init__(parent)
        self.scene_id = scene["id"]
        self.setObjectName("sceneCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedHeight(64)
        row = QHBoxLayout(self)
        row.setContentsMargins(11, 9, 11, 9)
        row.setSpacing(9)
        self.dot = QLabel()
        self.dot.setFixedSize(28, 28)
        self.dot.setStyleSheet(
            f"background-color: {scene['color']}; border-radius: 14px; border: 1px solid rgba(255,255,255,0.18);"
        )
        row.addWidget(self.dot)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        name = QLabel(scene["name"])
        name.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F8FC;")
        sub = QLabel(f"{scene['brightness']}% яркости")
        sub.setProperty("role", "caption")
        col.addWidget(name)
        col.addWidget(sub)
        row.addLayout(col, 1)
        for w in (self.dot, name, sub):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class ControlPage(QWidget):
    open_effects = Signal()

    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self._updating = False
        self._swatch_buttons: dict[str, QPushButton] = {}
        self._scene_buttons: list[SceneButton] = []
        self._quick_buttons: list[tuple[int, QPushButton]] = []
        self._build_ui()

    # ------------------------------------------------------------------ target
    def target(self) -> str:
        return self.controller.ui.get("selected", protocol.ROLE_GARLAND)

    def _roles(self) -> tuple[str, ...]:
        return protocol.split_target(self.target())

    # --------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 26)
        root.setSpacing(17)

        # Шапка
        header = QHBoxLayout()
        header.setSpacing(16)
        titles = QVBoxLayout()
        titles.setSpacing(3)
        self.title_label = QLabel("Пульт")
        self.title_label.setProperty("role", "pageTitle")
        self.subtitle_label = QLabel("")
        self.subtitle_label.setProperty("role", "pageSub")
        self.subtitle_label.setWordWrap(True)
        titles.addWidget(self.title_label)
        titles.addWidget(self.subtitle_label)
        header.addLayout(titles, 1)
        self.power_btn = QPushButton("Включить")
        self.power_btn.setObjectName("powerButton")
        self.power_btn.setFixedHeight(48)
        self.power_btn.setIconSize(QSize(18, 18))
        self.power_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.power_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.power_btn.clicked.connect(lambda: self.controller.toggle_power(self.target()))
        header.addWidget(self.power_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        # Баннер отсутствия соединения
        self.banner = QFrame()
        self.banner.setObjectName("banner")
        banner_row = QHBoxLayout(self.banner)
        banner_row.setContentsMargins(13, 8, 9, 8)
        banner_row.setSpacing(9)
        self.banner_icon = QLabel()
        self.banner_icon.setPixmap(icons.pixmap("info", WARNING, 18))
        banner_row.addWidget(self.banner_icon)
        self.banner_text = QLabel("")
        self.banner_text.setObjectName("bannerText")
        self.banner_text.setWordWrap(True)
        banner_row.addWidget(self.banner_text, 1)
        self.banner_btn = QPushButton("Подключить")
        self.banner_btn.setProperty("kind", "ghost")
        self.banner_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.banner_btn.setStyleSheet("padding: 5px 10px 5px 10px; font-size: 12px;")
        self.banner_btn.clicked.connect(lambda: self.controller.connect_target(self.target()))
        banner_row.addWidget(self.banner_btn)
        self.banner.hide()
        root.addWidget(self.banner)

        # Две колонки
        body = QHBoxLayout()
        body.setSpacing(17)

        self.color_card = QFrame()
        self.color_card.setProperty("card", True)
        color_lay = QVBoxLayout(self.color_card)
        color_lay.setContentsMargins(20, 17, 20, 18)
        color_lay.setSpacing(12)
        ct = QHBoxLayout()
        ct.setSpacing(8)
        ct.addWidget(self._card_title("Цвет"))
        ct.addStretch(1)
        self.color_hex_badge = QLabel("#63D7FF")
        self.color_hex_badge.setProperty("role", "badge")
        self.color_hex_badge.setFont(self._mono_font())
        ct.addWidget(self.color_hex_badge)
        color_lay.addLayout(ct)
        self.picker = ColorPicker("#63D7FF")
        self.picker.setMinimumHeight(295)
        self.picker.colorChanged.connect(self._on_picker_color)
        color_lay.addWidget(self.picker, 1)

        swatch_row = QHBoxLayout()
        swatch_row.setSpacing(8)
        swatch_label = QLabel("Быстрый выбор")
        swatch_label.setProperty("role", "caption")
        swatch_row.addWidget(swatch_label)
        swatch_row.addStretch(1)
        for hex_color, name in SWATCHES:
            b = QPushButton()
            b.setFixedSize(26, 26)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip(name)
            b.setAccessibleName("Цвет: " + name)
            b.clicked.connect(lambda checked=False, c=hex_color: self._on_swatch(c))
            self._style_swatch(b, hex_color, False)
            swatch_row.addWidget(b)
            self._swatch_buttons[hex_color] = b
        color_lay.addLayout(swatch_row)
        body.addWidget(self.color_card, 13)

        # Правая колонка
        right = QVBoxLayout()
        right.setSpacing(15)
        self.brightness_card = QFrame()
        self.brightness_card.setProperty("card", True)
        bright_lay = QVBoxLayout(self.brightness_card)
        bright_lay.setContentsMargins(20, 16, 20, 17)
        bright_lay.setSpacing(9)
        bt = QHBoxLayout()
        bt.setSpacing(8)
        bt.addWidget(self._card_title("Яркость"))
        bt.addStretch(1)
        val_col = QHBoxLayout()
        val_col.setSpacing(4)
        self.value_label = QLabel("75")
        self.value_label.setObjectName("valueLabel")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        self.unit_label = QLabel("%")
        self.unit_label.setObjectName("unitLabel")
        self.unit_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)
        self.unit_label.setContentsMargins(0, 0, 0, 9)
        val_col.addWidget(self.value_label)
        val_col.addWidget(self.unit_label)
        bt.addLayout(val_col)
        bright_lay.addLayout(bt)

        self.brightness_slider = Slider()
        self.brightness_slider.setRange(0, 100)
        self.brightness_slider.setValue(75)
        self.brightness_slider.setToolTip("Яркость выбранных устройств")
        self.brightness_slider.valueChanged.connect(self._on_brightness_changed)
        bright_lay.addWidget(self.brightness_slider)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(6)
        quick_row.addWidget(make_label("Быстро:", "caption"))
        quick_row.addStretch(1)
        for value in (25, 50, 75, 100):
            qb = QPushButton(f"{value}%")
            qb.setObjectName("tinyChip")
            qb.setCursor(Qt.CursorShape.PointingHandCursor)
            qb.setFixedHeight(28)
            qb.clicked.connect(lambda checked=False, v=value: self._on_quick_brightness(v))
            quick_row.addWidget(qb)
            self._quick_buttons.append((value, qb))
        bright_lay.addLayout(quick_row)

        # Экспериментальный Boost
        self.boost_card = QFrame()
        self.boost_card.setObjectName("boostCard")
        boost_lay = QVBoxLayout(self.boost_card)
        boost_lay.setContentsMargins(12, 10, 12, 10)
        boost_lay.setSpacing(4)
        boost_top = QHBoxLayout()
        boost_top.setSpacing(7)
        self.boost_icon = QLabel()
        self.boost_icon.setPixmap(icons.pixmap("zap", WARNING, 18))
        boost_top.addWidget(self.boost_icon)
        self.boost_title = QLabel("Boost гирлянды")
        self.boost_title.setStyleSheet("font-size: 12px; font-weight: 600; color: #F5E2BC;")
        boost_top.addWidget(self.boost_title)
        exp = QLabel("ЭКСПЕРИМЕНТ")
        exp.setProperty("role", "badge")
        exp.setProperty("tone", "warn")
        boost_top.addWidget(exp)
        boost_top.addStretch(1)
        self.boost_switch = ToggleSwitch(False)
        self.boost_switch.setAccessibleName("Экспериментальный Boost гирлянды")
        self.boost_switch.toggled.connect(self._on_boost_toggled)
        boost_top.addWidget(self.boost_switch)
        boost_lay.addLayout(boost_top)
        self.boost_caption = QLabel("")
        self.boost_caption.setProperty("role", "caption")
        self.boost_caption.setWordWrap(True)
        boost_lay.addWidget(self.boost_caption)
        bright_lay.addWidget(self.boost_card)
        right.addWidget(self.brightness_card)

        self.mode_card = QFrame()
        self.mode_card.setProperty("card", True)
        mode_lay = QHBoxLayout(self.mode_card)
        mode_lay.setContentsMargins(16, 13, 16, 13)
        mode_lay.setSpacing(11)
        self.mode_glyph = EffectGlyph("color", 40)
        mode_lay.addWidget(self.mode_glyph)
        mode_col = QVBoxLayout()
        mode_col.setSpacing(0)
        mode_caption = make_label("СЕЙЧАС", "section")
        mode_col.addWidget(mode_caption)
        self.mode_label = QLabel("Ровный цвет")
        self.mode_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #F2F8FC;")
        mode_col.addWidget(self.mode_label)
        self.mode_sub = make_label("", "caption")
        self.mode_sub.setWordWrap(True)
        mode_col.addWidget(self.mode_sub)
        mode_lay.addLayout(mode_col, 1)
        self.mode_btn = QPushButton("Эффекты →")
        self.mode_btn.setProperty("kind", "ghost")
        self.mode_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_btn.clicked.connect(self.open_effects.emit)
        mode_lay.addWidget(self.mode_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        right.addWidget(self.mode_card)
        right.addStretch(1)
        body.addLayout(right, 8)
        root.addLayout(body)

        # Быстрые сцены
        self.scenes_card = QFrame()
        self.scenes_card.setProperty("card", True)
        sc_lay = QVBoxLayout(self.scenes_card)
        sc_lay.setContentsMargins(20, 14, 20, 16)
        sc_lay.setSpacing(11)
        sc_top = QHBoxLayout()
        sc_top.addWidget(self._card_title("Быстрые сцены"))
        sc_top.addStretch(1)
        sc_top.addWidget(make_label("Цвет и яркость одним касанием", "caption"))
        sc_lay.addLayout(sc_top)
        sc_row = QHBoxLayout()
        sc_row.setSpacing(9)
        for scene in QUICK_SCENES:
            b = SceneButton(scene)
            b.clicked.connect(lambda sid=scene["id"]: self.controller.apply_scene(sid, self.target()))
            self._scene_buttons.append(b)
            sc_row.addWidget(b, 1)
        sc_lay.addLayout(sc_row)
        root.addWidget(self.scenes_card)

        root.addStretch(1)

    @staticmethod
    def _card_title(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setProperty("role", "cardTitle")
        return lbl

    @staticmethod
    def _mono_font():
        from PySide6.QtGui import QFont

        f = QFont("Cascadia Mono", 9)
        return f

    @staticmethod
    def _style_swatch(btn: QPushButton, hex_color: str, selected: bool) -> None:
        border = "2px solid #FFF8EE" if selected else "1px solid rgba(255,255,255,0.20)"
        btn.setStyleSheet(
            "QPushButton { background-color: " + hex_color + "; border: " + border + "; border-radius: 13px; padding: 0px; }"
            "QPushButton:hover { border: 2px solid rgba(255,255,255,0.82); }"
            "QPushButton:disabled { border: 1px solid #2A3145; }"
        )

    # ---------------------------------------------------------------- handlers
    def _on_picker_color(self, color: QColor) -> None:
        if self._updating:
            return
        self.controller.set_color(self.target(), color)

    def _on_swatch(self, hex_color: str) -> None:
        self.controller.set_color(self.target(), hex_color)

    def _on_brightness_changed(self, value: int) -> None:
        if self._updating:
            return
        self.controller.set_brightness(self.target(), int(value))

    def _on_quick_brightness(self, value: int) -> None:
        self.controller.set_brightness(self.target(), int(value))

    def _on_boost_toggled(self, checked: bool) -> None:
        if self._updating:
            return
        self.controller.set_boost(self.target(), bool(checked))

    # ---------------------------------------------------------------- refresh
    def _reference_role(self, roles: tuple[str, ...]) -> str:
        connected = self.controller.connected
        if protocol.ROLE_GARLAND in roles and connected.get(protocol.ROLE_GARLAND):
            return protocol.ROLE_GARLAND
        for role in roles:
            if connected.get(role):
                return role
        if protocol.ROLE_GARLAND in roles:
            return protocol.ROLE_GARLAND
        return roles[0]

    def _subtitle_for(self, roles: tuple[str, ...], online: list[str]) -> str:
        c = self.controller
        names = " + ".join(protocol.ROLE_NAMES[r].lower() for r in roles)
        online_text = f"{len(online)} из {len(roles)} в сети" if len(roles) > 1 else ("в сети" if online else "не в сети")
        if not online:
            if c.scanning:
                return f"{names} · идёт поиск устройств поблизости…"
            return f"{names} · {online_text} · подключите устройство, чтобы управлять светом"
        # Имя BLE-модели и текущий режим
        dev = c.data["devices"].get(roles[0], {})
        ble = (dev.get("ble_name") or "").strip().strip()
        parts = [p for p in (ble, online_text) if p]
        if len(roles) == 1:
            active = c.data["controls"][roles[0]].get("active_effect")
            info = catalog.effect_by_key(active)
        else:
            actives = {c.data["controls"][r].get("active_effect") for r in roles}
            info = catalog.effect_by_key(next(iter(actives))) if len(actives) == 1 and next(iter(actives)) else None
            if len(actives) > 1:
                return " · ".join(parts) + " · разные режимы"
        if info:
            parts.append("эффект «" + info.name + "»")
        elif all(c.data["controls"][r].get("active_effect") is None for r in roles if r in online):
            parts.append("ровный цвет")
        return " · ".join(parts)

    def refresh(self) -> None:
        c = self.controller
        target = self.target()
        roles = protocol.split_target(target)
        online = [r for r in roles if c.connected.get(r)]
        any_online = bool(online)
        self._updating = True
        try:
            # Заголовок
            if len(roles) == 1:
                role = roles[0]
                self.title_label.setText(protocol.ROLE_NAMES[role])
            else:
                self.title_label.setText("Обе вместе")
            self.subtitle_label.setText(self._subtitle_for(roles, online))

            # Баннер
            waiting = [r for r in roles if not c.connected.get(r)]
            connecting = [r for r in roles if c.connecting.get(r)]
            if not waiting:
                self.banner.hide()
            else:
                self.banner.show()
                if connecting:
                    self.banner_text.setText("Подключение: " + ", ".join(protocol.ROLE_NAMES[r].lower() for r in connecting) + "…")
                    self.banner_btn.setText("Подключаю…")
                    self.banner_btn.setEnabled(False)
                elif c.scanning and not any_online:
                    self.banner_text.setText("Ищу Bluetooth-устройства рядом… Обычно это занимает несколько секунд.")
                    self.banner_btn.setText("Поиск…")
                    self.banner_btn.setEnabled(False)
                else:
                    if any_online:
                        txt = ", ".join(protocol.ROLE_NAMES[r] for r in waiting) + " не в сети — команды применяются только к подключённым устройствам."
                    else:
                        txt = "Устройство не в сети. Включите его и подключитесь, чтобы управлять светом."
                    self.banner_text.setText(txt)
                    self.banner_btn.setText("Подключить")
                    self.banner_btn.setEnabled(True)
                set_prop(self.banner, "level", "warning" if not any_online else "info")
                self.banner_icon.setPixmap(icons.pixmap("info", WARNING if not any_online else "#8BD3FF", 18))

            # Питание
            self.power_btn.setEnabled(any_online)
            if any_online:
                all_on = all(bool(c.data["controls"][r].get("power")) for r in online)
                self.power_btn.setText(("Выключить" if all_on else "Включить") + (" обе" if len(roles) > 1 else ""))
                self.power_btn.setProperty("on", "true" if all_on else "false")
                self.power_btn.setIcon(
                    QIcon(icons.pixmap("power", "#042338" if all_on else ACCENT_HI, 18, 2.2))
                )
                self.power_btn.setIconSize(QSize(18, 18))
            else:
                self.power_btn.setText("Нет в сети")
                self.power_btn.setProperty("on", "false")
                self.power_btn.setIcon(QIcon(icons.pixmap("power", MUTED_2, 18, 2.2)))
            repolish_widget(self.power_btn)

            # Данные выбранного устройства
            ref = self._reference_role(roles)
            ctrl = c.data["controls"][ref]
            color = QColor(ctrl.get("color", "#63D7FF"))
            if not color.isValid():
                color = QColor("#63D7FF")
            garland_connected = protocol.ROLE_GARLAND in roles and bool(c.connected.get(protocol.ROLE_GARLAND))
            garland_ctrl = c.data["controls"][protocol.ROLE_GARLAND]
            boost_on = bool(garland_ctrl.get("boost")) and garland_connected
            boost_available = (protocol.ROLE_GARLAND in roles) and bool(c.connected.get(protocol.ROLE_GARLAND))

            # Цвет
            self.picker.set_color(color.name().upper())
            self.picker.setEnabled(any_online)
            self.color_card.setEnabled(any_online)
            self.color_hex_badge.setText(color.name().upper())
            for hex_color, btn in self._swatch_buttons.items():
                self._style_swatch(btn, hex_color, QColor(hex_color).rgb() == color.rgb())

            # Яркость
            max_value = 255 if boost_on else 100
            value = int(ctrl.get("brightness", 75))
            value = max(0, min(max_value, value))
            self.brightness_card.setEnabled(any_online)
            with signals_blocked(self.brightness_slider):
                self.brightness_slider.setRange(0, max_value)
                self.brightness_slider.setValue(value)
                self.brightness_slider.setEnabled(any_online)
            self.value_label.setText(str(value))
            self.unit_label.setText("BOOST" if value > 100 else "%")
            self.brightness_slider.set_accent(color.lighter(135))
            self.boost_card.setVisible(protocol.ROLE_GARLAND in roles)
            self.boost_switch.setEnabled(boost_available)
            self.boost_switch.set_checked_silent(boost_on if boost_available else False)
            self.boost_card.setProperty("on", "true" if boost_on else "false")
            repolish_widget(self.boost_card)
            self.boost_icon.setPixmap(icons.pixmap("zap", WARNING if boost_on else MUTED, 18))
            if boost_available:
                if boost_on:
                    self.boost_caption.setText(
                        f"Отправляется яркость {value}/255. Если свет не стал ярче — прошивка ограничивает уровень."
                    )
                else:
                    self.boost_caption.setText("Экспериментально: яркость 101–255 выше обычного максимума. Прошивка может ограничить уровень.")
                self.boost_card.setToolTip("Boost отправляет сырые значения яркости до 255. Это эксперимент: часть прошивок игнорирует значения выше 100.")
            else:
                self.boost_caption.setText("Подключите гирлянду, чтобы включить экспериментальный Boost.")
                self.boost_card.setToolTip("")
            for qv, qb in self._quick_buttons:
                qb.setEnabled(any_online)
                qb.setProperty("active", "true" if value == qv and value <= 100 else "false")
                repolish_widget(qb)

            # Текущий режим
            if not any_online:
                mode_name = "Нет данных"
                mode_sub = "Подключите устройство, чтобы увидеть текущий режим."
                self.mode_glyph.key = "offline"
                self.mode_glyph.update()
            else:
                infos: list[catalog.EffectInfo | None] = []
                for r in online:
                    a = c.data["controls"][r].get("active_effect")
                    infos.append(catalog.effect_by_key(a))
                if any(i is not None for i in infos):
                    if len(online) > 1 and len({i.key if i else None for i in infos}) > 1:
                        mode_name = "Разные эффекты"
                        mode_sub = "Лента и гирлянда работают независимо. Выберите устройство слева."
                    else:
                        info = next((i for i in infos if i is not None), None)
                        assert info is not None
                        mode_name = info.name
                        mode_sub = catalog.kind_label(info.kind) + (" · " + info.tab_ru if info.tab_ru and info.kind == "pattern" else "")
                        self.mode_glyph.key = info.key
                        self.mode_glyph.update()
                else:
                    mode_name = "Ровный цвет"
                    mode_sub = f"Статичный {color.name().upper()} без анимации"
                    self.mode_glyph.key = "solid:" + color.name()
                    self.mode_glyph.update()
            self.mode_label.setText(mode_name)
            self.mode_sub.setText(mode_sub)

            for b in self._scene_buttons:
                b.setEnabled(any_online)
            self.scenes_card.setEnabled(any_online)
        finally:
            self._updating = False
