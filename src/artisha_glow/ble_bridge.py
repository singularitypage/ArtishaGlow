"""Мост к изолированному Bluetooth-процессу.

Bleak/WinRT и Qt в одном процессе на Windows иногда конфликтуют: при активной
петле Qt асинхронные BLE-соединения могут рваться, а сканирование — зависать.
Поэтому весь BLE живёт в отдельном вспомогательном процессе без Qt, а этот
класс лишь обменивается с ним JSON-строками через stdin/stdout.
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any


class SubprocessBleWorker:
    """Интерфейс, совместимый с BleWorker, но поверх дочернего процесса."""

    def __init__(self, events: queue.Queue):
        self.events = events
        self._proc: subprocess.Popen[str] | None = None
        self._reader: threading.Thread | None = None
        self._write_lock = threading.Lock()
        self._stopping = False
        self._started = False

    def _command(self) -> tuple[list[str], dict[str, str]]:
        env = os.environ.copy()
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--ble-helper"]
        else:
            src_root = str(Path(__file__).resolve().parents[1])
            old = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = src_root + (os.pathsep + old if old else "")
            cmd = [sys.executable, "-m", "artisha_glow", "--ble-helper"]
        return cmd, env

    def start(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            return
        self._stopping = False
        cmd, env = self._command()
        kwargs: dict[str, Any] = dict(
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._proc = subprocess.Popen(cmd, **kwargs)
        self._started = True
        self._reader = threading.Thread(target=self._reader_loop, args=(self._proc,), name="glow-bridge-reader", daemon=True)
        self._reader.start()

    def _reader_loop(self, proc: subprocess.Popen[str]) -> None:
        try:
            if proc.stdout is not None:
                for raw in proc.stdout:
                    raw = raw.strip()
                    if not raw:
                        continue
                    try:
                        event = json.loads(raw)
                    except Exception:
                        continue
                    if not isinstance(event, dict):
                        continue
                    etype = event.get("type")
                    if etype in ("helper_ready", "helper_stopped"):
                        continue
                    self.events.put(event)
        except Exception:
            pass
        finally:
            if self._proc is proc and not self._stopping:
                self.events.put(
                    {
                        "type": "worker_stopped",
                        "returncode": proc.poll(),
                        "error": "Bluetooth-помощник неожиданно завершился.",
                    }
                )

    def _write(self, message: dict[str, Any]) -> bool:
        with self._write_lock:
            proc = self._proc
            if proc is None or proc.poll() is not None or proc.stdin is None:
                return False
            try:
                proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
                proc.stdin.flush()
                return True
            except Exception:
                return False

    def scan(self, *, manual: bool = True) -> None:
        self._write({"cmd": "scan", "manual": bool(manual)})

    def connect(self, role: str, address: str, name_hint: str = "") -> None:
        self._write({"cmd": "connect", "role": role, "address": address, "name_hint": name_hint})

    def disconnect(self, role: str) -> None:
        self._write({"cmd": "disconnect", "role": role})

    def send(
        self,
        role: str,
        label: str,
        frames: list[bytes],
        *,
        clear_live: bool = False,
        clear_keys: tuple[str, ...] = (),
    ) -> None:
        self._write(
            {
                "cmd": "send",
                "role": role,
                "label": label,
                "frames": [bytes(f).hex() for f in frames],
                "clear_live": bool(clear_live),
                "clear_keys": list(clear_keys),
            }
        )

    def send_live(self, role: str, key: str, label: str, frames: list[bytes]) -> None:
        self._write(
            {
                "cmd": "send_live",
                "role": role,
                "key": key,
                "label": label,
                "frames": [bytes(f).hex() for f in frames],
            }
        )

    def stop(self, timeout: float = 5.0) -> None:
        proc = self._proc
        if proc is None:
            return
        self._stopping = True
        self._write({"cmd": "stop"})
        try:
            if proc.stdin is not None:
                proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=min(3.0, timeout))
        except subprocess.TimeoutExpired:
            try:
                proc.terminate()
                proc.wait(timeout=1.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        if self._reader is not None:
            self._reader.join(timeout=1.0)
        self._proc = None
        self._reader = None
        self._started = False
