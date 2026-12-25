"""Хранение настроек, расписаний и последних выбранных параметров."""

from __future__ import annotations

import copy
import json
import os
import sys
import time
from pathlib import Path
from typing import Any


def data_dir() -> Path:
    override = os.environ.get("ARTISHA_GLOW_DATA")
    if override:
        return Path(override)
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home())
        return Path(base) / "ArtishaGlow"
    return Path.home() / ".artisha_glow"


def resolve_state_path() -> Path:
    """Выбрать доступную для записи папку данных.

    Основное место — %APPDATA%\\ArtishaGlow. Если политика Windows запрещает
    туда запись, приложение автоматически переходит в портативную папку data
    рядом с исполняемым файлом (или в каталог запуска).
    """
    primary = data_dir() / "state.json"
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(sys.argv[0]).resolve().parent
    candidates = [primary, base / "data" / "state.json", Path.cwd() / "artisha_glow_data" / "state.json"]
    seen: set[Path] = set()
    for path in candidates:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            probe = path.parent / ".artisha_glow_write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            return path
        except OSError:
            continue
    return primary


def default_data() -> dict[str, Any]:
    return {
        "version": 1,
        "devices": {
            "strip": {"address": "", "ble_name": "", "model_id": ""},
            "garland": {"address": "", "ble_name": "", "model_id": ""},
        },
        "controls": {
            "strip": {
                "power": False,
                "color": "#63D7FF",
                "brightness": 75,
                "speed": 50,
                "active_effect": None,
            },
            "garland": {
                "power": False,
                "color": "#8FA8FF",
                "brightness": 75,
                "speed": 50,
                "active_effect": None,
                "boost": False,
                "mic_sensitivity": 60,
            },
        },
        "settings": {
            "auto_connect": True,
            "minimize_to_tray": True,
            "autostart": False,
            "brightness_dialect": "auto",
        },
        "favorites": {"strip": [], "garland": []},
        "recents": {"strip": [], "garland": []},
        "schedules": [],
        "quick_timers": [],
        "ui": {
            "window": {"width": 1360, "height": 860},
            "page": "control",
            "selected": "garland",
            "effects_target": "garland",
            "voice_threshold": 55,
        },
    }


def _merge(default: Any, loaded: Any) -> Any:
    if isinstance(default, dict) and isinstance(loaded, dict):
        out = copy.deepcopy(default)
        for key, value in loaded.items():
            if key in default:
                out[key] = _merge(default[key], value)
            else:
                out[key] = value
        return out
    if isinstance(default, list):
        return loaded if isinstance(loaded, list) else copy.deepcopy(default)
    if default is None:
        return loaded
    return loaded if isinstance(loaded, type(default)) else copy.deepcopy(default)


def sanitize_data(data: dict[str, Any]) -> dict[str, Any]:
    """Мягко починить значения, которые могли испортиться в state.json."""
    for role in ("strip", "garland"):
        c = data["controls"][role]
        if not isinstance(c.get("color"), str) or not _is_hex_color(c["color"]):
            c["color"] = "#FFFFFF"
        c["color"] = c["color"].upper()
        c["brightness"] = max(0, min(255, int(c.get("brightness", 75))))
        c["speed"] = max(0, min(100, int(c.get("speed", 50))))
        if role == "strip":
            c["brightness"] = min(100, c["brightness"])
        else:
            c["boost"] = bool(c.get("boost", False))
            if not c["boost"]:
                c["brightness"] = min(100, c["brightness"])
            c["mic_sensitivity"] = max(0, min(100, int(c.get("mic_sensitivity", 60))))
    settings = data["settings"]
    if settings.get("brightness_dialect") not in ("auto", "official", "v04", "legacy", "v07"):
        settings["brightness_dialect"] = "auto"
    if data["ui"].get("selected") not in ("strip", "garland", "both"):
        data["ui"]["selected"] = "garland"
    if data["ui"].get("effects_target") not in ("strip", "garland"):
        data["ui"]["effects_target"] = "garland"
    if data["ui"].get("page") not in ("control", "effects", "schedule", "sensors", "settings"):
        data["ui"]["page"] = "control"
    data["ui"]["voice_threshold"] = max(0, min(100, int(data["ui"].get("voice_threshold", 55))))
    win = data["ui"].get("window", {})
    win["width"] = max(1180, min(3840, int(win.get("width", 1360))))
    win["height"] = max(760, min(2160, int(win.get("height", 860))))
    data["ui"]["window"] = win
    return data


def _is_hex_color(value: str) -> bool:
    s = value.strip()
    return len(s) == 7 and s[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in s[1:])


class Store:
    def __init__(self, path: Path | str | None = None, *, autosave: bool = True):
        self.path = Path(path) if path is not None else data_dir() / "state.json"
        self.autosave = autosave
        self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        defaults = default_data()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data = _merge(defaults, raw)
            else:
                data = defaults
        except FileNotFoundError:
            data = defaults
        except Exception:
            # Повреждённый файл сохраняем рядом — никогда не теряем данные молча.
            try:
                backup = self.path.with_suffix(self.path.suffix + f".broken-{int(time.time())}")
                self.path.replace(backup)
            except OSError:
                pass
            data = defaults
        return sanitize_data(data)

    def save(self) -> None:
        if not self.autosave:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)


def append_session_log(line: str, directory: Path | None = None) -> None:
    """Запись журнала в logs/glow.log с простой ротацией (не критично для UI)."""
    try:
        base = Path(directory) if directory is not None else data_dir()
        logs = base / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        path = logs / "glow.log"
        if path.exists() and path.stat().st_size > 2_000_000:
            old = logs / "glow.old.log"
            if old.exists():
                old.unlink()
            path.replace(old)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass
