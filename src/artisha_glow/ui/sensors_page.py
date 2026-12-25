"""Страница «Датчики»: проверка вольтажа/микрофона устройств и метр голоса ПК."""

from __future__ import annotations

import math

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import icons, protocol
from ..audio import AudioUnavailable, MicrophoneMonitor, list_input_devices
from ..controller import GlowController
from ..theme import (
    ACCENT,
    ACCENT_HI,
    DANGER,
    MUTED,
    MUTED_2,
    ON_ACCENT_TEXT,
    SUCCESS,
    TEXT,
    TEXT_SOFT,
    WARNING,
)
from .meters import LevelMeter
from .widgets import (
    DeviceGlyph,
    MenuSelect,
    ToggleSwitch,
    make_icon_button,
    make_label,
    repolish_widget,
    SlimSlider,
    signals_blocked,
)

BATTERY_SERVICE = "0000180f-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL_CHAR = "00002a19-0000-1000-8000-00805f9b34fb"


def _short_uuid(uuid: str) -> str:
    u = uuid.lower()
    suffix = "-0000-1000-8000-00805f9b34fb"
    if u.endswith(suffix) and len(u) == 36:
        return "0x" + u[4:8].upper()
    return u[:8]


def _db_text(value: float) -> str:
    if value <= -119.0:
        return "—"
    return f"{value:.1f}".replace(".", ",") + " dBFS"


class SensorsPage(QWidget):
    open_mic_modes = Signal()

    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self.audio = MicrophoneMonitor(self)
        self.audio.listeningFailed.connect(self._on_audio_listening_failed)
        self._input_map: dict[str, int] = {}
        self._input_choices: list[dict] = []
        self._voice_ui = False
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(60)
        self._poll_timer.timeout.connect(self._poll_audio)
        self._build_ui()
        self._refresh_audio_devices()
        self._apply_stored_threshold()
        self.refresh_device_info()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _card() -> QFrame:
        card = QFrame()
        card.setProperty("card", True)
        return card

    def _make_device_tile(self, role: str, *, value_text: str, subtext: str, badge: str, badge_tone: str) -> QFrame:
        tile = QFrame()
        tile.setProperty("subcard", True)
        lay = QVBoxLayout(tile)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(9)
        glyph = DeviceGlyph(role, ACCENT, 40)
        top.addWidget(glyph)
        names = QVBoxLayout()
        names.setSpacing(0)
        title = QLabel(protocol.ROLE_NAMES[role])
        title.setStyleSheet("font-size: 14px; font-weight: 600; color: " + TEXT + ";")
        self._add_ble_label(names, role)
        top.addLayout(names, 1)
        badge_label = QLabel(badge)
        badge_label.setProperty("role", "badge")
        badge_label.setProperty("tone", badge_tone)
        top.addWidget(badge_label, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(top)
        value_row = QHBoxLayout()
        value_row.setSpacing(5)
        value = QLabel(value_text)
        value.setStyleSheet('font-family: "Bahnschrift"; font-size: 34px; color: ' + TEXT + ';')
        value_row.addWidget(value)
        sub = QLabel(subtext)
        sub.setProperty("role", "caption")
        sub.setWordWrap(True)
        value_row.addWidget(sub, 1, Qt.AlignmentFlag.AlignBottom)
        lay.addLayout(value_row)
        return tile

    def _add_ble_label(self, column: QVBoxLayout, role: str) -> None:
        lbl = QLabel("")
        lbl.setProperty("role", "caption")
        lbl.setObjectName("sensorBle_" + role)
        column.addWidget(lbl)

    def _refresh_ble_names(self) -> None:
        for role in protocol.ROLES:
            lbl = self.findChild(QLabel, "sensorBle_" + role)
            if lbl is not None:
                dev = self.controller.data["devices"].get(role, {})
                lbl.setText((dev.get("ble_name") or protocol.ROLE_NAMES[role]).strip())

    # ----------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 28)
        root.setSpacing(15)

        title = QLabel("Датчики и звук")
        title.setProperty("role", "pageTitle")
        sub = QLabel(
            "Что реально могут сообщить контроллеры — и что можно измерить с помощью микрофона компьютера."
        )
        sub.setProperty("role", "pageSub")
        sub.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(sub)

        # =============================== НАПРЯЖЕНИЕ ===============================
        volt = self._card()
        vl = QVBoxLayout(volt)
        vl.setContentsMargins(20, 15, 20, 17)
        vl.setSpacing(10)
        vh = QHBoxLayout()
        vh.setSpacing(8)
        v_ic = QLabel()
        v_ic.setPixmap(icons.pixmap("zap", WARNING, 20))
        vh.addWidget(v_ic)
        vt = QLabel("Напряжение")
        vt.setProperty("role", "cardTitle")
        vh.addWidget(vt)
        vh.addWidget(make_label("ПРОВЕРКА GATT", "section"))
        vh.addStretch(1)
        v_badge = QLabel("НЕДОСТУПНО")
        v_badge.setProperty("role", "badge")
        v_badge.setProperty("tone", "warn")
        vh.addWidget(v_badge)
        vl.addLayout(vh)

        vrow = QHBoxLayout()
        vrow.setSpacing(10)
        self.volt_tiles: dict[str, QFrame] = {}
        self.volt_gatt_labels: dict[str, QLabel] = {}
        for role in protocol.ROLES:
            tile = self._make_device_tile(
                role, value_text="—", subtext="Напряжение не передаётся прошивкой", badge="НЕТ ТЕЛЕМЕТРИИ", badge_tone="warn"
            )
            self.volt_tiles[role] = tile
            gatt = QLabel("")
            gatt.setProperty("role", "micro")
            gatt.setWordWrap(True)
            # Добавляем в конец tile-лейаута (после value row).
            tile.layout().addWidget(gatt)
            self.volt_gatt_labels[role] = gatt
            vrow.addWidget(tile, 1)
        vl.addLayout(vrow)
        self.voltage_explanation = QLabel(
            "В GATT обоих контроллеров нет сервиса батареи 0x180F и характеристики напряжения/заряда. "
            "В протоколе ELK/MELK тоже нет команды чтения вольтажа. Это ограничение железа и прошивки, а не приложения. "
            "Для реального измерения нужен внешний USB‑мультиметр."
        )
        self.voltage_explanation.setProperty("role", "caption")
        self.voltage_explanation.setWordWrap(True)
        vl.addWidget(self.voltage_explanation)
        root.addWidget(volt)

        # =============================== МИКРОФОН УСТРОЙСТВ ===============================
        mic_dev = self._card()
        ml = QVBoxLayout(mic_dev)
        ml.setContentsMargins(20, 15, 20, 17)
        ml.setSpacing(10)
        mh = QHBoxLayout()
        mh.setSpacing(8)
        mic_ic = QLabel()
        mic_ic.setPixmap(icons.pixmap("mic", ACCENT_HI, 20))
        mh.addWidget(mic_ic)
        mt = QLabel("Микрофон устройств")
        mt.setProperty("role", "cardTitle")
        mh.addWidget(mt)
        mh.addStretch(1)
        m_badge = QLabel("АУДИОПОТОК НЕДОСТУПЕН")
        m_badge.setProperty("role", "badge")
        m_badge.setProperty("tone", "warn")
        mh.addWidget(m_badge)
        ml.addLayout(mh)

        mrow = QHBoxLayout()
        mrow.setSpacing(10)

        strip_mic = QFrame()
        strip_mic.setProperty("subcard", True)
        sm = QVBoxLayout(strip_mic)
        sm.setContentsMargins(14, 12, 14, 12)
        sm.setSpacing(6)
        sh = QHBoxLayout()
        sh.setSpacing(9)
        sh.addWidget(DeviceGlyph("strip", ACCENT, 40))
        st = QLabel("Лента · ELK-BLEDOM")
        st.setStyleSheet("font-size: 14px; font-weight: 600; color: " + TEXT + ";")
        sh.addWidget(st, 1)
        sb = QLabel("НЕТ МИКРОФОНА")
        sb.setProperty("role", "badge")
        sb.setProperty("tone", "warn")
        sh.addWidget(sb)
        sm.addLayout(sh)
        stxt = QLabel(
            "У классического ELK-BLEDOM нет встроенного микрофона. Приложение может лишь менять цвет — "
            "для музыки микрофон должен быть у телефона или ПК."
        )
        stxt.setProperty("role", "caption")
        stxt.setWordWrap(True)
        sm.addWidget(stxt)
        sm.addStretch(1)
        mrow.addWidget(strip_mic, 1)

        gar_mic = QFrame()
        gar_mic.setProperty("subcard", True)
        gm = QVBoxLayout(gar_mic)
        gm.setContentsMargins(14, 12, 14, 12)
        gm.setSpacing(6)
        gh = QHBoxLayout()
        gh.setSpacing(9)
        gh.addWidget(DeviceGlyph("garland", ACCENT, 40))
        gt = QLabel("Гирлянда · MELK-OA10")
        gt.setStyleSheet("font-size: 14px; font-weight: 600; color: " + TEXT + ";")
        gh.addWidget(gt, 1)
        gb = QLabel("ТОЛЬКО РЕЖИМЫ")
        gb.setProperty("role", "badge")
        gb.setProperty("tone", "warn")
        gh.addWidget(gb)
        gm.addLayout(gh)
        gtxt = QLabel(
            "Гирлянда умеет 8 звуковых режимов и настройку чувствительности, но не передаёт звук или уровень голоса. "
            "Аудиохарактеристик в GATT нет — прослушать её микрофон на ПК нельзя."
        )
        gtxt.setProperty("role", "caption")
        gtxt.setWordWrap(True)
        gm.addWidget(gtxt)
        gm.addStretch(1)
        self.mic_modes_btn = QPushButton("Открыть микрофонные режимы →")
        self.mic_modes_btn.setProperty("kind", "ghost")
        self.mic_modes_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic_modes_btn.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.mic_modes_btn.setStyleSheet("padding: 5px 0px 5px 0px;")
        self.mic_modes_btn.clicked.connect(self.open_mic_modes.emit)
        self.mic_modes_btn.setEnabled(True)
        gm.addWidget(self.mic_modes_btn, 0, Qt.AlignmentFlag.AlignLeft)
        mrow.addWidget(gar_mic, 1)
        ml.addLayout(mrow)
        root.addWidget(mic_dev)

        # =============================== МИКРОФОН ПК ===============================
        pc = self._card()
        pl = QVBoxLayout(pc)
        pl.setContentsMargins(20, 15, 20, 17)
        pl.setSpacing(10)
        ph = QHBoxLayout()
        ph.setSpacing(8)
        p_ic = QLabel()
        p_ic.setPixmap(icons.pixmap("activity", ACCENT, 20))
        ph.addWidget(p_ic)
        pt = QLabel("Микрофон компьютера")
        pt.setProperty("role", "cardTitle")
        ph.addWidget(pt)
        ph.addWidget(make_label("АЛЬТЕРНАТИВА · ТОЛЬКО ПК", "section"))
        ph.addStretch(1)
        self.audio_state_badge = QLabel("ВЫКЛ")
        self.audio_state_badge.setProperty("role", "badge")
        ph.addWidget(self.audio_state_badge)
        pl.addLayout(ph)

        intro = QLabel(
            "Это не микрофон гирлянды или ленты — это вход вашей звуковой карты. Захват идёт только в памяти, "
            "аудио не записывается и никуда не отправляется. Так можно проверить чувствительность своего голоса."
        )
        intro.setProperty("role", "caption")
        intro.setWordWrap(True)
        pl.addWidget(intro)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.input_select = MenuSelect([("", "Поиск микрофона…")])
        self.input_select.setFixedHeight(36)
        self.input_select.setMinimumWidth(360)
        self.input_select.valueChanged.connect(self._on_input_changed)
        controls.addWidget(self.input_select, 1)
        self.refresh_mics_btn = make_icon_button("refresh-cw", "Обновить список микрофонов", 16)
        self.refresh_mics_btn.setFixedSize(36, 36)
        self.refresh_mics_btn.clicked.connect(self._refresh_audio_devices)
        controls.addWidget(self.refresh_mics_btn)
        self.capture_btn = QPushButton("Включить микрофон")
        self.capture_btn.setProperty("kind", "primary")
        self.capture_btn.setIcon(QIcon(icons.pixmap("mic", ON_ACCENT_TEXT, 17, 2.1)))
        self.capture_btn.setIconSize(QSize(17, 17))
        self.capture_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.capture_btn.clicked.connect(self._toggle_capture)
        controls.addWidget(self.capture_btn)
        pl.addLayout(controls)

        meter_top = QHBoxLayout()
        meter_top.setSpacing(7)
        self.level_label = QLabel("0")
        self.level_label.setStyleSheet('font-family: "Bahnschrift"; font-size: 44px; color: ' + TEXT + ';')
        meter_top.addWidget(self.level_label)
        pct = QLabel("%")
        pct.setProperty("role", "caption")
        pct.setContentsMargins(0, 0, 0, 9)
        meter_top.addWidget(pct, 0, Qt.AlignmentFlag.AlignBottom)
        self.voice_badge = QLabel("ТИШИНА")
        self.voice_badge.setProperty("role", "badge")
        meter_top.addWidget(self.voice_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        meter_top.addStretch(1)
        self.db_label = QLabel("— dBFS")
        self.db_label.setStyleSheet('font-family: "Bahnschrift"; font-size: 20px; color: ' + TEXT_SOFT + ';')
        meter_top.addWidget(self.db_label)
        self.peak_label = QLabel("пик —")
        self.peak_label.setProperty("role", "caption")
        meter_top.addWidget(self.peak_label)
        pl.addLayout(meter_top)

        self.level_meter = LevelMeter()
        self.level_meter.setMinimumHeight(46)
        pl.addWidget(self.level_meter)

        sens_row = QHBoxLayout()
        sens_row.setSpacing(8)
        sens_lbl = QLabel("Чувствительность голоса")
        sens_lbl.setProperty("role", "caption")
        sens_row.addWidget(sens_lbl)
        self.threshold_slider = SlimSlider()
        self.threshold_slider.setRange(0, 100)
        self.threshold_slider.setValue(55)
        self.threshold_slider.valueChanged.connect(self._on_threshold_changed)
        self.threshold_slider.setMinimumWidth(220)
        sens_row.addWidget(self.threshold_slider)
        self.threshold_label = QLabel("−40 dBFS")
        self.threshold_label.setProperty("role", "caption")
        self.threshold_label.setMinimumWidth(84)
        sens_row.addWidget(self.threshold_label)
        sens_row.addStretch(1)
        pl.addLayout(sens_row)

        listen_row = QHBoxLayout()
        listen_row.setSpacing(8)
        self.listen_switch = ToggleSwitch(False)
        self.listen_switch.setAccessibleName("Прослушивать микрофон в колонках")
        self.listen_switch.toggled.connect(self._on_listen_toggled)
        listen_row.addWidget(self.listen_switch)
        listen_col = QVBoxLayout()
        listen_col.setSpacing(0)
        listen_title = QLabel("Прослушивать в колонках")
        listen_title.setStyleSheet("font-size: 12px; font-weight: 600; color: " + TEXT_SOFT + ";")
        listen_sub = QLabel("Лучше надеть наушники — иначе возможна акустическая обратная связь.")
        listen_sub.setProperty("role", "caption")
        listen_sub.setWordWrap(True)
        listen_col.addWidget(listen_title)
        listen_col.addWidget(listen_sub)
        listen_row.addLayout(listen_col, 1)
        pl.addLayout(listen_row)

        root.addWidget(pc)
        self.audio_card = pc

        self.audio_hint = QLabel("")
        self.audio_hint.setProperty("role", "caption")
        self.audio_hint.setWordWrap(True)
        root.addWidget(self.audio_hint)
        root.addStretch(1)

        self._audio_idle_ui()

    # ------------------------------------------------------------------ actions
    def _apply_stored_threshold(self) -> None:
        value = int(self.controller.ui.get("voice_threshold", 55))
        value = max(0, min(100, value))
        with signals_blocked(self.threshold_slider):
            self.threshold_slider.setValue(value)
        self._apply_threshold_value(value)

    def _threshold_db(self, value: int) -> float:
        # 0 → −15 dBFS (нужен громкий голос), 100 → −60 dBFS (ловит шёпот).
        return -15.0 - (max(0, min(100, int(value))) / 100.0) * 45.0

    def _apply_threshold_value(self, value: int) -> None:
        threshold = self._threshold_db(value)
        self.audio.set_threshold_db(threshold)
        self.threshold_label.setText(("−" if threshold < 0 else "") + f"{abs(threshold):.0f} dBFS")
        self.level_meter.set_threshold(max(0.0, min(100.0, (threshold + 60.0) / 60.0 * 100.0)))

    def _on_threshold_changed(self, value: int) -> None:
        self._apply_threshold_value(int(value))
        self.controller.ui["voice_threshold"] = int(value)
        self.controller.request_save()

    def _refresh_audio_devices(self) -> None:
        if self.audio.running:
            return
        old_value = self.input_select.value()
        self._input_choices = list_input_devices()
        self._input_map = {}
        options: list[tuple[str, str]] = []
        default_key = ""
        for d in self._input_choices:
            key = str(d["index"])
            self._input_map[key] = d["index"]
            label = d["display"]
            if d["default"]:
                label = "★ " + label
                default_key = key
            options.append((key, label))
        if not options:
            options = [("", "Микрофон не найден")]
        self.input_select.set_options(options)
        chosen = ""
        if old_value in self._input_map:
            chosen = old_value
        elif default_key:
            chosen = default_key
        elif options:
            chosen = options[0][0]
        self.input_select.set_value(chosen, emit=False)
        self.input_select.setEnabled(bool(self._input_choices))
        self.capture_btn.setEnabled(bool(self._input_choices))
        if not self._input_choices:
            self.audio_hint.setText("Windows не нашёл ни одного микрофона. Подключите гарнитуру или USB‑микрофон и нажмите «Обновить список».")
            self.controller._append_log("warning", "Микрофон ПК: устройства не найдены.")
        elif self.audio.running:
            self.audio_hint.setText("")
        else:
            self.audio_hint.setText("Выберите микрофон и нажмите «Включить микрофон». Разрешение Windows запрашивается только при первом запуске.")
            self.controller._append_log("info", f"Микрофон ПК: найдено устройств — {len(self._input_choices)}.")

    def _on_input_changed(self, _value: str) -> None:
        pass

    def _selected_device_index(self) -> int | None:
        key = self.input_select.value()
        return self._input_map.get(key)

    def _audio_idle_ui(self) -> None:
        self.level_label.setText("0")
        self.db_label.setText("— dBFS")
        self.peak_label.setText("пик —")
        self.voice_badge.setText("ТИШИНА")
        self.voice_badge.setProperty("tone", "info")
        repolish_widget(self.voice_badge)
        self.level_meter.set_level(0, 0, False)
        self.audio_state_badge.setText("ВЫКЛ")
        self.audio_state_badge.setProperty("tone", "info")
        repolish_widget(self.audio_state_badge)
        self.listen_switch.setEnabled(False)
        self.listen_switch.set_checked_silent(False)
        self._voice_ui = False

    def _toggle_capture(self) -> None:
        if self.audio.running:
            self.stop_audio()
            return
        idx = self._selected_device_index()
        try:
            self.audio.start(idx)
        except AudioUnavailable as exc:
            self.controller.toast.emit(str(exc), "error")
            self.audio_hint.setText(str(exc))
            self._audio_idle_ui()
            return
        self._poll_timer.start()
        self.controller._append_log("info", "Микрофон ПК: захват включён.")
        self.audio_state_badge.setText("ЗАХВАТ")
        self.audio_state_badge.setProperty("tone", "good")
        repolish_widget(self.audio_state_badge)
        self.capture_btn.setText("Остановить микрофон")
        self.capture_btn.setProperty("kind", "secondary")
        self.capture_btn.setIcon(QIcon(icons.pixmap("x", TEXT_SOFT, 16)))
        repolish_widget(self.capture_btn)
        self.input_select.setEnabled(False)
        self.refresh_mics_btn.setEnabled(False)
        self.listen_switch.setEnabled(True)
        self.audio_hint.setText("Микрофон активен. Говорите — уровень и чувствительность обновляются в реальном времени. Аудио не сохраняется.")

    def stop_audio(self) -> None:
        was_running = self.audio.running
        self._poll_timer.stop()
        try:
            self.audio.stop()
        except Exception:
            pass
        self.audio_state_badge.setText("ВЫКЛ")
        self.audio_state_badge.setProperty("tone", "info")
        repolish_widget(self.audio_state_badge)
        self.capture_btn.setText("Включить микрофон")
        self.capture_btn.setProperty("kind", "primary")
        self.capture_btn.setIcon(QIcon(icons.pixmap("mic", ON_ACCENT_TEXT, 17, 2.1)))
        repolish_widget(self.capture_btn)
        self.input_select.setEnabled(bool(self._input_choices))
        self.refresh_mics_btn.setEnabled(True)
        self._audio_idle_ui()
        if was_running:
            self.controller._append_log("info", "Микрофон ПК: захват остановлен.")
        if self._input_choices:
            self.audio_hint.setText("Выберите микрофон и нажмите «Включить микрофон». Разрешение Windows запрашивается только при первом запуске.")

    def _on_listen_toggled(self, checked: bool) -> None:
        if not self.audio.running:
            if checked:
                self.listen_switch.set_checked_silent(False)
            return
        try:
            self.audio.set_listening(bool(checked))
        except AudioUnavailable as exc:
            self.listen_switch.set_checked_silent(False)
            self.controller.toast.emit(str(exc), "warning")
            self.audio_hint.setText(str(exc))

    def _on_audio_listening_failed(self, message: str) -> None:
        self.listen_switch.set_checked_silent(False)
        self.controller.toast.emit(message, "warning")
        self.audio_hint.setText(message)

    def _poll_audio(self) -> None:
        if not self.audio.running:
            return
        lv = self.audio.read_level()
        self.level_label.setText(str(int(round(lv["level"]))))
        self.db_label.setText(_db_text(lv["db"]))
        self.peak_label.setText("пик " + _db_text(lv["peak_db"]))
        self.level_meter.set_level(lv["level"], lv["peak_level"], lv["voice"])
        voice = bool(lv["voice"])
        if voice != self._voice_ui:
            self._voice_ui = voice
            self.voice_badge.setText("ГОЛОС ОБНАРУЖЕН" if voice else "ТИШИНА")
            self.voice_badge.setProperty("tone", "good" if voice else "info")
            repolish_widget(self.voice_badge)

    # ------------------------------------------------------------------ refresh
    def _gatt_summary(self, role: str) -> tuple[str, bool]:
        services = self.controller.gatt_services.get(role) or []
        if not services:
            return "GATT ещё не прочитан — подключите устройство.", False
        short: list[str] = []
        all_uuids: set[str] = set()
        for service in services:
            u = str(service.get("uuid", "")).lower()
            all_uuids.add(u)
            for char in service.get("characteristics", []):
                all_uuids.add(str(char).lower())
            s = _short_uuid(u)
            if s not in short:
                short.append(s)
        has_battery = BATTERY_SERVICE in all_uuids or BATTERY_LEVEL_CHAR in all_uuids
        return "GATT: " + " · ".join(short) + " · сервис батареи " + ("найден" if has_battery else "0x180F отсутствует"), has_battery

    def refresh_device_info(self) -> None:
        self._refresh_ble_names()
        for role in protocol.ROLES:
            summary, has_battery = self._gatt_summary(role)
            self.volt_gatt_labels[role].setText(summary)
            if has_battery:
                self.volt_gatt_labels[role].setStyleSheet("color: " + SUCCESS + ";")
            else:
                self.volt_gatt_labels[role].setStyleSheet("color: " + MUTED + ";")

    def refresh(self) -> None:
        self.refresh_device_info()

    def shutdown(self) -> None:
        self.stop_audio()
