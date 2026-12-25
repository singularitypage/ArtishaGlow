from datetime import datetime, timedelta, timezone

from artisha_glow import scheduler

TZ = timezone(timedelta(hours=3))


def test_days_label_and_normalization():
    assert scheduler.days_label(list(range(7))) == "Каждый день"
    assert scheduler.days_label([4, 0, 1, 2, 3, 0]) == "Будни"
    assert scheduler.days_label([6, 5]) == "Выходные"
    assert scheduler.days_label([1, 3]) == "Вт, Чт"
    assert scheduler.normalize_days([9, -1, 2, 2]) == [2]


def test_next_occurrence_same_day_and_next_week():
    day = datetime(2026, 12, 23, 18, 59, tzinfo=TZ)
    sched = {"time": "19:00", "weekdays": [day.weekday()], "enabled": True}
    assert scheduler.next_occurrence(sched, day) == datetime(2026, 12, 23, 19, 0, tzinfo=TZ)
    after = datetime(2026, 12, 23, 19, 0, 1, tzinfo=TZ)
    assert scheduler.next_occurrence(sched, after) == datetime(2026, 12, 30, 19, 0, tzinfo=TZ)
    assert scheduler.next_occurrence({**sched, "enabled": False}, day) is None
    assert scheduler.next_occurrence({**sched, "weekdays": []}, day) is None


def test_next_occurrence_respects_weekday_subset():
    now = datetime(2026, 12, 23, 12, 0, tzinfo=TZ)  # среда
    sched = {"time": "19:00", "weekdays": [0, 4], "enabled": True}  # Пн, Пт
    nxt = scheduler.next_occurrence(sched, now)
    assert nxt is not None and nxt.weekday() in (0, 4)
    assert nxt.time().hour == 19 and nxt > now
    assert (nxt - now).days <= 4


def test_latest_due_occurrence_grace_and_dedup_key():
    now = datetime(2026, 12, 23, 19, 4, 30, tzinfo=TZ)
    sched = {"time": "19:00", "weekdays": [now.weekday()], "enabled": True}
    due = scheduler.latest_due_occurrence(sched, now, 300)
    assert due == datetime(2026, 12, 23, 19, 0, tzinfo=TZ)
    assert scheduler.latest_due_occurrence(sched, now, 60) is None
    assert scheduler.occurrence_key(due) == "2026-12-23T19:00"
    before = datetime(2026, 12, 23, 18, 59, 59, tzinfo=TZ)
    assert scheduler.latest_due_occurrence(sched, before, 300) is None


def test_format_helpers():
    now = datetime(2026, 12, 23, 12, 0, tzinfo=TZ)
    assert scheduler.format_next_run(datetime(2026, 12, 23, 19, 0, tzinfo=TZ), now) == "Сегодня, 19:00"
    assert scheduler.format_next_run(datetime(2026, 12, 24, 7, 5, tzinfo=TZ), now) == "Завтра, 07:05"
    assert scheduler.format_next_run(None, now) == "Пауза"
    assert scheduler.format_countdown(59) == "59 с"
    assert scheduler.format_countdown(125) == "2 мин 05 с"
    assert scheduler.format_clock(3661) == "01:01:01"
