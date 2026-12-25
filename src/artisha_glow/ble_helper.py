"""Bluetooth-помощник Artisha Glow: отдельный процесс без Qt.

Запускается тем же приложением с флагом --ble-helper. Читает JSON-команды
из stdin, пишет JSON-события в stdout. Внутри — обычный BleWorker из
ble_backend.py, работающий в фоновом asyncio-потоке.
"""

from __future__ import annotations

import json
import os
import queue
import sys
import threading
from typing import Any

from .ble_backend import BleWorker


class JsonQueue(queue.Queue):
    """Очередь событий, которая сразу сериализует их в stdout как NDJSON."""

    def __init__(self, out_stream):
        super().__init__()
        self._out = out_stream
        self._lock = threading.Lock()

    def put(self, item: dict[str, Any], *args, **kwargs):  # noqa: D401
        try:
            line = json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n"
            with self._lock:
                self._out.write(line)
                self._out.flush()
        except (BrokenPipeError, OSError, ValueError):
            os._exit(0)
        return super().put(item, *args, **kwargs)


def _utf8_stream(stream, fd: int, mode: str, buffering: int):
    if stream is not None:
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
            return stream
        except Exception:
            pass
    try:
        return os.fdopen(os.dup(fd), mode, encoding="utf-8", errors="replace", buffering=buffering)
    except OSError:
        return None


def run_ble_helper() -> int:
    stdin = _utf8_stream(sys.stdin, 0, "r", 1)
    stdout = _utf8_stream(sys.stdout, 1, "w", 1)
    if stdin is None or stdout is None:
        return 2
    events = JsonQueue(stdout)
    worker: BleWorker | None = None
    try:
        worker = BleWorker(events)
        worker.start()
        events.put({"type": "helper_ready"})
    except BaseException as exc:
        events.put({"type": "helper_error", "error": str(exc), "detail": type(exc).__name__})
        events.put({"type": "helper_stopped"})
        return 1

    try:
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except Exception as exc:
                events.put({"type": "helper_error", "error": f"Некорректная команда: {exc}"})
                continue
            cmd = msg.get("cmd")
            try:
                if cmd == "scan":
                    worker.scan(manual=bool(msg.get("manual", True)))
                elif cmd == "connect":
                    worker.connect(str(msg.get("role", "")), str(msg.get("address", "")), str(msg.get("name_hint", "")))
                elif cmd == "disconnect":
                    worker.disconnect(str(msg.get("role", "")))
                elif cmd == "send":
                    worker.send(
                        str(msg.get("role", "")),
                        str(msg.get("label", "")),
                        [bytes.fromhex(str(x)) for x in msg.get("frames", [])],
                        clear_live=bool(msg.get("clear_live", False)),
                        clear_keys=tuple(msg.get("clear_keys", [])),
                    )
                elif cmd == "send_live":
                    worker.send_live(
                        str(msg.get("role", "")),
                        str(msg.get("key", "")),
                        str(msg.get("label", "")),
                        [bytes.fromhex(str(x)) for x in msg.get("frames", [])],
                    )
                elif cmd == "stop":
                    break
                else:
                    events.put({"type": "helper_error", "error": f"Неизвестная команда: {cmd}"})
            except Exception as exc:
                events.put({"type": "helper_error", "error": f"Ошибка команды {cmd}: {exc}"})
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        try:
            worker.stop()
        except Exception:
            pass
        try:
            events.put({"type": "helper_stopped"})
            stdout.flush()
        except Exception:
            pass
    return 0
