"""Каталог эффектов: классические режимы, 234 узора MELK и микрофон."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .protocol import ROLE_GARLAND, ROLE_STRIP


@dataclass(frozen=True)
class EffectInfo:
    key: str
    kind: str
    id: int
    name: str
    name_en: str
    tab: str
    tab_ru: str


@dataclass(frozen=True)
class PatternRecord:
    id: int
    name_en: str
    name_ru: str
    tab: str
    tab_ru: str


# 0x87–0x9C: классические 22 анимации ELK/MELK.
CLASSIC_RAW: list[tuple[int, str, str]] = [
    (0x87, "Прыжки RGB", "Jump RGB"),
    (0x88, "Прыжки 7 цветов", "Jump 7 colors"),
    (0x89, "Переливы RGB", "Crossfade RGB"),
    (0x8A, "Переливы 7 цветов", "Crossfade 7 colors"),
    (0x8B, "Красный перелив", "Crossfade red"),
    (0x8C, "Зелёный перелив", "Crossfade green"),
    (0x8D, "Синий перелив", "Crossfade blue"),
    (0x8E, "Жёлтый перелив", "Crossfade yellow"),
    (0x8F, "Бирюзовый перелив", "Crossfade cyan"),
    (0x90, "Пурпурный перелив", "Crossfade magenta"),
    (0x91, "Белый перелив", "Crossfade white"),
    (0x92, "Красно-зелёный перелив", "Crossfade red-green"),
    (0x93, "Красно-синий перелив", "Crossfade red-blue"),
    (0x94, "Зелёно-синий перелив", "Crossfade green-blue"),
    (0x95, "Мигание 7 цветов", "Blink 7 colors"),
    (0x96, "Красное мигание", "Blink red"),
    (0x97, "Зелёное мигание", "Blink green"),
    (0x98, "Синее мигание", "Blink blue"),
    (0x99, "Жёлтое мигание", "Blink yellow"),
    (0x9A, "Бирюзовое мигание", "Blink cyan"),
    (0x9B, "Пурпурное мигание", "Blink magenta"),
    (0x9C, "Белое мигание", "Blink white"),
]

MIC_RAW: list[tuple[int, str, str]] = [
    (0x80, "Энергия 1", "Energy 1"),
    (0x81, "Ритм 1", "Rhythm 1"),
    (0x82, "Спектр 1", "Spectrum 1"),
    (0x83, "Прокрутка 1", "Scroll 1"),
    (0x84, "Энергия 2", "Energy 2"),
    (0x85, "Ритм 2", "Rhythm 2"),
    (0x86, "Спектр 2", "Spectrum 2"),
    (0x87, "Прокрутка 2", "Scroll 2"),
]


def _load_patterns() -> list[PatternRecord]:
    path = Path(__file__).resolve().parent / "data" / "garland_patterns.json"
    with path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return [PatternRecord(int(x["id"]), x["name_en"], x["name_ru"], x["tab"], x["tab_ru"]) for x in raw]


PATTERNS: list[PatternRecord] = _load_patterns()


def _make_classic() -> list[EffectInfo]:
    return [EffectInfo(f"classic:{i}", "classic", i, ru, en, "classic", "Классика") for i, ru, en in CLASSIC_RAW]


def _make_patterns() -> list[EffectInfo]:
    return [EffectInfo(f"pattern:{p.id}", "pattern", p.id, p.name_ru, p.name_en, p.tab, p.tab_ru) for p in PATTERNS]


def _make_mic() -> list[EffectInfo]:
    return [EffectInfo(f"mic:{i}", "mic", i, ru, en, "mic", "Микрофон") for i, ru, en in MIC_RAW]


CLASSIC_EFFECTS: list[EffectInfo] = _make_classic()
PATTERN_EFFECTS: list[EffectInfo] = _make_patterns()
MIC_EFFECTS: list[EffectInfo] = _make_mic()
ALL_EFFECTS: list[EffectInfo] = CLASSIC_EFFECTS + PATTERN_EFFECTS + MIC_EFFECTS
EFFECTS_BY_KEY: dict[str, EffectInfo] = {e.key: e for e in ALL_EFFECTS}

PATTERN_CATEGORY_ORDER: list[str] = ["Basic", "Trans", "Curtain", "Water", "Flow", "Tail", "Run", "RunBack", "Other"]
PATTERN_CATEGORY_RU: dict[str, str] = {p.tab: p.tab_ru for p in PATTERNS}


def effect_by_key(key: str | None) -> EffectInfo | None:
    if not key:
        return None
    return EFFECTS_BY_KEY.get(key)


def effect_tabs(role: str) -> list[tuple[str, str, int]]:
    """Вкладки библиотеки эффектов для роли: (kind, подпись, количество)."""
    if role == ROLE_STRIP:
        return [("classic", "Классика", len(CLASSIC_EFFECTS))]
    return [
        ("pattern", "Узоры", len(PATTERN_EFFECTS)),
        ("classic", "Классика", len(CLASSIC_EFFECTS)),
        ("mic", "Микрофон", len(MIC_EFFECTS)),
    ]


def effects_for(role: str, kind: str) -> list[EffectInfo]:
    if kind == "pattern":
        return list(PATTERN_EFFECTS)
    if kind == "classic":
        return list(CLASSIC_EFFECTS)
    if kind == "mic" and role == ROLE_GARLAND:
        return list(MIC_EFFECTS)
    return []


def kind_label(kind: str) -> str:
    return {"classic": "Классика", "pattern": "Узор", "mic": "Микрофон"}.get(kind, kind)

