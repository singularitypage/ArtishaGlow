"""Сгенерировать скриншоты интерфейса в demo-режиме (без Bluetooth)."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from artisha_glow.app import _populate_demo
from artisha_glow.controller import GlowController
from artisha_glow.store import Store
from artisha_glow.theme import apply_theme
from artisha_glow.ui.main_window import MainWindow
from artisha_glow.ui.schedule_page import ScheduleDialog


def main() -> int:
    app = QApplication([])
    apply_theme(app)
    store = Store(Path(tempfile.mkdtemp(prefix="glow-shots-")) / "state.json")
    _populate_demo(store)
    ctrl = GlowController(store, demo=True)
    win = MainWindow(ctrl, startup_minimized=False)
    ctrl.startup()
    win.show()
    QTest.qWait(350)

    out = ROOT / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)

    def save(name: str) -> None:
        QTest.qWait(160)
        win.grab().save(str(out / name))
        print("saved", name)

    win.show_page("control")
    save("control.png")

    ctrl.set_boost("garland", True)
    ctrl.set_brightness("garland", 155)
    save("boost.png")
    ctrl.set_boost("garland", False)
    ctrl.set_brightness("garland", 75)

    win.show_page("effects")
    save("effects.png")

    # Чуть больше примеров в журнале для страницы настроек.
    ctrl.set_color("garland", "#8FA8FF")
    ctrl.toggle_favorite("garland", "pattern:229")
    ctrl.add_quick_timer("garland", "off", 45)
    win.show_page("schedule")
    win.toast.hide()
    QTest.qWait(120)
    save("schedule.png")

    win.show_page("sensors")
    save("sensors.png")
    # Не светим именем реального микрофона в публичной документации.
    sp = win.sensors_page
    sp.input_select.set_options([("demo", "★ Микрофон компьютера · Windows WASAPI")])
    sp.input_select.setEnabled(True)
    sp.capture_btn.setEnabled(True)
    save("sensors.png")

    win.show_page("settings")
    save("settings.png")

    dlg = ScheduleDialog(ctrl, default_target="both", parent=win)
    dlg.show()
    QTest.qWait(180)
    dlg.grab().save(str(out / "schedule-dialog.png"))
    print("saved schedule-dialog.png")
    dlg.close()

    win.show_page("control")
    QTest.qWait(100)
    ctrl.shutdown()
    win._quitting = True
    win.close()
    app.processEvents()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
