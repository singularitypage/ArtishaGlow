"""Страница «Расписание»: быстрые таймеры и повторяющиеся правила."""

from __future__ import annotations

import time
from datetime import datetime, timedelta

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import icons, protocol, scheduler
from ..controller import GlowController
from ..theme import ACCENT, ACCENT_HI, MUTED, MUTED_2, SUCCESS, TEXT, WARNING
from .dialogs import ConfirmDialog
from .widgets import (
    MenuSelect,
    SegmentedControl,
    Stepper,
    ToggleSwitch,
    clear_layout,
    make_icon_button,
    make_label,
    repolish_widget,
    set_prop,
    signals_blocked,
)


class TwoDigitSpinBox(QSpinBox):
    def __init__(self, maximum: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.setRange(0, maximum)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.setFixedSize(96, 68)
        self.setStyleSheet(
            'QSpinBox { font-family: "Bahnschrift"; font-size: 34px; '
            'background-color: #071B2D; border: 1px solid #2C5B7A; border-radius: 16px; '
            'padding: 2px 4px 2px 4px; color: #F2F8FC; } '
            'QSpinBox:focus { border: 1px solid rgba(255,180,94,0.72); }'
        )

    def textFromValue(self, value: int) -> str:  # noqa: N802
        return f"{int(value):02d}"


class ScheduleDialog(QDialog):
    """Редактор правила расписания. Возвращает поля через values()."""

    def __init__(
        self,
        controller: GlowController,
        schedule: dict | None = None,
        *,
        default_target: str | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.controller = controller
        self.schedule = schedule
        self.setWindowTitle("Artisha Glow — расписание")
        self.setModal(True)
        self.setMinimumWidth(580)
        self.resize(600, 610)
        self._build_ui(default_target)
        self._load(schedule)
        self._update_preview()

    # ---------------------------------------------------------------------- UI
    def _build_ui(self, default_target: str | None) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 20)
        lay.setSpacing(13)

        title = QLabel("Изменить правило" if self.schedule else "Новое правило")
        title.setObjectName("dialogTitle")
        lay.addWidget(title)
        sub = QLabel("Artisha Glow включит или выключит выбранное устройство в заданное время. Приложение должно быть запущено.")
        sub.setObjectName("dialogSub")
        sub.setWordWrap(True)
        lay.addWidget(sub)

        lay.addWidget(make_label("ВРЕМЯ", "section"))
        time_row = QHBoxLayout()
        time_row.setSpacing(8)
        time_row.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.hour_spin = TwoDigitSpinBox(23)
        colon = QLabel(":")
        colon.setStyleSheet('font-family: "Bahnschrift"; font-size: 34px; color: #84A4C0;')
        self.minute_spin = TwoDigitSpinBox(59)
        time_row.addWidget(self.hour_spin)
        time_row.addWidget(colon)
        time_row.addWidget(self.minute_spin)
        time_row.addSpacing(12)
        self.preview_label = QLabel("")
        self.preview_label.setProperty("role", "caption")
        self.preview_label.setWordWrap(True)
        time_row.addWidget(self.preview_label, 1)
        lay.addLayout(time_row)
        self.hour_spin.valueChanged.connect(self._update_preview)
        self.minute_spin.valueChanged.connect(self._update_preview)

        days_top = QHBoxLayout()
        days_top.addWidget(make_label("ДНИ НЕДЕЛИ", "section"))
        days_top.addStretch(1)
        for label, days in (("Будни", (0, 1, 2, 3, 4)), ("Выходные", (5, 6)), ("Каждый день", tuple(range(7)))):
            link = QPushButton(label)
            link.setProperty("kind", "ghost")
            link.setStyleSheet("font-size: 11px; padding: 3px 8px 3px 8px; min-height: 0px;")
            link.setCursor(Qt.CursorShape.PointingHandCursor)
            link.clicked.connect(lambda checked=False, ds=days: self._set_days(ds))
            days_top.addWidget(link)
        lay.addLayout(days_top)

        day_row = QHBoxLayout()
        day_row.setSpacing(7)
        self.day_buttons: list[QPushButton] = []
        for i, short in enumerate(scheduler.WEEKDAY_SHORT):
            b = QPushButton(short)
            b.setProperty("kind", "chip")
            b.setCheckable(True)
            b.setFixedSize(58, 38)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.toggled.connect(self._on_day_toggle)
            day_row.addWidget(b)
            self.day_buttons.append(b)
        lay.addLayout(day_row)

        options_row = QHBoxLayout()
        options_row.setSpacing(14)
        action_col = QVBoxLayout()
        action_col.setSpacing(5)
        action_col.addWidget(make_label("ДЕЙСТВИЕ", "section"))
        self.action_control = SegmentedControl([("on", "Включить"), ("off", "Выключить")])
        action_col.addWidget(self.action_control)
        options_row.addLayout(action_col, 1)
        target_col = QVBoxLayout()
        target_col.setSpacing(5)
        target_col.addWidget(make_label("УСТРОЙСТВО", "section"))
        self.target_control = SegmentedControl([("both", "Обе"), ("strip", "Лента"), ("garland", "Гирлянда")])
        target_col.addWidget(self.target_control)
        options_row.addLayout(target_col, 1)
        lay.addLayout(options_row)

        self.error_label = QLabel("")
        self.error_label.setObjectName("errorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        lay.addWidget(self.error_label)
        lay.addStretch(1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = QPushButton("Отмена")
        cancel.setProperty("kind", "ghost")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Сохранить правило")
        save.setProperty("kind", "primary")
        save.setDefault(True)
        save.clicked.connect(self._on_save)
        footer.addWidget(cancel)
        footer.addWidget(save)
        lay.addLayout(footer)

        # значения по умолчанию для нового правила
        now = datetime.now()
        minutes = now.hour * 60 + now.minute
        nxt = ((minutes // 30) + 1) * 30
        nxt %= 24 * 60
        with signals_blocked(self.hour_spin, self.minute_spin):
            self.hour_spin.setValue(nxt // 60)
            self.minute_spin.setValue(nxt % 60)
        for b in self.day_buttons:
            with signals_blocked(b):
                b.setChecked(True)
        self.action_control.set_value("on", emit=False)
        target = default_target if default_target in ("both", "strip", "garland") else "both"
        self.target_control.set_value(target, emit=False)

    def _load(self, schedule: dict | None) -> None:
        if not schedule:
            return
        try:
            hh, mm = scheduler.parse_hhmm(schedule.get("time", "19:00"))
        except ValueError:
            hh, mm = 19, 0
        with signals_blocked(self.hour_spin, self.minute_spin):
            self.hour_spin.setValue(hh)
            self.minute_spin.setValue(mm)
        days = set(scheduler.normalize_days(schedule.get("weekdays", [])))
        for i, b in enumerate(self.day_buttons):
            with signals_blocked(b):
                b.setChecked(i in days)
        self.action_control.set_value(schedule.get("action", "on"), emit=False)
        self.target_control.set_value(schedule.get("target", "both"), emit=False)

    # ------------------------------------------------------------- interaction
    def _set_days(self, days: tuple[int, ...]) -> None:
        ds = set(days)
        for i, b in enumerate(self.day_buttons):
            with signals_blocked(b):
                b.setChecked(i in ds)
        self._update_preview()

    def _on_day_toggle(self, _checked: bool) -> None:
        self.error_label.hide()
        self._update_preview()

    def _time_text(self) -> str:
        return f"{int(self.hour_spin.value()):02d}:{int(self.minute_spin.value()):02d}"

    def _checked_days(self) -> list[int]:
        return [i for i, b in enumerate(self.day_buttons) if b.isChecked()]

    def _update_preview(self, *_args) -> None:
        days = self._checked_days()
        if not days:
            self.preview_label.setText("Выберите дни недели")
            return
        temp = {"time": self._time_text(), "weekdays": days, "enabled": True}
        now = datetime.now().astimezone()
        nxt = scheduler.next_occurrence(temp, now)
        self.preview_label.setText("Ближайший запуск:\n" + scheduler.format_next_run(nxt, now))

    def _on_save(self) -> None:
        if not self._checked_days():
            self.error_label.setText("Выберите хотя бы один день недели — иначе правило никогда не сработает.")
            self.error_label.show()
            return
        self.error_label.hide()
        self.accept()

    def values(self) -> dict:
        return {
            "time": self._time_text(),
            "weekdays": self._checked_days(),
            "action": self.action_control.value() or "on",
            "target": self.target_control.value() or "both",
        }


class SchedulePage(QWidget):
    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self._quick_sig: tuple | None = None
        self._schedule_sig: tuple | None = None
        self._quick_rows: dict[str, tuple[QLabel, float]] = {}
        self._updating = False
        self._build_ui()

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(500)
        self._tick_timer.timeout.connect(self._update_countdowns)
        self._tick_timer.start()
        self._minute_timer = QTimer(self)
        self._minute_timer.setInterval(30000)
        self._minute_timer.timeout.connect(self._refresh_next_runs)
        self._minute_timer.start()

    # ----------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 28)
        root.setSpacing(16)

        header = QVBoxLayout()
        header.setSpacing(3)
        title = QLabel("Расписание")
        title.setProperty("role", "pageTitle")
        sub = QLabel("Быстрый таймер и повторяющиеся правила для ленты и гирлянды.")
        sub.setProperty("role", "pageSub")
        sub.setWordWrap(True)
        header.addWidget(title)
        header.addWidget(sub)
        root.addLayout(header)

        # Быстрый таймер
        quick_card = QFrame()
        quick_card.setProperty("card", True)
        qlay = QVBoxLayout(quick_card)
        qlay.setContentsMargins(20, 16, 20, 16)
        qlay.setSpacing(11)
        qtop = QHBoxLayout()
        qttl = QLabel("Быстрый таймер")
        qttl.setProperty("role", "cardTitle")
        qtop.addWidget(qttl)
        qtop.addStretch(1)
        qtop.addWidget(make_label("Один раз · обратный отсчёт", "caption"))
        qlay.addLayout(qtop)

        qcontrols = QHBoxLayout()
        qcontrols.setSpacing(8)
        self.quick_action = MenuSelect([("off", "Выключить"), ("on", "Включить")], "off")
        self.quick_action.setFixedHeight(38)
        self.quick_action.setMinimumWidth(135)
        self.quick_target = MenuSelect(
            [("both", "Обе вместе"), ("garland", "Гирлянда"), ("strip", "Лента")],
            self.controller.ui.get("selected", "both"),
        )
        self.quick_target.setFixedHeight(38)
        self.quick_target.setMinimumWidth(150)
        qcontrols.addWidget(self.quick_action)
        qcontrols.addWidget(self.quick_target)
        qcontrols.addSpacing(2)
        qcontrols.addWidget(make_label("через", "caption"))
        self.duration = Stepper(1, 720, 30)
        qcontrols.addWidget(self.duration)
        qcontrols.addWidget(make_label("мин", "caption"))
        qcontrols.addSpacing(4)
        for minutes in (15, 30, 60, 120):
            b = QPushButton(f"{minutes}м")
            b.setObjectName("tinyChip")
            b.setFixedHeight(30)
            b.setFixedWidth(44)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked=False, m=minutes: self.duration.setValue(m))
            qcontrols.addWidget(b)
        qcontrols.addStretch(1)
        self.start_btn = QPushButton("Запустить таймер")
        self.start_btn.setProperty("kind", "primary")
        self.start_btn.setIcon(QIcon(icons.pixmap("timer", "#042338", 17, 2.1)))
        self.start_btn.setIconSize(QSize(17, 17))
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self._start_quick_timer)
        qcontrols.addWidget(self.start_btn)
        qlay.addLayout(qcontrols)

        self.quick_active = QWidget()
        self.quick_active_layout = QVBoxLayout(self.quick_active)
        self.quick_active_layout.setContentsMargins(0, 0, 0, 0)
        self.quick_active_layout.setSpacing(8)
        self.quick_active.hide()
        qlay.addWidget(self.quick_active)
        root.addWidget(quick_card)

        # Расписание
        sched_top = QHBoxLayout()
        s_title_col = QVBoxLayout()
        s_title_col.setSpacing(2)
        s_ttl = QLabel("Правила по дням")
        s_ttl.setProperty("role", "cardTitle")
        s_sub = QLabel("Например: включать гирлянду в 19:00 по будням. Правила работают, пока приложение открыто или свёрнуто в трей.")
        s_sub.setProperty("role", "caption")
        s_sub.setWordWrap(True)
        s_title_col.addWidget(s_ttl)
        s_title_col.addWidget(s_sub)
        sched_top.addLayout(s_title_col, 1)
        self.add_btn = QPushButton("Добавить правило")
        self.add_btn.setProperty("kind", "primary")
        self.add_btn.setIcon(QIcon(icons.pixmap("plus", "#042338", 17, 2.3)))
        self.add_btn.setIconSize(QSize(17, 17))
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self._add_schedule)
        sched_top.addWidget(self.add_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(sched_top)

        self.schedule_host = QWidget()
        self.schedule_layout = QVBoxLayout(self.schedule_host)
        self.schedule_layout.setContentsMargins(0, 0, 0, 0)
        self.schedule_layout.setSpacing(9)
        root.addWidget(self.schedule_host)

        note_row = QHBoxLayout()
        note_row.setSpacing(8)
        shield_icon = QLabel()
        shield_icon.setPixmap(icons.pixmap("shield", MUTED_2, 16))
        note_row.addWidget(shield_icon)
        note = make_label(
            "Расписание хранится на этом компьютере. Если устройство не в сети, приложение попробует подключиться и выполнить действие.",
            "caption",
        )
        note.setWordWrap(True)
        note_row.addWidget(note, 1)
        root.addLayout(note_row)
        root.addStretch(1)

    # ------------------------------------------------------------------ timers
    def _start_quick_timer(self) -> None:
        try:
            self.controller.add_quick_timer(
                self.quick_target.value(), self.quick_action.value(), self.duration.value()
            )
        except ValueError as exc:
            self.controller.toast.emit(str(exc), "warning")

    def _add_schedule(self) -> None:
        dlg = ScheduleDialog(
            self.controller,
            default_target=self.controller.ui.get("selected", "both"),
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.controller.add_schedule(**dlg.values())
            except ValueError as exc:
                self.controller.toast.emit(str(exc), "error")

    def _edit_schedule(self, schedule: dict) -> None:
        dlg = ScheduleDialog(self.controller, schedule=schedule, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self.controller.update_schedule(schedule["id"], **dlg.values())
            except (ValueError, KeyError) as exc:
                self.controller.toast.emit(str(exc), "error")

    def _delete_schedule(self, schedule: dict) -> None:
        desc = f"{schedule.get('time')} · {scheduler.days_label(schedule.get('weekdays', []))} · {protocol.ROLE_NAMES.get(schedule.get('target', 'both'), '')}"
        dlg = ConfirmDialog(
            self,
            "Удалить правило?",
            f"Правило «{desc}» больше не будет запускаться. Это действие нельзя отменить.",
            "Удалить",
            danger=True,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.controller.delete_schedule(schedule["id"])

    # ------------------------------------------------------------------ active
    def _update_countdowns(self) -> None:
        now = time.time()
        for _tid, (label, due) in self._quick_rows.items():
            remaining = due - now
            label.setText("выполняется…" if remaining <= 0 else "через " + scheduler.format_clock(remaining))

    def _refresh_quick_active(self, timers: list[dict]) -> None:
        clear_layout(self.quick_active_layout)
        self._quick_rows = {}
        if not timers:
            self.quick_active.hide()
            return
        self.quick_active.show()
        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFixedHeight(1)
        self.quick_active_layout.addWidget(divider)
        self.quick_active_layout.addWidget(make_label("АКТИВНЫЕ ТАЙМЕРЫ", "section"))
        now = time.time()
        for q in sorted(timers, key=lambda x: x.get("due", 0)):
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 2, 0, 2)
            h.setSpacing(8)
            ic = QLabel()
            ic.setPixmap(icons.pixmap("clock-3", ACCENT, 17))
            h.addWidget(ic)
            act_txt = "Включение" if q.get("action") == "on" else "Выключение"
            badge = QLabel(act_txt)
            badge.setProperty("role", "badge")
            badge.setProperty("tone", "accent" if q.get("action") == "on" else "warn")
            h.addWidget(badge)
            tgt = QLabel(protocol.ROLE_NAMES.get(q.get("target", "both"), "—"))
            tgt.setStyleSheet("font-size: 12px; font-weight: 600; color: #C2D7E8;")
            h.addWidget(tgt)
            count = QLabel("")
            count.setObjectName("quickTimerRow")
            h.addWidget(count)
            h.addStretch(1)
            cancel = make_icon_button("x", "Отменить таймер", 16)
            cancel.clicked.connect(lambda checked=False, tid=q.get("id"): self.controller.cancel_quick_timer(tid))
            h.addWidget(cancel)
            self.quick_active_layout.addWidget(row)
            due = float(q.get("due", now))
            self._quick_rows[str(q.get("id"))] = (count, due)
        self._update_countdowns()

    # --------------------------------------------------------------- schedule UI
    def _schedule_signature(self) -> tuple:
        return tuple(
            (
                s.get("id"), s.get("time"), tuple(s.get("weekdays", [])), s.get("action"),
                s.get("target"), bool(s.get("enabled", True)), s.get("last_fired"),
            )
            for s in self.controller.data.get("schedules", [])
        )

    def _quick_signature(self) -> tuple:
        return tuple((q.get("id"), q.get("target"), q.get("action"), round(float(q.get("due", 0)), 3)) for q in self.controller.data.get("quick_timers", []))

    def _rebuild_schedules(self) -> None:
        clear_layout(self.schedule_layout)
        schedules = list(self.controller.data.get("schedules", []))
        if not schedules:
            self.schedule_layout.addWidget(self._empty_state())
            return
        now = datetime.now().astimezone()
        for s in sorted(schedules, key=lambda x: x.get("time", "00:00")):
            self.schedule_layout.addWidget(self._make_schedule_row(s, now))

    def _empty_state(self) -> QFrame:
        box = QFrame()
        box.setObjectName("emptyState")
        box.setMinimumHeight(175)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(24, 22, 24, 22)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("calendar-days" if "calendar-days" in icons.ICONS else "clock-3", MUTED_2, 32))
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(ic)
        t = QLabel("Расписание пока пустое")
        t.setObjectName("emptyTitle")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(t)
        text = QLabel("Добавьте правило — например, включать гирлянду в 19:00 по будням.")
        text.setObjectName("emptyText")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text.setWordWrap(True)
        lay.addWidget(text)
        b = QPushButton("Создать первое правило")
        b.setProperty("kind", "primary")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(self._add_schedule)
        lay.addSpacing(3)
        lay.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)
        return box

    def _make_schedule_row(self, s: dict, now: datetime) -> QFrame:
        sid = s.get("id", "")
        enabled = bool(s.get("enabled", True))
        frame = QFrame()
        frame.setObjectName("scheduleRow")
        frame.setProperty("enabled", enabled)
        h = QHBoxLayout(frame)
        h.setContentsMargins(16, 11, 10, 11)
        h.setSpacing(12)

        time_label = QLabel(s.get("time", "00:00"))
        time_label.setObjectName("scheduleTime")
        time_label.setFixedWidth(78)
        h.addWidget(time_label, 0, Qt.AlignmentFlag.AlignVCenter)

        col = QVBoxLayout()
        col.setSpacing(3)
        bits = QHBoxLayout()
        bits.setSpacing(5)
        act = QLabel("Включить" if s.get("action") == "on" else "Выключить")
        act.setProperty("role", "badge")
        act.setProperty("tone", "good" if s.get("action") == "on" else "warn")
        bits.addWidget(act)
        tgt = QLabel(protocol.ROLE_NAMES.get(s.get("target", "both"), "—"))
        tgt.setProperty("role", "badge")
        bits.addWidget(tgt)
        if not enabled:
            paused = QLabel("ПАУЗА")
            paused.setProperty("role", "badge")
            bits.addWidget(paused)
        bits.addStretch(1)
        col.addLayout(bits)
        days = QLabel(scheduler.days_label(s.get("weekdays", [])))
        days.setObjectName("scheduleDays")
        col.addWidget(days)
        nxt = scheduler.next_occurrence(s, now) if enabled else None
        next_label = QLabel("Следующий запуск: " + scheduler.format_next_run(nxt, now) if enabled else "Правило на паузе")
        next_label.setProperty("role", "caption")
        col.addWidget(next_label)
        h.addLayout(col, 1)

        sw = ToggleSwitch(enabled)
        sw.setChecked(enabled)
        sw.setAccessibleName("Правило включено")
        sw.toggled.connect(lambda checked, s_id=sid: self.controller.set_schedule_enabled(s_id, bool(checked)))
        h.addWidget(sw)
        edit = make_icon_button("pencil", "Изменить правило", 17)
        edit.clicked.connect(lambda checked=False, sch=s: self._edit_schedule(sch))
        h.addWidget(edit)
        delete = make_icon_button("trash", "Удалить правило", 17)
        delete.clicked.connect(lambda checked=False, sch=s: self._delete_schedule(sch))
        h.addWidget(delete)
        return frame

    def _refresh_next_runs(self) -> None:
        # Раз в 30 секунд обновляем «Сегодня/Завтра»; список маленький, пересборка дешёвая.
        self._schedule_sig = None
        self.refresh()

    # ----------------------------------------------------------------- refresh
    def refresh(self) -> None:
        c = self.controller
        qsig = self._quick_signature()
        if qsig != self._quick_sig:
            self._quick_sig = qsig
            self._refresh_quick_active(list(c.data.get("quick_timers", [])))
        else:
            self._update_countdowns()
        ssig = self._schedule_signature()
        if ssig != self._schedule_sig:
            self._schedule_sig = ssig
            self._rebuild_schedules()
