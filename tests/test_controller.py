from datetime import datetime, timedelta, timezone

import pytest

from artisha_glow import catalog, protocol
from artisha_glow.controller import GlowController
from artisha_glow.store import Store


@pytest.fixture
def ctrl(qapp, tmp_path):
    store = Store(tmp_path / "state.json")
    c = GlowController(store, demo=True)
    c.startup()
    yield c
    c.shutdown()


def test_color_power_and_effect_updates(ctrl):
    ctrl.set_selected("garland")
    ctrl.set_power("garland", True)
    ctrl.set_power("strip", True)
    ctrl.set_color("garland", "#00ff00")
    assert ctrl.data["controls"]["garland"]["color"] == "#00FF00"
    assert ctrl.data["controls"]["garland"]["power"] is True
    ctrl.choose_effect("garland", "pattern", 83)
    assert ctrl.data["controls"]["garland"]["active_effect"] == "pattern:83"
    assert ctrl.data["recents"]["garland"][0] == "pattern:83"
    ctrl.choose_effect("garland", "classic", 0x88)
    assert ctrl.data["controls"]["garland"]["active_effect"] == "classic:136"
    assert ctrl.data["controls"]["garland"]["speed"] == 50


def test_brightness_boost_and_scene(ctrl):
    ctrl.set_brightness("both", 150)
    assert ctrl.data["controls"]["strip"]["brightness"] == 100
    assert ctrl.data["controls"]["garland"]["brightness"] == 150
    assert ctrl.data["controls"]["garland"]["boost"] is True
    ctrl.set_boost("garland", False)
    assert ctrl.data["controls"]["garland"]["boost"] is False
    assert ctrl.data["controls"]["garland"]["brightness"] == 100
    ctrl.apply_scene("sunset", "both")
    assert ctrl.data["controls"]["garland"]["color"] == "#FF833D"
    assert ctrl.data["controls"]["strip"]["brightness"] == 70
    assert ctrl.data["controls"]["garland"]["active_effect"] is None
    assert ctrl.data["controls"]["garland"]["boost"] is False


def test_favorites_are_toggled(ctrl):
    key = "pattern:83"
    ctrl.toggle_favorite("garland", key)
    assert key in ctrl.data["favorites"]["garland"]
    ctrl.toggle_favorite("garland", key)
    assert key not in ctrl.data["favorites"]["garland"]


def test_schedule_fires_once_per_occurrence_and_again_next_week(ctrl):
    ctrl.set_power("garland", False)
    dt = datetime(2026, 12, 28, 19, 0, 30, tzinfo=timezone(timedelta(hours=3)))  # понедельник
    sid = ctrl.add_schedule("19:00", [dt.weekday()], "on", "garland")
    assert ctrl.evaluate_schedules(dt, dt.timestamp()) == [
        {"target": "garland", "action": "on", "source": "schedule", "id": sid}
    ]
    assert ctrl.data["controls"]["garland"]["power"] is True
    ctrl.set_power("garland", False)
    assert ctrl.evaluate_schedules(dt + timedelta(seconds=10), (dt + timedelta(seconds=10)).timestamp()) == []
    next_week = dt + timedelta(days=7)
    fired = ctrl.evaluate_schedules(next_week, next_week.timestamp())
    assert len(fired) == 1 and fired[0]["id"] == sid


def test_schedule_catches_up_only_within_grace(ctrl):
    ctrl.set_power("garland", False)
    dt = datetime(2026, 12, 28, 19, 0, tzinfo=timezone(timedelta(hours=3)))
    ctrl.add_schedule("19:00", [dt.weekday()], "on", "garland")
    within = dt + timedelta(minutes=4, seconds=59)
    assert ctrl.evaluate_schedules(within, within.timestamp())
    ctrl.set_power("garland", False)
    ctrl.data["schedules"][0]["last_fired"] = None
    late = dt + timedelta(minutes=5, seconds=1)
    assert ctrl.evaluate_schedules(late, late.timestamp()) == []
    assert ctrl.data["controls"]["garland"]["power"] is False


def test_quick_timer_fires_and_is_removed(ctrl):
    ctrl.set_power("strip", True)
    tid = ctrl.add_quick_timer("strip", "off", 0, seconds=0.1)
    import time

    now = time.time() + 1
    fired = ctrl.evaluate_schedules(datetime.now().astimezone(), now)
    assert any(x["source"] == "quick" and x["id"] == tid for x in fired)
    assert ctrl.data["controls"]["strip"]["power"] is False
    assert ctrl.data["quick_timers"] == []
    assert ctrl.evaluate_schedules(datetime.now().astimezone(), now + 10) == []


def test_changes_are_saved(qapp, tmp_path):
    path = tmp_path / "persist.json"
    store = Store(path)
    c = GlowController(store, demo=True)
    c.startup()
    c.set_color("garland", "#123456")
    c.flush_save()
    c.shutdown()
    again = Store(path)
    assert again.data["controls"]["garland"]["color"] == "#123456"
