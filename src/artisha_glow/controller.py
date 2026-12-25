"""Центральный контроллер Artisha Glow.

Связывает BLE-воркер, сохранённое состояние, UI-сигналы и расписание.
Вся логика «какое устройство сейчас включено и что ему отправлено» — здесь.
"""

from __future__ import annotations

import queue
import time
import uuid
import os
from collections import deque
from datetime import datetime
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QColor

from . import catalog, protocol, scheduler
from .autostart import is_autostart_enabled, set_autostart
from .ble_backend import BleWorker, _friendly_error
from .ble_bridge import SubprocessBleWorker
from .store import Store, append_session_log

GRACE_SECONDS = 300
MAX_RECONNECT_ATTEMPTS = 2

QUICK_SCENES: list[dict[str, Any]] = [
    {"id": "sunset", "name": "Закат", "color": "#FF833D", "brightness": 70},
    {"id": "cinema", "name": "Кино", "color": "#FFB36B", "brightness": 22},
    {"id": "lavender", "name": "Лаванда", "color": "#A78BFA", "brightness": 55},
    {"id": "mint", "name": "Мята", "color": "#4DE3B0", "brightness": 50},
    {"id": "party", "name": "Пати", "color": "#FF4F8B", "brightness": 88},
    {"id": "night", "name": "Ночь", "color": "#FF5C6C", "brightness": 12},
]


_GENERIC_BASE = "-0000-1000-8000-00805f9b34fb"
DEMO_GATT_SERVICES: dict[str, list[dict[str, Any]]] = {
    protocol.ROLE_STRIP: [
        {"uuid": "00001800" + _GENERIC_BASE, "description": "Generic Access Profile", "characteristics": ["00002a00" + _GENERIC_BASE]},
        {
            "uuid": protocol.SERVICE_UUID,
            "description": "Vendor specific",
            "characteristics": [protocol.NOTIFY_UUID, protocol.WRITE_UUID],
        },
    ],
    protocol.ROLE_GARLAND: [
        {"uuid": "00001800" + _GENERIC_BASE, "description": "Generic Access Profile", "characteristics": ["00002a00" + _GENERIC_BASE, "00002a01" + _GENERIC_BASE]},
        {"uuid": "00001801" + _GENERIC_BASE, "description": "Generic Attribute Profile", "characteristics": ["00002a05" + _GENERIC_BASE]},
        {
            "uuid": protocol.SERVICE_UUID,
            "description": "Vendor specific",
            "characteristics": [protocol.WRITE_UUID, protocol.NOTIFY_UUID],
        },
    ],
}


def _normalize_color(color: str | QColor) -> str:
    if isinstance(color, QColor):
        if not color.isValid():
            raise ValueError("Некорректный цвет")
        return color.name().upper()
    s = str(color).strip()
    if len(s) == 4 and s.startswith("#"):
        s = "#" + "".join(ch * 2 for ch in s[1:])
    if len(s) == 7 and s.startswith("#"):
        try:
            int(s[1:], 16)
        except ValueError:
            pass
        else:
            return s.upper()
    qc = QColor(s)
    if qc.isValid():
        return qc.name().upper()
    raise ValueError(f"Некорректный цвет: {color}")


class GlowController(QObject):
    state_changed = Signal()
    scan_changed = Signal()
    log_added = Signal(str, str)
    log_cleared = Signal()
    toast = Signal(str, str)

    def __init__(self, store: Store, *, demo: bool = False, worker: BleWorker | None = None, parent: QObject | None = None):
        super().__init__(parent)
        self.store = store
        self.data = store.data
        self.demo = demo
        self.events: queue.Queue = queue.Queue()
        self._worker = None if demo else (worker if worker is not None else SubprocessBleWorker(self.events))
        self._worker_started = False
        self._closing = False

        self.connected: dict[str, bool] = {r: bool(demo) for r in protocol.ROLES}
        self.connecting: dict[str, bool] = {r: False for r in protocol.ROLES}
        self.errors: dict[str, str] = {r: "" for r in protocol.ROLES}
        self.gatt_services: dict[str, list[dict[str, Any]]] = {r: [] for r in protocol.ROLES}
        if demo:
            self.gatt_services = {r: list(v) for r, v in DEMO_GATT_SERVICES.items()}

        self.scanning = False
        self.scan_results: list[dict[str, Any]] = []
        self.scan_error = ""
        self._scan_auto_roles: set[str] = set()
        self._fallback_scan_roles: set[str] = set()

        self._pending_power: dict[str, bool] = {}
        self._reconnect_attempts: dict[str, int] = {r: 0 for r in protocol.ROLES}
        self.logs: deque[tuple[str, str]] = deque(maxlen=800)

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(60)
        self._poll_timer.timeout.connect(self._drain_events)
        self._poll_timer.start()

        self._schedule_timer = QTimer(self)
        self._schedule_timer.setInterval(1000)
        self._schedule_timer.timeout.connect(self._on_schedule_tick)
        self._schedule_timer.start()

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(280)
        self._save_timer.timeout.connect(self.flush_save)

    # ------------------------------------------------------------------ утилиты
    @property
    def settings(self) -> dict[str, Any]:
        return self.data["settings"]

    @property
    def ui(self) -> dict[str, Any]:
        return self.data["ui"]

    def _append_log(self, level: str, message: str) -> None:
        prefixes = {"success": "✓ ", "warning": "! ", "error": "✕ ", "tx": "→ ", "info": "", "debug": ""}
        stamp = time.strftime("%H:%M:%S")
        line = f"{stamp}  {prefixes.get(level, '')}{message}"
        self._debug(f"append_log level={level} text={message[:300]!r}")
        self.logs.append((level, line))
        try:
            full_stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            append_session_log(f"{full_stamp}  {prefixes.get(level, '')}{message}", self.store.path.parent)
        except Exception:
            pass
        self.log_added.emit(level, line)

    @staticmethod
    def _debug(message: str) -> None:
        path = os.environ.get("ARTISHA_GLOW_DEBUG_FILE")
        if not path:
            return
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(time.strftime("%H:%M:%S ") + "CTRL " + message + "\n")
        except Exception:
            pass

    def clear_logs(self) -> None:
        self.logs.clear()
        self.log_cleared.emit()

    def logs_text(self) -> str:
        return "\n".join(line for _, line in self.logs)

    def request_save(self) -> None:
        if self.store.autosave and not self._save_timer.isActive():
            self._debug(f"request_save autosave={self.store.autosave} timer_active={self._save_timer.isActive()}")
            self._save_timer.start()

    def flush_save(self) -> None:
        if self._save_timer.isActive():
            self._save_timer.stop()
        try:
            self.store.save()
            self._debug(f"flush_save OK path={self.store.path}")
        except OSError as exc:
            self._debug(f"flush_save EXC {exc!r}")
            self._append_log("error", f"Не удалось сохранить настройки: {exc}")

    def _start_worker_if_needed(self) -> bool:
        if self.demo:
            return False
        if self._worker is None:
            self._worker = BleWorker(self.events)
        if not self._worker_started:
            try:
                self._worker.start()
                self._worker_started = True
            except Exception as exc:
                self._append_log("error", f"Не удалось запустить Bluetooth: {exc}")
                self.toast.emit("Bluetooth-движок не запустился. Перезапустите приложение.", "error")
                return False
        return True

    # -------------------------------------------------------------- жизненный цикл
    def startup(self) -> None:
        self._start_worker_if_needed()
        if self.demo:
            self._append_log("info", "Демо-режим: реальный Bluetooth не используется.")
            return
        try:
            self.settings["autostart"] = bool(is_autostart_enabled())
        except Exception:
            pass
        self._append_log("info", "Artisha Glow запущен.")
        self._append_log("info", f"Папка данных: {self.store.path.parent}")
        if self.settings.get("auto_connect", True):
            self.scan_and_connect(protocol.ROLES, manual=False)

    def shutdown(self) -> None:
        if self._closing:
            return
        self._closing = True
        self.flush_save()
        self._poll_timer.stop()
        self._schedule_timer.stop()
        if self._worker is not None and self._worker_started:
            try:
                self._worker.stop()
            except Exception:
                pass
            self._worker_started = False

    # ---------------------------------------------------------------- навигация
    def set_selected(self, target: str) -> None:
        if target not in (protocol.ROLE_STRIP, protocol.ROLE_GARLAND, protocol.ROLE_BOTH):
            return
        if self.ui.get("selected") == target:
            return
        self.ui["selected"] = target
        if target in protocol.ROLES:
            self.ui["effects_target"] = target
        self.request_save()
        self.state_changed.emit()

    def set_page(self, page: str) -> None:
        if page not in ("control", "effects", "schedule", "sensors", "settings") or self.ui.get("page") == page:
            return
        self.ui["page"] = page
        self.request_save()

    def set_effects_target(self, role: str) -> None:
        if role not in protocol.ROLES or self.ui.get("effects_target") == role:
            return
        self.ui["effects_target"] = role
        self.request_save()
        self.state_changed.emit()

    def set_window_size(self, width: int, height: int) -> None:
        self.ui["window"] = {"width": max(1180, int(width)), "height": max(760, int(height))}
        self.request_save()

    # ---------------------------------------------------------------------- скан
    def _begin_scan(self, auto_roles: set[str] | None, manual: bool) -> None:
        if self.demo:
            return
        if not self._start_worker_if_needed():
            return
        if self.scanning:
            if auto_roles:
                self._scan_auto_roles |= set(auto_roles)
            return
        self.scanning = True
        self.scan_results = []
        self.scan_error = ""
        self._scan_auto_roles = set(auto_roles or set())
        self.scan_changed.emit()
        self.state_changed.emit()
        self._append_log("info", "Поиск Bluetooth-устройств…")
        self._worker.scan(manual=manual)

    def start_scan(self) -> None:
        """Ручной поиск для диалога: результаты не подключаются автоматически."""
        self._begin_scan(set(), manual=True)

    def scan_and_connect(self, roles: tuple[str, ...] | list[str] = protocol.ROLES, manual: bool = True) -> None:
        """Найти устройства и автоматически подключить выбранные роли."""
        wanted = {r for r in roles if r in protocol.ROLES}
        if not wanted:
            return
        self._begin_scan(wanted, manual=manual)

    # --------------------------------------------------------------- соединение
    def connect_role(self, role: str, address: str | None = None, name_hint: str = "") -> None:
        if role not in protocol.ROLES:
            return
        if self.demo:
            self.connected[role] = True
            self.state_changed.emit()
            return
        if self.connected[role] or self.connecting[role]:
            return
        dev = self.data["devices"][role]
        if not address:
            address = dev.get("address") or ""
            name_hint = name_hint or dev.get("ble_name") or ""
        if not address:
            self.scan_and_connect((role,), manual=True)
            return
        if not self._start_worker_if_needed():
            return
        self.connecting[role] = True
        self.errors[role] = ""
        dev["address"] = address
        if name_hint:
            dev["ble_name"] = name_hint
        self._append_log("info", f"Подключаю {protocol.ROLE_NAMES[role].lower()}" + (f" · {name_hint}" if name_hint else ""))
        assert self._worker is not None
        self._worker.connect(role, address, name_hint)
        self.request_save()
        self.state_changed.emit()

    def connect_target(self, target: str) -> None:
        if self.demo:
            return
        missing = [r for r in protocol.split_target(target) if not self.connected[r] and not self.connecting[r]]
        need_scan: list[str] = []
        for role in missing:
            dev = self.data["devices"][role]
            if dev.get("address"):
                self._fallback_scan_roles.add(role)
                self.connect_role(role, dev["address"], dev.get("ble_name") or "")
            else:
                need_scan.append(role)
        if need_scan:
            self.scan_and_connect(tuple(need_scan), manual=True)

    def disconnect_role(self, role: str) -> None:
        self._fallback_scan_roles.discard(role)
        self._reconnect_attempts[role] = 0
        self._pending_power.pop(role, None)
        if self.demo:
            self.connected[role] = False
            self.state_changed.emit()
            return
        self.connecting[role] = False
        if self._worker is not None and self._worker_started:
            self._worker.disconnect(role)
        self._append_log("info", f"Отключаю {protocol.ROLE_NAMES[role].lower()}")
        self.state_changed.emit()

    def _schedule_reconnect(self, role: str) -> None:
        if self.demo or self._closing or not self.settings.get("auto_connect", True):
            return
        if self._reconnect_attempts[role] >= MAX_RECONNECT_ATTEMPTS:
            return
        self._reconnect_attempts[role] += 1
        attempt = self._reconnect_attempts[role]
        self._append_log("info", f"Повторное подключение {protocol.ROLE_NAMES[role].lower()} · попытка {attempt}")
        QTimer.singleShot(2600, lambda r=role, a=attempt: self._reconnect_now(r, a))

    def _reconnect_now(self, role: str, attempt: int) -> None:
        if self._closing or self.connected[role] or self.connecting[role]:
            return
        if self._reconnect_attempts[role] != attempt:
            return
        dev = self.data["devices"][role]
        address = dev.get("address") or ""
        if address:
            self.connect_role(role, address, dev.get("ble_name") or "")
        else:
            self.scan_and_connect((role,), manual=False)

    # ---------------------------------------------------------- очередь событий
    def _drain_events(self) -> None:
        changed = False
        scan_flag = False
        while True:
            try:
                ev = self.events.get_nowait()
            except queue.Empty:
                break
            etype = ev.get("type")
            if etype == "scan_started":
                self.scanning = True
                scan_flag = True
            elif etype == "scan_finished":
                self.scanning = False
                self.scan_results = list(ev.get("devices") or [])
                self.scan_error = ev.get("error") or ""
                scan_flag = True
                changed = True
                if self.scan_error:
                    self._append_log("error", f"Поиск не удался: {self.scan_error}")
                    self.toast.emit(self.scan_error, "error")
                self._handle_scan_results()
            elif etype == "scan_failed":
                self.scan_error = ev.get("error") or ""
                scan_flag = True
                changed = True
            elif etype == "connecting":
                role = ev.get("role")
                if role in protocol.ROLES:
                    self.connecting[role] = True
                    self.errors[role] = ""
                    changed = True
            elif etype == "connected":
                self._on_connected(ev)
                changed = True
            elif etype == "connect_failed":
                self._on_connect_failed(ev)
                changed = True
            elif etype == "disconnected":
                self._on_disconnected(ev)
                changed = True
            elif etype == "tx":
                self._log_tx(ev)
            elif etype == "link_failed":
                self._append_log("warning", f"{protocol.ROLE_NAMES.get(ev.get('role'), 'Устройство')}: {ev.get('error', 'сбой записи')}")
            elif etype == "notice":
                self._append_log("warning", str(ev.get("message") or ""))
            elif etype == "log":
                self._append_log(str(ev.get("level") or "info"), str(ev.get("message") or ""))
            elif etype == "helper_error":
                self._append_log("error", "Bluetooth-помощник: " + str(ev.get("error") or "ошибка"))
            elif etype == "worker_stopped":
                for role in protocol.ROLES:
                    self.connected[role] = False
                    self.connecting[role] = False
                self.scanning = False
                self._scan_auto_roles.clear()
                self._pending_power.clear()
                self._worker_started = False
                if not self._closing:
                    self._append_log("error", str(ev.get("error") or "Bluetooth-помощник неожиданно завершился."))
                    self.toast.emit("Bluetooth-помощник остановился. Нажмите «Подключить», чтобы перезапустить.", "error")
                changed = True
                scan_flag = True
        if scan_flag:
            self.scan_changed.emit()
        if changed:
            self.state_changed.emit()

    def _handle_scan_results(self) -> None:
        roles = set(self._scan_auto_roles)
        self._scan_auto_roles.clear()
        if roles:
            missing: list[str] = []
            for role in protocol.ROLES:
                if role not in roles or self.connected[role] or self.connecting[role]:
                    continue
                candidates = [d for d in self.scan_results if d.get("role") == role]
                if not candidates:
                    missing.append(role)
                    continue
                saved = self.data["devices"][role].get("address") or ""
                chosen = next((d for d in candidates if d.get("address") == saved), None)
                if chosen is None:
                    chosen = max(candidates, key=lambda d: d.get("rssi") if d.get("rssi") is not None else -999)
                self.connect_role(role, chosen["address"], chosen.get("name") or "")
            if missing and not self.scan_error:
                self._append_log("warning", "Не найдено: " + ", ".join(protocol.ROLE_NAMES[r].lower() for r in missing))
                self.toast.emit(
                    "Не найдено: " + ", ".join(protocol.ROLE_NAMES[r] for r in missing) + ". Проверьте, что устройства включены и не заняты телефоном.",
                    "warning",
                )

    def _on_connected(self, ev: dict[str, Any]) -> None:
        role = ev.get("role")
        if role not in protocol.ROLES:
            return
        self.connected[role] = True
        self.connecting[role] = False
        self.errors[role] = ""
        self._fallback_scan_roles.discard(role)
        self._reconnect_attempts[role] = 0
        dev = self.data["devices"][role]
        if ev.get("address"):
            dev["address"] = str(ev["address"])
        if ev.get("name"):
            dev["ble_name"] = str(ev["name"])
        if ev.get("model_id"):
            dev["model_id"] = str(ev["model_id"])
        if ev.get("services") is not None:
            self.gatt_services[role] = list(ev.get("services") or [])
        suffix = f" · {ev.get('model_id')}" if ev.get("model_id") else ""
        self._append_log("success", f"{protocol.ROLE_NAMES[role]} подключена{suffix}")
        if role in self._pending_power:
            should_on = self._pending_power.pop(role)
            self._apply_power_role(role, should_on)
            self._append_log("info", f"Выполняю отложенный таймер: {protocol.ROLE_NAMES[role].lower()} — {'вкл' if should_on else 'выкл'}")
        self.request_save()

    def _on_connect_failed(self, ev: dict[str, Any]) -> None:
        role = ev.get("role")
        if role not in protocol.ROLES:
            return
        self.connecting[role] = False
        self.errors[role] = str(ev.get("error") or "Не удалось подключиться")
        self._append_log("error", f"{protocol.ROLE_NAMES[role]}: {self.errors[role]}")
        self.toast.emit(f"{protocol.ROLE_NAMES[role]}: {self.errors[role]}", "error")
        if role in self._pending_power:
            self._pending_power.pop(role, None)
            self._append_log("warning", f"Таймер для {protocol.ROLE_NAMES[role].lower()} не выполнен: нет соединения")
        if role in self._fallback_scan_roles:
            self._fallback_scan_roles.discard(role)
            self._append_log("info", "Пробую найти устройство заново…")
            self.scan_and_connect((role,), manual=False)
        elif 0 < self._reconnect_attempts[role] < MAX_RECONNECT_ATTEMPTS:
            self._schedule_reconnect(role)

    def _on_disconnected(self, ev: dict[str, Any]) -> None:
        role = ev.get("role")
        if role not in protocol.ROLES:
            return
        was_connected = self.connected[role]
        self.connected[role] = False
        self.connecting[role] = False
        unexpected = bool(ev.get("unexpected"))
        if unexpected:
            self._append_log("warning", f"Связь с {protocol.ROLE_NAMES[role].lower()} потеряна")
            if was_connected and not self._closing and self.settings.get("auto_connect", True):
                self.toast.emit(f"Связь с {protocol.ROLE_NAMES[role].lower()} потеряна — переподключаюсь…", "warning")
                self._reconnect_attempts[role] = 0
                self._schedule_reconnect(role)
        else:
            self._append_log("info", f"{protocol.ROLE_NAMES[role]} отключена")

    def _log_tx(self, ev: dict[str, Any]) -> None:
        role = ev.get("role")
        name = protocol.ROLE_NAMES.get(role, role or "?")
        frames = ev.get("frames") or []
        label = ev.get("label") or "Команда"
        hex_text = " | ".join(frames)
        self._append_log("tx", f"TX · {name} · {label}: {hex_text}")

    # ----------------------------------------------------------------- питание
    def _apply_power_role(self, role: str, on: bool) -> bool:
        if not self.connected[role]:
            return False
        ctrl = self.data["controls"][role]
        ctrl["power"] = bool(on)
        if not self.demo and self._worker is not None and self._worker_started:
            self._worker.send(
                role,
                "Питание · вкл" if on else "Питание · выкл",
                [protocol.power_frame(on)],
                clear_live=not on,
            )
        self.request_save()
        return True

    def set_power(self, target: str, on: bool) -> None:
        roles = [r for r in protocol.split_target(target) if self.connected[r]]
        if not roles:
            self.toast.emit("Нет подключения. Сначала подключите устройство.", "warning")
            return
        for role in roles:
            self._apply_power_role(role, bool(on))
        self.state_changed.emit()

    def toggle_power(self, target: str) -> None:
        roles = [r for r in protocol.split_target(target) if self.connected[r]]
        if not roles:
            self.toast.emit("Нет подключения. Сначала подключите устройство.", "warning")
            return
        all_on = all(self.data["controls"][r].get("power") for r in roles)
        self.set_power(target, not all_on)

    def _waiting_targets(self, target: str) -> list[str]:
        return [r for r in protocol.split_target(target) if not self.connected[r]]

    # ------------------------------------------------------------------- цвет
    def set_color(self, target: str, color: str | QColor) -> None:
        try:
            hex_color = _normalize_color(color)
        except ValueError:
            return
        qc = QColor(hex_color)
        r, g, b = qc.red(), qc.green(), qc.blue()
        roles = [role for role in protocol.split_target(target) if self.connected[role]]
        if not roles:
            return
        for role in roles:
            ctrl = self.data["controls"][role]
            ctrl["color"] = hex_color
            ctrl["active_effect"] = None
            if not ctrl.get("power") and not self.demo:
                ctrl["power"] = True
                if self._worker is not None and self._worker_started:
                    self._worker.send(role, "Питание · вкл", [protocol.power_frame(True)])
            elif self.demo:
                ctrl["power"] = True
            if not self.demo and self._worker is not None and self._worker_started:
                self._worker.send_live(role, "color", f"Цвет {hex_color}", [protocol.color_frame(r, g, b)])
        self.request_save()
        self.state_changed.emit()

    # ---------------------------------------------------------------- яркость
    def set_brightness(self, target: str, value: int) -> None:
        value = max(0, min(protocol.BOOST_MAX, int(value)))
        roles = [role for role in protocol.split_target(target) if self.connected[role]]
        if not roles:
            return
        dialect = self.settings.get("brightness_dialect", "auto")
        for role in roles:
            ctrl = self.data["controls"][role]
            if role == protocol.ROLE_STRIP:
                level = min(protocol.BRIGHTNESS_MAX, value)
                ctrl["brightness"] = level
            else:
                if value > protocol.BRIGHTNESS_MAX:
                    ctrl["boost"] = True
                ctrl["brightness"] = value if ctrl.get("boost") else min(protocol.BRIGHTNESS_MAX, value)
                level = int(ctrl["brightness"])
            if not self.demo and self._worker is not None and self._worker_started:
                frames = protocol.brightness_frames(role, level, dialect)
                self._worker.send_live(role, "brightness", f"Яркость {level}" + (" · BOOST" if level > 100 else ""), frames)
        self.request_save()
        self.state_changed.emit()

    def set_boost(self, target: str, enabled: bool) -> None:
        if protocol.ROLE_GARLAND not in protocol.split_target(target):
            return
        if not self.connected[protocol.ROLE_GARLAND]:
            self.toast.emit("Гирлянда не в сети — Boost сейчас недоступен.", "warning")
            self.state_changed.emit()
            return
        ctrl = self.data["controls"][protocol.ROLE_GARLAND]
        if enabled:
            ctrl["boost"] = True
            if int(ctrl.get("brightness", 0)) <= protocol.BRIGHTNESS_MAX:
                ctrl["brightness"] = protocol.DEFAULT_BOOST_LEVEL
        else:
            ctrl["boost"] = False
            ctrl["brightness"] = min(protocol.BRIGHTNESS_MAX, int(ctrl.get("brightness", 0)))
        level = int(ctrl["brightness"])
        if not self.demo and self._worker is not None and self._worker_started:
            frames = protocol.brightness_frames(
                protocol.ROLE_GARLAND, level, self.settings.get("brightness_dialect", "auto")
            )
            self._worker.send_live(
                protocol.ROLE_GARLAND, "brightness", f"Яркость {level}" + (" · BOOST" if enabled else ""), frames
            )
        if enabled:
            self._append_log("warning", f"Boost включён: гирлянда получает яркость {level} (экспериментально, выше 100).")
        else:
            self._append_log("info", f"Boost выключен: яркость гирлянды {level}.")
        self.request_save()
        self.state_changed.emit()

    def set_speed(self, role: str, value: int) -> None:
        if role not in protocol.ROLES or not self.connected[role]:
            return
        level = max(0, min(100, int(value)))
        self.data["controls"][role]["speed"] = level
        if not self.demo and self._worker is not None and self._worker_started:
            self._worker.send_live(role, "speed", f"Скорость {level}", [protocol.speed_frame(level)])
        self.request_save()
        self.state_changed.emit()

    def set_mic_sensitivity(self, role: str, value: int) -> None:
        if role != protocol.ROLE_GARLAND or not self.connected[role]:
            return
        level = max(0, min(100, int(value)))
        self.data["controls"][role]["mic_sensitivity"] = level
        if not self.demo and self._worker is not None and self._worker_started:
            self._worker.send_live(role, "mic_sensitivity", f"Чувствительность микрофона {level}", [protocol.mic_sensitivity_frame(level)])
        self.request_save()
        self.state_changed.emit()

    # ----------------------------------------------------------------- эффекты
    def choose_effect(self, role: str, kind: str, effect_id: int) -> None:
        if role not in protocol.ROLES or not self.connected[role]:
            self.toast.emit("Устройство не в сети — эффект не отправлен.", "warning")
            return
        if kind == "pattern" and role != protocol.ROLE_GARLAND:
            return
        if kind == "mic" and role != protocol.ROLE_GARLAND:
            return
        info = catalog.effect_by_key(f"{kind}:{int(effect_id)}")
        name = info.name if info else f"{kind} {effect_id}"
        ctrl = self.data["controls"][role]
        if not ctrl.get("power") and not self.demo:
            ctrl["power"] = True
            if self._worker is not None and self._worker_started:
                self._worker.send(role, "Питание · вкл", [protocol.power_frame(True)])
        elif self.demo:
            ctrl["power"] = True
        ctrl["active_effect"] = f"{kind}:{int(effect_id)}"
        if not self.demo and self._worker is not None and self._worker_started:
            frames = protocol.effect_frames(role, kind, int(effect_id), int(ctrl.get("speed", 50)))
            self._worker.send(role, f"Эффект · {name}", frames, clear_keys=("color", "speed"))
        self._remember_recent(role, f"{kind}:{int(effect_id)}")
        self.request_save()
        self.state_changed.emit()

    def _remember_recent(self, role: str, key: str) -> None:
        recents: list[str] = self.data["recents"].setdefault(role, [])
        if key in recents:
            recents.remove(key)
        recents.insert(0, key)
        del recents[10:]

    def toggle_favorite(self, role: str, key: str) -> None:
        favs: list[str] = self.data["favorites"].setdefault(role, [])
        if key in favs:
            favs.remove(key)
        else:
            favs.append(key)
        self.request_save()
        self.state_changed.emit()

    # ------------------------------------------------------------------ сцены
    def apply_scene(self, scene_id: str, target: str) -> None:
        scene = next((s for s in QUICK_SCENES if s["id"] == scene_id), None)
        if scene is None:
            return
        roles = [r for r in protocol.split_target(target) if self.connected[r]]
        if not roles:
            self.toast.emit("Нет подключения. Сначала подключите устройство.", "warning")
            return
        hex_color = scene["color"]
        qc = QColor(hex_color)
        for role in roles:
            ctrl = self.data["controls"][role]
            if not ctrl.get("power") and not self.demo:
                ctrl["power"] = True
                if self._worker is not None and self._worker_started:
                    self._worker.send(role, "Питание · вкл", [protocol.power_frame(True)])
            elif self.demo:
                ctrl["power"] = True
            ctrl["color"] = hex_color
            ctrl["active_effect"] = None
            level = min(protocol.BRIGHTNESS_MAX, int(scene["brightness"]))
            ctrl["brightness"] = level
            if role == protocol.ROLE_GARLAND:
                ctrl["boost"] = False
            if not self.demo and self._worker is not None and self._worker_started:
                frames = protocol.brightness_frames(role, level, self.settings.get("brightness_dialect", "auto"))
                self._worker.send_live(role, "brightness", f"Яркость {level}", frames)
                self._worker.send_live(role, "color", f"Цвет {hex_color}", [protocol.color_frame(qc.red(), qc.green(), qc.blue())])
        self._append_log("info", f"Сцена «{scene['name']}» → {protocol.ROLE_NAMES.get(target, target)}")
        self.request_save()
        self.state_changed.emit()

    # ---------------------------------------------------------- инженерная консоль
    def send_raw(self, role: str, data: bytes) -> bool:
        if role not in protocol.ROLES or not self.connected[role]:
            self.toast.emit("Устройство не в сети — команда не отправлена.", "warning")
            return False
        if not data or len(data) > 512:
            self.toast.emit("Некорректная длина команды.", "warning")
            return False
        if not self.demo and self._worker is not None and self._worker_started:
            self._worker.send(role, "Raw HEX", [bytes(data)])
        else:
            self._append_log("tx", f"TX · {protocol.ROLE_NAMES[role]} · Raw HEX: {protocol.hex_bytes(data)}")
        return True

    # --------------------------------------------------------------- настройки
    def set_setting(self, key: str, value: Any) -> None:
        if key == "auto_connect":
            self.settings["auto_connect"] = bool(value)
        elif key == "minimize_to_tray":
            self.settings["minimize_to_tray"] = bool(value)
        elif key == "brightness_dialect":
            if value not in protocol.BRIGHTNESS_DIALECTS:
                return
            self.settings["brightness_dialect"] = value
            self._append_log("info", f"Диалект яркости гирлянды: {protocol.BRIGHTNESS_DIALECTS[value]}")
        else:
            return
        self.request_save()
        self.state_changed.emit()

    def set_autostart(self, enabled: bool) -> bool:
        try:
            set_autostart(bool(enabled), minimized=True)
            self.settings["autostart"] = bool(enabled)
            self._append_log("info", "Автозапуск при входе в Windows " + ("включён." if enabled else "выключен."))
            self.request_save()
            self.state_changed.emit()
            return True
        except Exception as exc:
            self._append_log("error", f"Автозапуск: {exc}")
            self.toast.emit(f"Не удалось изменить автозапуск: {exc}", "error")
            self.state_changed.emit()
            return False

    # -------------------------------------------------------------- расписание
    def add_schedule(self, time_str: str, weekdays: list[int], action: str, target: str) -> str:
        hh, mm = scheduler.parse_hhmm(time_str)
        days = scheduler.normalize_days(weekdays)
        if not days:
            raise ValueError("Выберите хотя бы один день недели")
        if action not in ("on", "off"):
            raise ValueError("Действие должно быть on или off")
        if target not in (protocol.ROLE_STRIP, protocol.ROLE_GARLAND, protocol.ROLE_BOTH):
            raise ValueError("Неизвестная цель расписания")
        sid = uuid.uuid4().hex[:8]
        self.data["schedules"].append(
            {
                "id": sid,
                "time": f"{hh:02d}:{mm:02d}",
                "weekdays": days,
                "action": action,
                "target": target,
                "enabled": True,
                "last_fired": None,
                "created": int(time.time()),
            }
        )
        self._append_log("info", f"Расписание добавлено: {hh:02d}:{mm:02d}, {scheduler.days_label(days)} · {self._action_label(action, target)}")
        self.toast.emit(f"Правило добавлено: {hh:02d}:{mm:02d} · {scheduler.days_label(days)}.", "success")
        self.request_save()
        self.state_changed.emit()
        return sid

    def update_schedule(self, sid: str, time_str: str, weekdays: list[int], action: str, target: str) -> None:
        hh, mm = scheduler.parse_hhmm(time_str)
        days = scheduler.normalize_days(weekdays)
        if not days:
            raise ValueError("Выберите хотя бы один день недели")
        if action not in ("on", "off"):
            raise ValueError("Действие должно быть on или off")
        if target not in (protocol.ROLE_STRIP, protocol.ROLE_GARLAND, protocol.ROLE_BOTH):
            raise ValueError("Неизвестная цель расписания")
        for s in self.data["schedules"]:
            if s.get("id") == sid:
                s.update({"time": f"{hh:02d}:{mm:02d}", "weekdays": days, "action": action, "target": target, "last_fired": None})
                self.request_save()
                self.state_changed.emit()
                return
        raise KeyError("Расписание не найдено")

    def delete_schedule(self, sid: str) -> None:
        before = len(self.data["schedules"])
        self.data["schedules"] = [s for s in self.data["schedules"] if s.get("id") != sid]
        if len(self.data["schedules"]) != before:
            self._append_log("info", "Правило расписания удалено.")
            self.request_save()
            self.state_changed.emit()

    def set_schedule_enabled(self, sid: str, enabled: bool) -> None:
        for s in self.data["schedules"]:
            if s.get("id") == sid:
                s["enabled"] = bool(enabled)
                self.request_save()
                self.state_changed.emit()
                return

    def add_quick_timer(self, target: str, action: str, minutes: float, *, seconds: float | None = None) -> str:
        if target not in (protocol.ROLE_STRIP, protocol.ROLE_GARLAND, protocol.ROLE_BOTH):
            raise ValueError("Неизвестная цель таймера")
        if action not in ("on", "off"):
            raise ValueError("Действие должно быть on или off")
        dur = float(seconds) if seconds is not None else float(minutes) * 60.0
        if dur <= 0:
            raise ValueError("Длительность должна быть больше нуля")
        tid = uuid.uuid4().hex[:8]
        due = time.time() + dur
        self.data["quick_timers"].append(
            {"id": tid, "target": target, "action": action, "due": due, "minutes": round(dur / 60.0, 2), "created": time.time()}
        )
        self._append_log("info", f"Таймер: {self._action_label(action, target)} через {scheduler.format_countdown(dur)}")
        self.toast.emit(f"Таймер запущен: {self._action_label(action, target).lower()} через {scheduler.format_countdown(dur)}.", "success")
        self.request_save()
        self.state_changed.emit()
        return tid

    def cancel_quick_timer(self, tid: str) -> None:
        before = len(self.data["quick_timers"])
        self.data["quick_timers"] = [q for q in self.data["quick_timers"] if q.get("id") != tid]
        if len(self.data["quick_timers"]) != before:
            self.request_save()
            self.state_changed.emit()

    @staticmethod
    def _action_label(action: str, target: str) -> str:
        verb = "Включить" if action == "on" else "Выключить"
        return f"{verb} · {protocol.ROLE_NAMES.get(target, target)}"

    @staticmethod
    def _target_accusative(target: str) -> str:
        return {protocol.ROLE_STRIP: "ленту", protocol.ROLE_GARLAND: "гирлянду", protocol.ROLE_BOTH: "оба устройства"}.get(target, target)

    def _on_schedule_tick(self) -> None:
        if self._closing:
            return
        self.evaluate_schedules(datetime.now().astimezone(), time.time())

    def evaluate_schedules(self, now_dt: datetime, now_epoch: float) -> list[dict[str, str]]:
        """Проверить расписание и быстрые таймеры. Возвращает сработавшие действия."""
        fired: list[dict[str, str]] = []
        dirty = False
        for s in list(self.data.get("schedules", [])):
            if not s.get("enabled", True):
                continue
            occ = scheduler.latest_due_occurrence(s, now_dt, GRACE_SECONDS)
            if occ is None:
                continue
            key = scheduler.occurrence_key(occ)
            if s.get("last_fired") == key:
                continue
            s["last_fired"] = key
            fired.append({"target": s["target"], "action": s["action"], "source": "schedule", "id": s.get("id", "")})
            dirty = True
        remaining: list[dict[str, Any]] = []
        for q in list(self.data.get("quick_timers", [])):
            try:
                due = float(q.get("due", 0))
            except (TypeError, ValueError):
                continue
            if now_epoch >= due:
                fired.append({"target": q.get("target", "both"), "action": q.get("action", "off"), "source": "quick", "id": q.get("id", "")})
                dirty = True
            else:
                remaining.append(q)
        self.data["quick_timers"] = remaining
        for item in fired:
            self._fire_scheduled(item["target"], item["action"], item["source"])
        if dirty:
            self.request_save()
            self.state_changed.emit()
        return fired

    def _fire_scheduled(self, target: str, action: str, source: str = "schedule") -> None:
        on = action == "on"
        verb = "включаю" if on else "выключаю"
        acc = self._target_accusative(target)
        self._append_log("info", f"Таймер сработал: {verb} {acc}.")
        applied: list[str] = []
        offline: list[str] = []
        for role in protocol.split_target(target):
            if self.connected[role]:
                self._apply_power_role(role, on)
                applied.append(role)
            else:
                self._pending_power[role] = on
                offline.append(role)
        if applied:
            self.toast.emit(f"Таймер: {verb} {acc}.", "success")
        for role in offline:
            self._append_log("warning", f"{protocol.ROLE_NAMES[role]} не в сети — пробую подключиться для таймера…")
            dev = self.data["devices"][role]
            if dev.get("address"):
                self.connect_role(role, dev["address"], dev.get("ble_name") or "")
            else:
                self.scan_and_connect((role,), manual=False)
        if offline and not applied:
            self.toast.emit(f"Таймер: подключаюсь, чтобы {verb} {acc}…", "info")
        self.request_save()
        self.state_changed.emit()
