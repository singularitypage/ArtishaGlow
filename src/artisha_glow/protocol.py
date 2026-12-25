"""BLE-протокол контроллеров ELK-BLEDOM (лента) и MELK-OA10 (гирлянда).

Только построение кадров и их классификация. Здесь нет никакого ввода-вывода,
поэтому модуль легко тестировать без Bluetooth-адаптера.
"""

from __future__ import annotations

from typing import Iterable

SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "0000fff3-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000fff4-0000-1000-8000-00805f9b34fb"

ROLE_STRIP = "strip"
ROLE_GARLAND = "garland"
ROLE_BOTH = "both"
ROLES = (ROLE_STRIP, ROLE_GARLAND)

ROLE_NAMES = {ROLE_STRIP: "Лента", ROLE_GARLAND: "Гирлянда", ROLE_BOTH: "Обе вместе"}
ROLE_NAMES_IN = {ROLE_STRIP: "ленты", ROLE_GARLAND: "гирлянды", ROLE_BOTH: "обеих устройств"}
ROLE_DEFAULT_COLOR = {ROLE_STRIP: "#63D7FF", ROLE_GARLAND: "#8FA8FF"}

BRIGHTNESS_MAX = 100
BOOST_MAX = 255
DEFAULT_BOOST_LEVEL = 130

# Разные прошивки MELK принимают разные формы команды яркости. Эти варианты
# собраны из независимых открытых исследований (см. THIRD_PARTY_NOTICES.md).
BRIGHTNESS_DIALECTS = {
    "auto": "Авто · все известные варианты",
    "official": "Lotus Lamp X · 7E 04 01 … 01 FF 02 01",
    "v04": "MELK v04 · 7E 04 01 … FF 00 FF",
    "legacy": "Классический · 7E 00 01",
    "v07": "MELK v07 · 7E 07 01",
}

MELK_HANDSHAKE = (bytes.fromhex("7e0783"), bytes.fromhex("7e0404"))


def clamp(value: int, lo: int, hi: int) -> int:
    return lo if value < lo else hi if value > hi else int(value)


def classify_ble_name(name: str | None) -> str | None:
    """Вернуть роль устройства по рекламному имени или None."""
    norm = (name or "").strip().upper()
    if norm.startswith("MELK-OA10"):
        return ROLE_GARLAND
    if norm.startswith("ELK-BLEDOM"):
        return ROLE_STRIP
    return None


def is_supported_family(name: str | None) -> bool:
    norm = (name or "").strip().upper()
    return norm.startswith("ELK") or norm.startswith("MELK")


def hex_bytes(data: bytes) -> str:
    return data.hex(" ")


def parse_hex(text: str) -> bytes:
    """Разобрать hex-строку из инженерной консоли."""
    cleaned = "".join(text.replace("0x", "").replace("0X", "").split())
    cleaned = cleaned.replace(":", "").replace("-", "")
    if not cleaned:
        raise ValueError("Пустая команда")
    if any(c not in "0123456789abcdefABCDEF" for c in cleaned):
        raise ValueError("Команда должна состоять из шестнадцатеричных цифр 0–9, A–F")
    if len(cleaned) % 2:
        raise ValueError("В hex-команде должно быть чётное число цифр")
    if len(cleaned) > 512:
        raise ValueError("Слишком длинная команда (максимум 256 байт)")
    return bytes.fromhex(cleaned)


# ---------------------------------------------------------------------------
# Включение, цвет, скорость
# ---------------------------------------------------------------------------


def power_frame(on: bool) -> bytes:
    if on:
        return bytes([0x7E, 0x00, 0x04, 0xF0, 0x00, 0x01, 0xFF, 0x00, 0xEF])
    return bytes([0x7E, 0x00, 0x04, 0x00, 0x00, 0x00, 0xFF, 0x00, 0xEF])


def color_frame(r: int, g: int, b: int) -> bytes:
    r, g, b = clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255)
    return bytes([0x7E, 0x00, 0x05, 0x03, r, g, b, 0x00, 0xEF])


def speed_frame(level: int) -> bytes:
    return bytes([0x7E, 0x00, 0x02, clamp(level, 0, 100), 0x00, 0x00, 0x00, 0x00, 0xEF])


# ---------------------------------------------------------------------------
# Яркость: у ленты один диалект, у MELK их несколько
# ---------------------------------------------------------------------------


def strip_brightness_frame(level: int) -> bytes:
    # Обычная яркость ленты — строго 0–100. Выше 100 не отправляем.
    return bytes([0x7E, 0x00, 0x01, clamp(level, 0, 100), 0x00, 0x00, 0x00, 0x00, 0xEF])


def _melk_brightness_variant(name: str, level: int) -> bytes:
    lv = clamp(level, 0, 255)
    if name == "legacy":
        return bytes([0x7E, 0x00, 0x01, lv, 0x00, 0x00, 0x00, 0x00, 0xEF])
    if name == "v04":
        return bytes([0x7E, 0x04, 0x01, lv, 0xFF, 0x00, 0xFF, 0x00, 0xEF])
    if name == "official":
        return bytes([0x7E, 0x04, 0x01, lv, 0x01, 0xFF, 0x02, 0x01, 0xEF])
    if name == "v07":
        return bytes([0x7E, 0x07, 0x01, lv, 0xFF, 0xFF, 0xFF, 0x00, 0xEF])
    raise ValueError(f"Неизвестный диалект яркости: {name}")


def brightness_frames(role: str, level: int, dialect: str = "auto") -> list[bytes]:
    """Кадры яркости для роли. Для гирлянды можно выбрать один диалект или авто.

    В авто-режиме отправляются все известные формы: лишние для конкретной
    прошивки просто игнорируются. Значения выше 100 — экспериментальный Boost.
    """
    if role == ROLE_STRIP:
        return [strip_brightness_frame(level)]
    if dialect not in ("auto", *BRIGHTNESS_DIALECTS.keys()):
        dialect = "auto"
    if dialect != "auto":
        return [_melk_brightness_variant(dialect, level)]
    # Порядок: официальная форма → v04 → классическая → v07. Если прошивка
    # принимает несколько, все они выставляют одно и то же значение.
    return [
        _melk_brightness_variant("official", level),
        _melk_brightness_variant("v04", level),
        _melk_brightness_variant("legacy", level),
        _melk_brightness_variant("v07", level),
    ]


# ---------------------------------------------------------------------------
# Эффекты
# ---------------------------------------------------------------------------


def classic_effect_frame(effect_id: int) -> bytes:
    return bytes([0x7E, 0x00, 0x03, clamp(effect_id, 0, 255), 0x03, 0x00, 0x00, 0x00, 0xEF])


def pattern_frame(pattern_id: int) -> bytes:
    # Symphony / RGBIC-узоры MELK: подтип 0x06.
    return bytes([0x7E, 0x07, 0x03, clamp(pattern_id, 0, 255), 0x06, 0xFF, 0xFF, 0x00, 0xEF])


def mic_effect_frame(effect_id: int) -> bytes:
    return bytes([0x7E, 0x07, 0x03, clamp(effect_id, 0, 255), 0x04, 0xFF, 0xFF, 0x00, 0xEF])


def mic_sensitivity_frame(level: int) -> bytes:
    return bytes([0x7E, 0x07, 0x06, clamp(level, 0, 100), 0xFF, 0xFF, 0xFF, 0x00, 0xEF])


def effect_frames(role: str, kind: str, effect_id: int, speed: int) -> list[bytes]:
    """Кадры выбора эффекта. Для узоров/классики после него повторяем скорость."""
    if kind == "classic":
        return [classic_effect_frame(effect_id), speed_frame(speed)]
    if kind == "pattern":
        return [pattern_frame(effect_id), speed_frame(speed)]
    if kind == "mic":
        return [mic_effect_frame(effect_id)]
    raise ValueError(f"Неизвестный тип эффекта: {kind}")


def split_target(target: str) -> tuple[str, ...]:
    if target == ROLE_BOTH:
        return ROLES
    if target in ROLES:
        return (target,)
    raise ValueError(f"Неизвестная цель: {target}")


def take_compatible_brightness(role: str, value: int) -> int:
    """Сколько от ползунка яркости получит конкретная роль."""
    return min(100, max(0, int(value))) if role == ROLE_STRIP else max(0, min(255, int(value)))


def dedupe_frames(frames: Iterable[bytes]) -> list[bytes]:
    seen: set[bytes] = set()
    out: list[bytes] = []
    for frame in frames:
        if frame not in seen:
            seen.add(frame)
            out.append(frame)
    return out
