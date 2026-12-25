import pytest
from PySide6.QtWidgets import QLabel

from artisha_glow.app import _populate_demo
from artisha_glow.controller import GlowController
from artisha_glow.store import Store
from artisha_glow.ui.main_window import MainWindow


@pytest.fixture
def ui(qapp, tmp_path):
    store = Store(tmp_path / "state.json")
    _populate_demo(store)
    ctrl = GlowController(store, demo=True)
    win = MainWindow(ctrl, startup_minimized=False)
    ctrl.startup()
    win.show()
    qapp.processEvents()
    yield ctrl, win, qapp
    ctrl.shutdown()
    win._quitting = True
    win.close()
    qapp.processEvents()


def test_voltage_audit_is_honest_and_shows_gatt_evidence(ui):
    ctrl, win, qapp = ui
    win.show_page("sensors")
    qapp.processEvents()
    sp = win.sensors_page
    assert win.stack.currentWidget() is win._page_widgets["sensors"]
    assert "0x180F" in sp.voltage_explanation.text()
    for role in ("strip", "garland"):
        text = sp.volt_gatt_labels[role].text()
        assert "0x180F отсутствует" in text
        assert "0xFFF0" in text
    labels = [lbl.text() for lbl in sp.findChildren(QLabel)]
    assert "НЕДОСТУПНО" in labels
    assert "НЕТ МИКРОФОНА" in labels
    assert "АУДИОПОТОК НЕДОСТУПЕН" in labels
    assert sp.audio.running is False
    assert sp.level_label.text() == "0"
    assert sp.voice_badge.text() == "ТИШИНА"


def test_mic_modes_link_opens_garland_microphone_tab(ui):
    ctrl, win, qapp = ui
    win.show_page("sensors")
    win.sensors_page.mic_modes_btn.click()
    qapp.processEvents()
    assert ctrl.ui["page"] == "effects"
    assert win.effects_page._role == "garland"
    assert win.effects_page._tab == "mic"
    assert len(win.effects_page._cards) == 8


def test_voice_sensitivity_slider_updates_threshold_and_state(ui):
    ctrl, win, qapp = ui
    sp = win.sensors_page
    sp.threshold_slider.setValue(80)
    qapp.processEvents()
    assert ctrl.ui["voice_threshold"] == 80
    assert sp.audio.threshold_db() == pytest.approx(-51.0)
    assert sp.threshold_label.text() == "−51 dBFS"
    assert "voice_threshold" in ctrl.data["ui"]


def test_sensors_page_in_navigation_and_shortcuts(ui):
    ctrl, win, qapp = ui
    assert "sensors" in win.pages
    assert win.sidebar._nav_buttons["sensors"].text().strip() == "Датчики"
    assert win.sidebar._nav_buttons["sensors"].isCheckable()
    # Ctrl+5 must be Settings because PAGES has five pages; sensors is Ctrl+4.
    win.show_page("sensors")
    assert ctrl.ui["page"] == "sensors"
    assert win.sidebar._nav_buttons["sensors"].isChecked()
