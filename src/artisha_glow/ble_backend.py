"""Фоновый Bluetooth-воркер: отдельный asyncio-поток, Bleak, очередь команд.

UI никогда не вызывает Bleak напрямую. Воркер общается с контроллером через
thread-safe queue событий и принимает от него команды через call_soon_threadsafe.

Именно здесь решаются три практические проблемы этих контроллеров:
* у контроллера один BLE-централ, поэтому подключение идёт к обоим сразу;
* команды нужно пейсить (≈50–100 мс), иначе часть кадров теряется;
* быстрые изменения со слайдеров нужно склеивать (latest-wins), а старые
  отложенные команды цвета — выбрасывать при выключении/смене эффекта.
"""

from __future__ import annotations

import asyncio
import queue
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable

from . import protocol

try:  # позволяет тестировать чистую логику без установленного bleak
    from bleak import BleakClient, BleakScanner
except Exception:  # pragma: no cover - на Windows-сборке bleak всегда есть
    BleakClient = None  # type: ignore[assignment]
    BleakScanner = None  # type: ignore[assignment]


def _friendly_error(exc: BaseException | str | None) -> str:
    text = str(exc or "").lower()
    if isinstance(exc, asyncio.TimeoutError) or "timeout" in text or "timed out" in text:
        return "Устройство не отвечает. Убедитесь, что оно включено и находится рядом."
    if "not found" in text or "notfound" in text or "no device" in text or "not found" in text:
        return "Устройство не найдено. Проверьте, что оно включено, и закройте приложение-компаньон на телефоне."
    if "in progress" in text or "inprogress" in text or "busy" in text or "operation" in text:
        return "Bluetooth-адаптер занят. Подождите пару секунд и повторите."
    if "access" in text or "denied" in text or "disabled" in text or "radio" in text:
        return "Bluetooth недоступен. Проверьте, что адаптер включён и разрешён доступ."
    return f"Не удалось подключиться: {exc}"


@dataclass
class _Batch:
    label: str
    frames: tuple[bytes, ...]


class DeviceAgent:
    """Очередь команд одного подключённого контроллера."""

    LIVE_PRIORITY = ("brightness", "color", "speed", "mic_sensitivity")

    def __init__(self, role: str, emit: Callable[..., None], fail_callback: Callable[[str, Any], None] | None = None):
        self.role = role
        self._emit = emit
        self._fail_callback = fail_callback
        self.client: Any = None
        self.writer: asyncio.Task | None = None
        self.commands: deque[_Batch] = deque()
        self.live: dict[str, _Batch] = {}
        self.wake = asyncio.Event()
        self.frame_gap = 0.050
        self.gap_after = 0.085

    def attach(self, client: Any) -> None:
        self.client = client
        self.commands.clear()
        self.live.clear()
        self.wake = asyncio.Event()

    def put_command(self, batch: _Batch, *, clear_live: bool = False, clear_keys: tuple[str, ...] = ()) -> None:
        if clear_live:
            self.live.clear()
        for key in clear_keys:
            self.live.pop(key, None)
        self.commands.append(batch)
        self.wake.set()

    def put_live(self, key: str, batch: _Batch) -> None:
        self.live[key] = batch
        self.wake.set()

    def _pop_live(self) -> _Batch:
        for key in self.LIVE_PRIORITY:
            if key in self.live:
                return self.live.pop(key)
        key = next(iter(self.live))
        return self.live.pop(key)

    def start_writer(self, client: Any) -> None:
        self.client = client
        self.writer = asyncio.create_task(self._writer_loop(client))

    def request_stop(self) -> None:
        self.client = None
        self.commands.clear()
        self.live.clear()
        self.wake.set()
        if self.writer is not None and not self.writer.done():
            self.writer.cancel()
        self.writer = None

    async def _writer_loop(self, client: Any) -> None:
        try:
            while client is self.client and client.is_connected:
                try:
                    if not self.commands and not self.live:
                        self.wake.clear()
                        if not self.commands and not self.live:
                            await self.wake.wait()
                        continue
                    batch = self.commands.popleft() if self.commands else self._pop_live()
                    for index, frame in enumerate(batch.frames):
                        if client is not self.client or not client.is_connected:
                            return
                        await client.write_gatt_char(protocol.WRITE_UUID, frame, response=False)
                        if index + 1 < len(batch.frames):
                            await asyncio.sleep(self.frame_gap)
                    self._emit(
                        "tx",
                        role=self.role,
                        label=batch.label,
                        frames=[protocol.hex_bytes(f) for f in batch.frames],
                    )
                    await asyncio.sleep(self.gap_after)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:  # разрыв или ошибка записи
                    if client is self.client:
                        self._emit(
                            "link_failed",
                            role=self.role,
                            error=friendly_write_error(exc),
                            detail=str(exc),
                        )
                        if self._fail_callback is not None:
                            self._fail_callback(self.role, client)
                    return
        except asyncio.CancelledError:
            return


def friendly_write_error(exc: BaseException) -> str:
    text = str(exc).lower()
    if "not connected" in text or "notconnected" in text or "disconnected" in text:
        return "Связь с устройством потеряна."
    if "timeout" in text or "timed out" in text:
        return "Контроллер не успел принять команду."
    return f"Ошибка отправки команды: {exc}"


class BleWorker:
    """Один фоновый поток с asyncio-петлёй Bleak.

    События кладутся в переданную очередь (queue.Queue) в виде словарей:
      scan_started, scan_finished, connecting, connected, connect_failed,
      disconnected, tx, link_failed, scan_failed, log, notice.
    """

    SCAN_SECONDS = 6.0

    def __init__(self, events: queue.Queue):
        self.events = events
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._clients: dict[str, Any] = {}
        self._agents: dict[str, DeviceAgent] = {}
        self._connect_tasks: dict[str, asyncio.Task] = {}
        self._initializing: set[str] = set()
        self._scan_cache: dict[str, Any] = {}
        self._scan_lock: asyncio.Lock | None = None
        self._scanning = False
        self._stopping = False
        self._started = False

    # ------------------------------------------------------------------ life
    def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._thread = threading.Thread(target=self._thread_main, name="glow-ble", daemon=True)
        self._thread.start()
        if not self._ready.wait(5.0):
            raise RuntimeError("Не удалось запустить Bluetooth-поток")

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._scan_lock = asyncio.Lock()
        self._ready.set()
        try:
            loop.run_forever()
        finally:
            try:
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except Exception:
                pass
            loop.close()

    def stop(self, timeout: float = 5.0) -> None:
        if not self._started or self._loop is None:
            return
        self._started = False
        try:
            fut = asyncio.run_coroutine_threadsafe(self._async_stop(), self._loop)
            try:
                fut.result(timeout=timeout)
            except Exception:
                fut.cancel()
        except Exception:
            pass
        try:
            self._loop.call_soon_threadsafe(self._loop.stop)
        except Exception:
            pass
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    async def _async_stop(self) -> None:
        self._stopping = True
        for task in list(self._connect_tasks.values()):
            task.cancel()
        for role in list(self._clients):
            await self._disconnect_impl(role, unexpected=False, emit=False)
        if self._connect_tasks:
            await asyncio.gather(*self._connect_tasks.values(), return_exceptions=True)
        self._connect_tasks.clear()

    # ---------------------------------------------------------------- emitter
    def _emit(self, kind: str, **payload: Any) -> None:
        payload["type"] = kind
        self.events.put(payload)

    # ------------------------------------------------------------------ scan
    def scan(self, *, manual: bool = True) -> None:
        if self._loop is None:
            return
        self._loop.call_soon_threadsafe(self._start_scan, manual)

    def _start_scan(self, manual: bool) -> None:
        # Не запускаем сканирование повторно, пока идёт предыдущее.
        if self._scanning:
            return
        self._scanning = True
        asyncio.create_task(self._scan_impl(manual))

    async def _scan_impl(self, manual: bool) -> None:
        self._emit("scan_started", manual=manual)
        results: list[dict[str, Any]] = []
        error: str | None = None
        try:
            assert self._scan_lock is not None
            async with self._scan_lock:
                raw = await BleakScanner.discover(timeout=self.SCAN_SECONDS, return_adv=True)
            for address, pair in raw.items():
                device, adv = pair
                name = (getattr(adv, "local_name", None) or getattr(device, "name", None) or "").strip()
                role = protocol.classify_ble_name(name)
                if role is None:
                    continue
                self._scan_cache[address] = device
                rssi = getattr(adv, "rssi", None)
                results.append(
                    {
                        "address": address,
                        "name": name,
                        "role": role,
                        "rssi": rssi,
                    }
                )
            results.sort(key=lambda d: (0 if d["role"] == protocol.ROLE_STRIP else 1, -(d["rssi"] or -999)))
        except asyncio.CancelledError:
            self._scanning = False
            raise
        except Exception as exc:
            error = _friendly_error(exc)
            self._emit("scan_failed", error=error, detail=str(exc), manual=manual)
        finally:
            self._scanning = False
            self._emit("scan_finished", devices=results, error=error, manual=manual)

    # ------------------------------------------------------------- connection
    def connect(self, role: str, address: str, name_hint: str = "") -> None:
        if self._loop is None:
            return
        self._loop.call_soon_threadsafe(self._start_connect, role, address, name_hint)

    def _start_connect(self, role: str, address: str, name_hint: str) -> None:
        existing = self._connect_tasks.get(role)
        if existing is not None and not existing.done():
            return
        client = self._clients.get(role)
        if client is not None and client.is_connected:
            self._emit("connected", role=role, address=address, name=name_hint, model_id="", already=True)
            return
        if role in self._initializing:
            return
        self._initializing.add(role)
        task = asyncio.create_task(self._connect_impl(role, address, name_hint))
        self._connect_tasks[role] = task

        def _done(t: asyncio.Task) -> None:
            self._initializing.discard(role)
            if self._connect_tasks.get(role) is t:
                self._connect_tasks.pop(role, None)
            if t.cancelled():
                return
            try:
                exc = t.exception()
            except Exception:
                exc = None
            if exc is not None and not self._stopping:
                self._emit("connect_failed", role=role, address=address, error=_friendly_error(exc), detail=str(exc))

        task.add_done_callback(_done)

    async def _connect_impl(self, role: str, address: str, name_hint: str, attempts: int = 3) -> None:
        if self._stopping:
            return
        self._emit("connecting", role=role, address=address, name=name_hint)
        # Подключаемся по строке адреса, а не по BLEDevice из сканера: объекты
        # WinRT, привязанные к остановленному сканированию, иногда уже закрыты.
        target: Any = address
        last_exc: BaseException | None = None
        for attempt in range(attempts):
            if self._stopping:
                return
            loop = asyncio.get_running_loop()
            client = BleakClient(
                target,
                timeout=15.0,
                disconnected_callback=lambda c, r=role: loop.call_soon_threadsafe(
                    self._schedule_disconnect_from_callback, r, c
                ),
            )
            try:
                await client.connect()
                if not client.is_connected:
                    raise RuntimeError("Соединение не установлено")
                if not self._has_write_char(client):
                    raise RuntimeError("В устройстве нет характеристики FFF3 — контроллер не поддерживается")
                try:
                    services_snapshot = []
                    for service in client.services:
                        service_chars = [str(char.uuid).lower() for char in getattr(service, "characteristics", [])]
                        services_snapshot.append(
                            {
                                "uuid": str(service.uuid).lower(),
                                "description": str(getattr(service, "description", "") or ""),
                                "characteristics": service_chars,
                            }
                        )
                except Exception:
                    services_snapshot = []
                # Даём стеку Windows BLE стабилизировать соединение.
                await asyncio.sleep(0.28)
                if not client.is_connected:
                    raise RuntimeError("Связь оборвалась сразу после подключения")
                model_id = ""
                # Намеренно не читаем FFF3: на MELK-OA10 чтение этой
                # характеристики иногда возвращает мусор или роняет связь.
                # Для работы пульта ID не нужен — состояние всё равно не читается.
                agent = self._agents.get(role)
                if agent is None:
                    agent = DeviceAgent(role, self._emit, self._fail_from_writer)
                    self._agents[role] = agent
                # Соединяем до handshake: если связь оборвётся, callback уже сможет нас найти.
                self._clients[role] = client
                if role == protocol.ROLE_GARLAND:
                    try:
                        for fragment in protocol.MELK_HANDSHAKE:
                            if not client.is_connected:
                                raise RuntimeError("Связь оборвалась во время инициализации")
                            await client.write_gatt_char(protocol.WRITE_UUID, fragment, response=False)
                            await asyncio.sleep(0.10)
                        await asyncio.sleep(0.18)
                    except Exception as exc:
                        last_exc = exc
                        raise
                if not client.is_connected or self._clients.get(role) is not client:
                    raise RuntimeError("Связь оборвалась во время инициализации")
                agent.attach(client)
                agent.start_writer(client)
                self._initializing.discard(role)
                self._emit(
                    "connected",
                    role=role,
                    address=address,
                    name=name_hint,
                    model_id=model_id,
                    services=services_snapshot,
                    detail="ok",
                )
                return
            except asyncio.CancelledError:
                self._initializing.discard(role)
                self._clients.pop(role, None)
                try:
                    await asyncio.wait_for(client.disconnect(), timeout=2.0)
                except Exception:
                    pass
                raise
            except Exception as exc:
                last_exc = exc
                if self._clients.get(role) is client:
                    self._clients.pop(role, None)
                try:
                    await asyncio.wait_for(client.disconnect(), timeout=2.0)
                except Exception:
                    pass
                if attempt + 1 < attempts and not self._stopping:
                    await asyncio.sleep(0.6)
        raise RuntimeError(str(last_exc) if last_exc else "Не удалось подключиться")

    @staticmethod
    def _has_write_char(client: Any) -> bool:
        try:
            for service in client.services:
                if service.uuid.lower() != protocol.SERVICE_UUID:
                    continue
                for char in service.characteristics:
                    if char.uuid.lower() == protocol.WRITE_UUID:
                        return True
        except Exception:
            return False
        return False

    def disconnect(self, role: str) -> None:
        if self._loop is None:
            return
        self._loop.call_soon_threadsafe(self._start_disconnect, role)

    def _start_disconnect(self, role: str) -> None:
        task = self._connect_tasks.pop(role, None)
        if task is not None and not task.done():
            task.cancel()
        asyncio.create_task(self._disconnect_impl(role, unexpected=False, emit=True))

    async def _disconnect_impl(self, role: str, *, unexpected: bool, emit: bool) -> None:
        client = self._clients.pop(role, None)
        agent = self._agents.get(role)
        if agent is not None and (client is None or agent.client is client):
            agent.request_stop()
        if client is not None:
            try:
                await asyncio.wait_for(client.disconnect(), timeout=2.5)
            except Exception:
                pass
        if emit:
            self._emit("disconnected", role=role, unexpected=unexpected)

    def _schedule_disconnect_from_callback(self, role: str, client: Any) -> None:
        # Bleak вызывает callback в своём loop-потоке; создаём задачу безопасно.
        if self._clients.get(role) is not client:
            return
        # Во время инициализации разрыв обработает сама _connect_impl (повтор попытки),
        # не поднимая ложное событие «связь потеряна» для ещё не подключённого устройства.
        if role in self._initializing:
            return
        try:
            asyncio.create_task(self._disconnect_impl(role, unexpected=True, emit=True))
        except RuntimeError:
            pass

    def _fail_from_writer(self, role: str, client: Any) -> None:
        if self._clients.get(role) is client:
            try:
                asyncio.create_task(self._disconnect_impl(role, unexpected=True, emit=True))
            except RuntimeError:
                pass

    # -------------------------------------------------------------- send API
    def send(
        self,
        role: str,
        label: str,
        frames: list[bytes],
        *,
        clear_live: bool = False,
        clear_keys: tuple[str, ...] = (),
    ) -> None:
        if self._loop is None:
            return
        self._loop.call_soon_threadsafe(self._send_in_loop, role, label, tuple(frames), clear_live, clear_keys)

    def _send_in_loop(self, role: str, label: str, frames: tuple[bytes, ...], clear_live: bool, clear_keys: tuple[str, ...]) -> None:
        agent = self._agents.get(role)
        if agent is None or agent.client is None or not agent.client.is_connected:
            self._emit("notice", level="warning", message=f"Команда «{label}» пропущена: нет соединения")
            return
        agent.put_command(_Batch(label, frames), clear_live=clear_live, clear_keys=clear_keys)

    def send_live(self, role: str, key: str, label: str, frames: list[bytes]) -> None:
        if self._loop is None:
            return
        self._loop.call_soon_threadsafe(self._send_live_in_loop, role, key, label, tuple(frames))

    def _send_live_in_loop(self, role: str, key: str, label: str, frames: tuple[bytes, ...]) -> None:
        agent = self._agents.get(role)
        if agent is None or agent.client is None or not agent.client.is_connected:
            return
        agent.put_live(key, _Batch(label, frames))
