import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLabel

from artisha_glow import catalog
from artisha_glow.app import _populate_demo
from artisha_glow.controller import GlowController
from artisha_glow.store import Store
from artisha_glow.ui.main_window import MainWindow
from artisha_glow.ui.schedule_page import ScheduleDialog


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


def test_control_page_reflects_and_drives_state(ui):
    ctrl, win, qapp = ui
    page = win.control_page
    assert page.title_label.text() == "Гирлянда"
    assert page.brightness_slider.value() == 75

    page.picker.set_color("#00FF00", emit=True)
    assert ctrl.data["controls"]["garland"]["color"] == "#00FF00"
    assert page.picker.hex_color() == "#00FF00"

    page._on_swatch("#4DE3B0")
    assert ctrl.data["controls"]["garland"]["color"] == "#4DE3B0"

    page.brightness_slider.setValue(50)
    assert ctrl.data["controls"]["garland"]["brightness"] == 50
    assert page.value_label.text() == "50"

    page.boost_switch.setChecked(True)
    qapp.processEvents()
    assert ctrl.data["controls"]["garland"]["boost"] is True
    assert page.brightness_slider.maximum() == 255
    assert page.brightness_slider.value() == 130
    assert page.unit_label.text() == "BOOST"

    page.brightness_slider.setValue(180)
    assert ctrl.data["controls"]["garland"]["brightness"] == 180
    assert page.value_label.text() == "180"

    page.boost_switch.setChecked(False)
    qapp.processEvents()
    assert ctrl.data["controls"]["garland"]["boost"] is False
    assert ctrl.data["controls"]["garland"]["brightness"] == 100
    assert page.brightness_slider.maximum() == 100

    # combined mode: Boost applies only to garland, strip is safely clamped to 100
    win.sidebar.combined_card.clicked.emit()
    qapp.processEvents()
    assert ctrl.ui["selected"] == "both"
    assert page.title_label.text() == "Обе вместе"
    ctrl.set_boost("both", True)
    ctrl.set_brightness("both", 160)
    qapp.processEvents()
    assert ctrl.data["controls"]["strip"]["brightness"] == 100
    assert ctrl.data["controls"]["garland"]["brightness"] == 160
    assert page.value_label.text() == "160"

    # power button drives both connected roles
    ctrl.set_power("both", False)
    qapp.processEvents()
    assert ctrl.data["controls"]["garland"]["power"] is False
    page.power_btn.click()
    qapp.processEvents()
    assert ctrl.data["controls"]["garland"]["power"] is True
    assert ctrl.data["controls"]["strip"]["power"] is True


def test_effect_search_tabs_favorites_and_device_switch(ui):
    ctrl, win, qapp = ui
    win.show_page("effects")
    ep = win.effects_page
    assert ep._role == "garland" and ep._tab == "pattern"
    assert len(ep._cards) == 234

    ep.tabs._buttons["classic"].click()
    qapp.processEvents()
    assert ep._tab == "classic"
    assert len(ep._cards) == 22

    ep.search.setText("мигание")
    QTest.qWait(180)
    expected = [e for e in catalog.CLASSIC_EFFECTS if "мигание" in e.name.lower()]
    assert len(ep._cards) == len(expected) > 0
    assert ep.count_label.text().startswith("Показано")

    first_key = next(iter(ep._cards))
    ep._on_card_chosen(first_key)
    qapp.processEvents()
    assert ctrl.data["controls"]["garland"]["active_effect"] == first_key
    assert any(c.active_badge.isVisible() for c in ep._cards.values())

    card = ep._cards[first_key]
    card.star.click()
    qapp.processEvents()
    assert first_key in ctrl.data["favorites"]["garland"]
    assert card.star.isChecked()

    ep.fav_btn.setChecked(True)
    qapp.processEvents()
    assert ep._favorites_only
    assert list(ep._cards) and all(k in ctrl.data["favorites"]["garland"] for k in ep._cards)

    # новая карточка из выбранного (уже отфильтрованного) списка
    ep.search.setText("")
    ep.fav_btn.setChecked(False)
    QTest.qWait(180)
    ep.role_control._buttons["strip"].click()
    qapp.processEvents()
    assert ep._role == "strip"
    assert ctrl.ui["effects_target"] == "strip"
    assert ep._tab == "classic" and len(ep._cards) == 22
    assert not ep.category_select.isVisible()


def test_schedule_page_and_schedule_dialog(ui):
    ctrl, win, qapp = ui
    win.show_page("schedule")
    sp = win.schedule_page

    sp.quick_action.set_value("off", emit=False)
    sp.quick_target.set_value("garland", emit=False)
    sp.duration.setValue(5)
    sp._start_quick_timer()
    qapp.processEvents()
    assert len(ctrl.data["quick_timers"]) == 1
    q = ctrl.data["quick_timers"][0]
    assert q["target"] == "garland" and q["action"] == "off"
    assert q["id"] in sp._quick_rows

    ctrl.add_schedule("08:15", [0, 1, 2, 3, 4], "on", "strip")
    qapp.processEvents()
    texts = [lbl.text() for lbl in sp.schedule_host.findChildren(QLabel)]
    assert "08:15" in texts
    assert "Будни" in texts

    dlg = ScheduleDialog(ctrl, default_target="garland", parent=win)
    assert dlg.target_control.value() == "garland"
    assert dlg.action_control.value() == "on"
    assert dlg.values()["weekdays"] == list(range(7))
    dlg._set_days((0, 1, 2, 3, 4))
    dlg.hour_spin.setValue(21)
    dlg.minute_spin.setValue(45)
    dlg.action_control.set_value("off", emit=False)
    dlg.target_control.set_value("both", emit=False)
    dlg._on_save()
    assert dlg.result() == QDialog.DialogCode.Accepted
    v = dlg.values()
    assert v == {"time": "21:45", "weekdays": [0, 1, 2, 3, 4], "action": "off", "target": "both"}
    dlg.close()


def test_settings_switches_dialect_and_raw_console(ui):
    ctrl, win, qapp = ui
    win.show_page("settings")
    sp = win.settings_page

    sp.auto_connect_sw.setChecked(False)
    qapp.processEvents()
    assert ctrl.settings["auto_connect"] is False
    sp.auto_connect_sw.setChecked(True)

    sp.dialect_select.set_value("legacy", emit=True)
    qapp.processEvents()
    assert ctrl.settings["brightness_dialect"] == "legacy"
    sp.dialect_select.set_value("auto", emit=True)

    sp.raw_target.set_value("garland", emit=False)
    sp.raw_input.setText("zz")
    sp._send_raw()
    assert sp.raw_status.isVisible()
    assert "шестнадцатеричных" in sp.raw_status.text()

    sp.raw_input.setText("7e 00 05 03 ff 8c 1a 00 ef")
    sp._send_raw()
    assert "Отправлено: 9 байт" in sp.raw_status.text()
    assert "TX · Гирлянда · Raw HEX" in sp.log_view.toPlainText()


def test_window_pages_switch_and_all_buttons_exist(ui):
    ctrl, win, qapp = ui
    for page in ("control", "effects", "schedule", "sensors", "settings"):
        win.show_page(page)
        qapp.processEvents()
        assert win.stack.currentWidget() is win._page_widgets[page]
        assert ctrl.ui["page"] == page
