import pytest

from artisha_glow import catalog, protocol as p


def test_strip_known_frames():
    assert p.power_frame(True).hex() == "7e0004f00001ff00ef"
    assert p.power_frame(False).hex() == "7e0004000000ff00ef"
    assert p.color_frame(255, 140, 26).hex() == "7e000503ff8c1a00ef"
    assert p.strip_brightness_frame(50).hex() == "7e00013200000000ef"
    assert p.speed_frame(40).hex() == "7e00022800000000ef"
    assert p.classic_effect_frame(0x88).hex() == "7e00038803000000ef"


def test_garland_pattern_and_mic_frames():
    assert p.pattern_frame(1).hex() == "7e07030106ffff00ef"
    assert p.pattern_frame(0xD4).hex() == "7e0703d406ffff00ef"
    assert p.mic_effect_frame(0x82).hex() == "7e07038204ffff00ef"
    assert p.mic_sensitivity_frame(100).hex() == "7e070664ffffff00ef"
    assert p.MELK_HANDSHAKE[0].hex() == "7e0783"
    assert p.MELK_HANDSHAKE[1].hex() == "7e0404"


def test_strip_brightness_is_clamped_to_hundred():
    assert p.brightness_frames("strip", 255) == [p.strip_brightness_frame(100)]
    assert p.brightness_frames("strip", -3) == [p.strip_brightness_frame(0)]


def test_melk_brightness_auto_contains_all_known_dialects():
    frames = p.brightness_frames("garland", 130, "auto")
    assert len(frames) == 4
    assert len(set(frames)) == 4
    assert all(f[3] == 130 and f[0] == 0x7E and f[-1] == 0xEF for f in frames)
    assert p.brightness_frames("garland", 130, "official") == [bytes.fromhex("7e04018201ff0201ef")]
    assert p.brightness_frames("garland", 130, "v04") == [bytes.fromhex("7e040182ff00ff00ef")]
    assert p.brightness_frames("garland", 130, "legacy") == [bytes.fromhex("7e00018200000000ef")]
    assert p.brightness_frames("garland", 130, "v07") == [bytes.fromhex("7e070182ffffff00ef")]


def test_large_value_is_passed_raw_for_boost():
    frames = p.brightness_frames("garland", 255, "auto")
    assert [f[3] for f in frames] == [255, 255, 255, 255]


def test_classification_by_advertised_name():
    assert p.classify_ble_name("MELK-OA10   03") == "garland"
    assert p.classify_ble_name("  ELK-BLEDOM       ") == "strip"
    assert p.classify_ble_name("ELK-BLEDOM07") == "strip"
    assert p.classify_ble_name("MELK-OG10") is None
    assert p.classify_ble_name("") is None


def test_parse_hex_accepts_common_notation_and_rejects_bad_input():
    assert p.parse_hex("7e 00 05 03 ff 8c 1a 00 ef") == bytes.fromhex("7e000503ff8c1a00ef")
    assert p.parse_hex("0x7E:00-05") == bytes.fromhex("7e0005")
    for bad in ("", "7e0", "zz", "7e 0g", "00" * 257):
        with pytest.raises(ValueError):
            p.parse_hex(bad)


def test_catalog_has_expected_sizes_and_unique_keys():
    assert len(catalog.CLASSIC_EFFECTS) == 22
    assert len(catalog.PATTERN_EFFECTS) == 234
    assert len(catalog.MIC_EFFECTS) == 8
    assert len({e.key for e in catalog.ALL_EFFECTS}) == 264
    assert len({p.id for p in catalog.PATTERNS}) == 234
    assert catalog.effect_tabs("strip")[0][0] == "classic"
    assert [k for k, _, _ in catalog.effect_tabs("garland")] == ["pattern", "classic", "mic"]
    assert all(p.name_ru.strip() and p.tab_ru.strip() for p in catalog.PATTERNS)


def test_effect_frames_include_speed():
    frames = p.effect_frames("garland", "pattern", 83, 55)
    assert frames[0] == p.pattern_frame(83)
    assert frames[1] == p.speed_frame(55)
    assert len(p.effect_frames("garland", "mic", 0x82, 55)) == 1
