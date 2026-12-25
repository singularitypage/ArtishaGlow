"""Чистые функции расписаний и обратного отсчёта (без Qt и BLE)."""

from __future__ import annotations

from datetime import datetime, time as dtime, timedelta

WEEKDAY_SHORT = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
WEEKDAY_FULL = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
ALL_DAYS = (0, 1, 2, 3, 4, 5, 6)


def normalize_days(days: list[int] | tuple[int, ...]) -> list[int]:
    return sorted({int(d) for d in days if 0 <= int(d) <= 6})


def days_label(days: list[int]) -> str:
    ds = set(normalize_days(days))
    if ds == set(ALL_DAYS):
        return "Каждый день"
    if ds == {0, 1, 2, 3, 4}:
        return "Будни"
    if ds == {5, 6}:
        return "Выходные"
    if not ds:
        return "Дни не выбраны"
    return ", ".join(WEEKDAY_SHORT[d] for d in sorted(ds))


def parse_hhmm(value: str) -> tuple[int, int]:
    hh, mm = value.split(":", 1)
    h, m = int(hh), int(mm)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError("Некорректное время")
    return h, m


def _candidate(day, hhmm: str, tzinfo) -> datetime:
    h, m = parse_hhmm(hhmm)
    return datetime.combine(day, dtime(h, m), tzinfo=tzinfo)


def next_occurrence(schedule: dict, now: datetime) -> datetime | None:
    """Ближайшее будущее срабатывание (строго после now) или None."""
    if not schedule.get("enabled", True):
        return None
    days = set(normalize_days(schedule.get("weekdays", [])))
    if not days:
        return None
    tz = now.tzinfo
    for delta in range(0, 8):
        day = (now + timedelta(days=delta)).date()
        if day.weekday() in days:
            dt = _candidate(day, schedule["time"], tz)
            if dt > now:
                return dt
    return None


def occurrence_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M")


def latest_due_occurrence(schedule: dict, now: datetime, grace_seconds: int = 300) -> datetime | None:
    """Последнее наступившее срабатывание не старше grace (на случай сна/паузы)."""
    days = set(normalize_days(schedule.get("weekdays", [])))
    if not days:
        return None
    tz = now.tzinfo
    for delta in range(0, 3):
        day = (now - timedelta(days=delta)).date()
        if day.weekday() not in days:
            continue
        dt = _candidate(day, schedule["time"], tz)
        age = (now - dt).total_seconds()
        if 0 <= age <= grace_seconds:
            return dt
    return None


def format_next_run(dt: datetime | None, now: datetime) -> str:
    if dt is None:
        return "Пауза"
    same_day = dt.date() == now.date()
    tomorrow = (now + timedelta(days=1)).date()
    hm = dt.strftime("%H:%M")
    if same_day:
        return f"Сегодня, {hm}"
    if dt.date() == tomorrow:
        return f"Завтра, {hm}"
    return f"{WEEKDAY_SHORT[dt.weekday()]}, {dt.day:02d}.{dt.month:02d} · {hm}"


def format_countdown(seconds: float) -> str:
    s = max(0, int(seconds))
    if s >= 3600:
        return f"{s // 3600} ч {s % 3600 // 60:02d} мин"
    if s >= 60:
        return f"{s // 60} мин {s % 60:02d} с"
    return f"{s} с"


def format_clock(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"

