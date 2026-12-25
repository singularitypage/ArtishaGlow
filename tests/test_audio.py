import array

from artisha_glow.audio import MicrophoneMonitor, pcm_level


def test_pcm_level_silence_is_zero():
    db, level, peak = pcm_level(bytes(2048))
    assert db == -120.0
    assert level == 0.0
    assert peak == -120.0


def test_pcm_level_tone_reports_db_and_peak():
    raw = array.array("h", [1000, -1000] * 512).tobytes()
    db, level, peak = pcm_level(raw)
    assert -32.0 < db < -29.0
    assert 45.0 < level < 53.0
    assert -32.0 < peak < -29.0


def test_monitor_threshold_and_voice_detection(qapp):
    monitor = MicrophoneMonitor()
    monitor.set_threshold_db(-35.0)
    raw = array.array("h", [1000, -1000] * 512).tobytes()
    monitor._on_audio(raw, 1024, None, None)
    lv = monitor.read_level()
    assert lv["running"] is False
    assert lv["voice"] is True
    assert lv["level"] > 0
    # тихий сигнал ниже порога не должен давать «голос»
    monitor.set_threshold_db(-10.0)
    raw_quiet = array.array("h", [20, -20] * 512).tobytes()
    monitor._on_audio(raw_quiet, 1024, None, None)
    lv2 = monitor.read_level()
    assert lv2["db"] < lv["db"]
    monitor.stop()


def test_threshold_clamped_and_audio_errors_are_human_readable(qapp):
    monitor = MicrophoneMonitor()
    monitor.set_threshold_db(-500)
    assert monitor.threshold_db() == -70.0
    monitor.set_threshold_db(0)
    assert monitor.threshold_db() == -10.0
    from artisha_glow.audio import friendly_audio_error

    assert "Конфиденциальность" in friendly_audio_error("Permission denied")
    assert "Микрофон" in friendly_audio_error("Invalid device")
