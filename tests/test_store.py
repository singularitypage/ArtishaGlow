import json

from artisha_glow.store import Store, append_session_log, default_data, sanitize_data


def test_store_roundtrip_and_defaults(tmp_path):
    path = tmp_path / "state.json"
    store = Store(path)
    assert store.data["settings"]["auto_connect"] is True
    store.data["controls"]["strip"]["color"] = "#123ABC"
    store.data["schedules"].append({"id": "x", "time": "19:00", "weekdays": [0], "action": "on", "target": "strip", "enabled": True})
    store.save()
    assert path.exists()
    again = Store(path)
    assert again.data["controls"]["strip"]["color"] == "#123ABC"
    assert again.data["schedules"][0]["id"] == "x"
    # отсутствующие новые поля добавляются из значений по умолчанию
    assert "quick_timers" in again.data


def test_corrupt_file_is_backed_up_and_defaults_used(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("{not valid json", encoding="utf-8")
    store = Store(path)
    assert store.data["settings"]["brightness_dialect"] == "auto"
    backups = list(tmp_path.glob("state.json.broken-*"))
    assert len(backups) == 1


def test_sanitize_clamps_and_fixes_bad_values():
    data = default_data()
    data["controls"]["strip"]["brightness"] = 150
    data["controls"]["strip"]["color"] = "not-a-color"
    data["controls"]["garland"]["brightness"] = 999
    data["controls"]["garland"]["boost"] = False
    data["controls"]["garland"]["speed"] = -10
    data["settings"]["brightness_dialect"] = "weird"
    data["ui"]["selected"] = "nope"
    data["ui"]["window"] = {"width": 10, "height": 10}
    sanitize_data(data)
    assert data["controls"]["strip"]["brightness"] == 100
    assert data["controls"]["strip"]["color"] == "#FFFFFF"
    assert data["controls"]["garland"]["brightness"] == 100
    assert data["controls"]["garland"]["speed"] == 0
    assert data["settings"]["brightness_dialect"] == "auto"
    assert data["ui"]["selected"] == "garland"
    assert data["ui"]["window"]["width"] == 1180


def test_session_log_is_appended(tmp_path):
    append_session_log("hello", tmp_path)
    append_session_log("world", tmp_path)
    text = (tmp_path / "logs" / "glow.log").read_text(encoding="utf-8")
    assert "hello" in text and "world" in text
