"""Ручная проверка реальных контроллеров через BLE-помощник Artisha Glow.

Запуск из корня проекта:
    python tools/hardware_probe.py
    python tools/hardware_probe.py --send-garland 7e07030106ffff00ef

Скрипт только ищет оба устройства, подключается и (по желанию) отправляет
указанные hex-кадры. Это инструмент разработчика, не часть обычного запуска.
"""

from __future__ import annotations

import argparse
import queue
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from artisha_glow import protocol
from artisha_glow.ble_bridge import SubprocessBleWorker


def wait_event(q: queue.Queue, predicate, timeout: float, verbose: bool = True):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            ev = q.get(timeout=0.2)
        except queue.Empty:
            continue
        if verbose and ev.get("type") not in ("scan_started", "tx"):
            print("  event:", ev.get("type"), {k: v for k, v in ev.items() if k in ("role", "name", "error", "detail", "returncode")})
        if predicate(ev):
            return ev
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send-garland", default="", help="hex-кадр(ы) для гирлянды, через ;")
    parser.add_argument("--send-strip", default="", help="hex-кадр(ы) для ленты, через ;")
    args = parser.parse_args()

    events: queue.Queue = queue.Queue()
    worker = SubprocessBleWorker(events)
    worker.start()
    ok = False
    try:
        worker.scan(manual=True)
        scan = wait_event(events, lambda e: e.get("type") == "scan_finished", 20)
        if scan is None:
            print("Сканирование не завершилось.")
            return 1
        devices = scan.get("devices", [])
        print("Найдено:", [(d["role"], d["name"], d["rssi"]) for d in devices])
        for d in devices:
            worker.connect(d["role"], d["address"], d.get("name", ""))
        connected = set()
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline and len(connected) < 2:
            try:
                ev = events.get(timeout=0.3)
            except queue.Empty:
                continue
            if ev.get("type") == "connected":
                connected.add(ev["role"])
                print("Подключено:", ev["role"], ev.get("model_id", ""))
            elif ev.get("type") == "connect_failed":
                print("Ошибка подключения:", ev["role"], ev.get("error"), ev.get("detail"))
        if len(connected) != 2:
            print("Не удалось подключить оба устройства:", connected)
            return 2
        ok = True
        for role, text in (("garland", args.send_garland), ("strip", args.send_strip)):
            for part in filter(None, (x.strip() for x in text.split(";"))):
                data = protocol.parse_hex(part)
                worker.send(role, "hardware_probe", [data])
                print("Отправлено", role, data.hex(" "))
        if args.send_garland or args.send_strip:
            time.sleep(1.5)
        print("Готово. Контроллеры отключаются.")
        return 0
    finally:
        worker.stop()
        print("Помощник остановлен." if ok else "Помощник остановлен (с ошибкой).")


if __name__ == "__main__":
    raise SystemExit(main())
