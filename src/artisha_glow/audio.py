"""Локальный анализ микрофона компьютера: уровень голоса и (опционально) прослушивание.

Это НЕ микрофон гирлянды/ленты — контроллеры не отдают аудио. Модуль нужен для
честного альтернативного сценария: проверить голос через микрофон ПК, увидеть
его громкость в dBFS и при желании вывести звук в колонки.
"""

from __future__ import annotations

import array
import math
import queue
import threading
import time
from typing import Any

from PySide6.QtCore import QObject, Signal


class AudioUnavailable(RuntimeError):
    pass


def _sd():
    try:
        import sounddevice as sd
        return sd
    except Exception as exc:  # pragma: no cover - зависит от окружения
        raise AudioUnavailable("Модуль работы с микрофоном недоступен (sounddevice не установлен).") from exc


def _clean_name(value: Any) -> str:
    return " ".join(str(value).split())


def _default_pair(sd) -> tuple[int | None, int | None]:
    try:
        d = sd.default.device
        in_idx = int(d[0])
        out_idx = int(d[1])
        return (in_idx if in_idx >= 0 else None, out_idx if out_idx >= 0 else None)
    except Exception:
        pass
    return None, None


def list_input_devices() -> list[dict[str, Any]]:
    """Список устройств ввода (включая виртуальные кабели и гарнитуры)."""
    try:
        sd = _sd()
        devices = sd.query_devices()
        hostapis = sd.query_hostapis()
        default_in, _ = _default_pair(sd)
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, d in enumerate(devices):
        try:
            if int(d.get("max_input_channels", 0)) < 1:
                continue
            host = _clean_name(hostapis[int(d.get("hostapi", 0))].get("name", ""))
            name = _clean_name(d.get("name", "Микрофон")) or "Микрофон"
            display = name + (f" · {host}" if host else "")
            if display in seen:
                continue
            seen.add(display)
            out.append(
                {
                    "index": index,
                    "name": name,
                    "hostapi": host,
                    "display": display,
                    "default": index == default_in,
                    "samplerate": int(round(float(d.get("default_samplerate", 44100) or 44100))),
                }
            )
        except Exception:
            continue
    out.sort(key=lambda x: (not x["default"], x["hostapi"], x["name"].lower()))
    return out


def default_input_index() -> int | None:
    try:
        sd = _sd()
        devices = sd.query_devices()
        in_idx, _ = _default_pair(sd)
        if in_idx is not None and 0 <= in_idx < len(devices) and devices[in_idx].get("max_input_channels", 0) > 0:
            return in_idx
        found = next((i for i, d in enumerate(devices) if d.get("max_input_channels", 0) > 0), None)
        return int(found) if found is not None else None
    except Exception:
        return None


def default_output_index() -> int | None:
    try:
        sd = _sd()
        devices = sd.query_devices()
        _, out_idx = _default_pair(sd)
        if out_idx is not None and 0 <= out_idx < len(devices) and devices[out_idx].get("max_output_channels", 0) > 0:
            return out_idx
        found = next((i for i, d in enumerate(devices) if d.get("max_output_channels", 0) > 0), None)
        return int(found) if found is not None else None
    except Exception:
        return None


def friendly_audio_error(exc: BaseException | str) -> str:
    text = str(exc).lower()
    if "permission" in text or "access" in text or "denied" in text or "unanticipated host error" in text:
        return "Нет доступа к микрофону. Разрешите его в Параметры Windows → Конфиденциальность → Микрофон."
    if "device unavailable" in text or "unavailable" in text or "invalid device" in text or "not found" in text:
        return "Микрофон недоступен. Проверьте подключение или выберите другое устройство."
    if "sample rate" in text or "samplerate" in text or "invalid sample" in text:
        return "Микрофон не поддерживает выбранный формат. Попробуйте другое устройство."
    return f"Не удалось открыть микрофон: {exc}"


def pcm_level(raw: bytes) -> tuple[float, float, float]:
    """Вернуть (RMS dBFS, уровень 0–100, пик dBFS) для int16 PCM mono."""
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if not samples:
        return -120.0, 0.0, -120.0
    total = 0
    peak = 0
    for value in samples:
        total += value * value
        a = value if value >= 0 else -value
        if a > peak:
            peak = a
    rms = math.sqrt(total / len(samples)) / 32768.0
    db = 20.0 * math.log10(max(rms, 1e-7))
    peak_db = 20.0 * math.log10(max(peak / 32768.0, 1e-7))
    return max(-120.0, db), max(0.0, min(100.0, (db + 60.0) / 60.0 * 100.0)), max(-120.0, peak_db)


class MicrophoneMonitor(QObject):
    """Захват микрофона ПК. Аудио не сохраняется на диск."""

    listeningFailed = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._lock = threading.Lock()
        self._stream = None
        self._out_stream = None
        self._player: threading.Thread | None = None
        self._play_queue: queue.Queue | None = None
        self._listening = False
        self._running = False
        self._samplerate = 44100
        self._device_index: int | None = None
        self._db = -120.0
        self._level = 0.0
        self._peak_db = -120.0
        self._peak_time = 0.0
        self._voice_until = 0.0
        self._threshold_db = -40.0

    # ------------------------------------------------------------------ state
    @property
    def running(self) -> bool:
        return self._running

    @property
    def listening(self) -> bool:
        with self._lock:
            return self._listening

    @property
    def device_index(self) -> int | None:
        return self._device_index

    def set_threshold_db(self, value: float) -> None:
        self._threshold_db = max(-70.0, min(-10.0, float(value)))

    def threshold_db(self) -> float:
        return self._threshold_db

    def read_level(self) -> dict[str, Any]:
        now = time.monotonic()
        with self._lock:
            if now - self._peak_time > 0.8 and self._peak_db > self._db:
                self._peak_db = max(self._db, self._peak_db - 0.9)
            return {
                "db": self._db,
                "level": self._level,
                "peak_db": self._peak_db,
                "peak_level": max(0.0, min(100.0, (self._peak_db + 60.0) / 60.0 * 100.0)),
                "voice": now < self._voice_until,
                "running": self._running,
            }

    # ------------------------------------------------------------- input stream
    def start(self, device_index: int | None = None) -> None:
        if self._running:
            return
        try:
            sd = _sd()
            if device_index is None:
                device_index = default_input_index()
            if device_index is None:
                raise AudioUnavailable("Микрофон не найден. Подключите гарнитуру или USB-микрофон.")
            info = sd.query_devices(int(device_index))
            if int(info.get("max_input_channels", 0)) < 1:
                raise AudioUnavailable("Выбранное устройство не является микрофоном.")
            samplerate = int(round(float(info.get("default_samplerate", 44100) or 44100)))
            blocksize = 1024
            with self._lock:
                self._db = -120.0
                self._level = 0.0
                self._peak_db = -120.0
                self._peak_time = 0.0
                self._voice_until = 0.0
            stream = sd.RawInputStream(
                samplerate=samplerate,
                blocksize=blocksize,
                device=int(device_index),
                channels=1,
                dtype="int16",
                callback=self._on_audio,
                latency="low",
            )
            stream.start()
        except AudioUnavailable:
            raise
        except Exception as exc:
            raise AudioUnavailable(friendly_audio_error(exc)) from exc
        self._stream = stream
        self._samplerate = samplerate
        self._device_index = int(device_index)
        self._running = True

    def _on_audio(self, indata, frames, time_info, status) -> None:
        try:
            raw = bytes(indata)
            db, _level, peak_db = pcm_level(raw)
        except Exception:
            return
        now = time.monotonic()
        with self._lock:
            old = self._db
            if db > old:
                new = old + (db - old) * 0.62
            else:
                new = old + (db - old) * 0.22
            if old <= -110.0:
                new = db
            self._db = max(-120.0, new)
            self._level = max(0.0, min(100.0, (self._db + 60.0) / 60.0 * 100.0))
            if peak_db >= self._peak_db or now - self._peak_time > 0.8:
                self._peak_db = peak_db
                self._peak_time = now
            if db >= self._threshold_db:
                self._voice_until = now + 0.45
            listening = self._listening
            play_q = self._play_queue
        if listening and play_q is not None:
            try:
                play_q.put_nowait(raw)
            except queue.Full:
                pass

    def stop(self) -> None:
        self._stop_listening()
        stream = self._stream
        self._stream = None
        if stream is not None:
            try:
                stream.stop()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass
        self._running = False
        self._device_index = None
        with self._lock:
            self._db = -120.0
            self._level = 0.0
            self._peak_db = -120.0
            self._voice_until = 0.0

    # ------------------------------------------------------------ speaker monitor
    def set_listening(self, enabled: bool) -> None:
        if enabled:
            self._start_listening()
        else:
            self._stop_listening()

    def _start_listening(self) -> None:
        if not self._running:
            raise AudioUnavailable("Сначала включите захват микрофона.")
        if self.listening:
            return
        try:
            sd = _sd()
            out_idx = default_output_index()
            if out_idx is None:
                raise AudioUnavailable("Устройство вывода звука не найдено.")
            out_stream = sd.RawOutputStream(
                samplerate=self._samplerate,
                blocksize=0,
                device=out_idx,
                channels=1,
                dtype="int16",
                latency="high",
            )
            out_stream.start()
        except AudioUnavailable:
            raise
        except Exception as exc:
            raise AudioUnavailable("Не удалось открыть динамики: " + friendly_audio_error(exc)) from exc
        play_q: queue.Queue = queue.Queue(maxsize=4)
        with self._lock:
            self._out_stream = out_stream
            self._play_queue = play_q
            self._listening = True
        self._player = threading.Thread(target=self._player_loop, args=(out_stream, play_q), name="glow-mic-monitor", daemon=True)
        self._player.start()

    def _player_loop(self, out_stream, play_q: queue.Queue) -> None:
        while True:
            try:
                data = play_q.get(timeout=0.5)
            except queue.Empty:
                continue
            if data is None:
                return
            try:
                out_stream.write(data)
            except Exception as exc:
                with self._lock:
                    self._listening = False
                try:
                    self.listeningFailed.emit("Не удалось вывести звук в колонки: " + friendly_audio_error(exc))
                except Exception:
                    pass
                return

    def _stop_listening(self) -> None:
        with self._lock:
            was = self._listening
            self._listening = False
            play_q = self._play_queue
            self._play_queue = None
            out_stream = self._out_stream
            self._out_stream = None
        if play_q is not None:
            try:
                play_q.put_nowait(None)
            except queue.Full:
                try:
                    play_q.get_nowait()
                    play_q.put_nowait(None)
                except Exception:
                    pass
        player = self._player
        self._player = None
        if player is not None and player.is_alive():
            player.join(timeout=1.0)
        if out_stream is not None:
            try:
                out_stream.stop()
            except Exception:
                pass
            try:
                out_stream.close()
            except Exception:
                pass
