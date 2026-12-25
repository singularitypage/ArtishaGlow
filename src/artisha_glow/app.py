"""Точка входа Artisha Glow."""

from __future__ import annotations

import argparse
import ctypes
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication

from . import __version__
from .controller import GlowController
from .store import Store, data_dir, resolve_state_path
from .theme import apply_theme
from .ui.main_window import MainWindow


def _debug(message: str) -> None:
    path = os.environ.get("ARTISHA_GLOW_DEBUG_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(time.strftime("%H:%M:%S ") + message + "\n")
    except Exception:
        pass


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="Artisha Glow", description="Bluetooth-пульт для RGB-ленты и гирлянды")
    parser.add_argument("--minimized", action="store_true", help="запуститься свёрнутым в трей")
    parser.add_argument("--demo", action="store_true", help="демо-режим без Bluetooth (для скриншотов)")
    parser.add_argument("--data-dir", default="", help="альтернативная папка данных")
    parser.add_argument("--ble-helper", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def _populate_demo(store: Store) -> None:
    """Наполнить store правдоподобным состоянием для визуальной демонстрации."""
    data = store.data
    data["devices"] = {
        "strip": {"address": "BE:37:7D:00:2D:5B", "ble_name": "ELK-BLEDOM", "model_id": "ALSP10A37K1R24VD02"},
        "garland": {"address": "BE:69:40:0E:73:23", "ble_name": "MELK-OA10   03", "model_id": "CSZGP10Y69-GRB25"},
    }
    strip = data["controls"]["strip"]
    strip.update({"power": True, "color": "#63D7FF", "brightness": 62, "speed": 46, "active_effect": None})
    garland = data["controls"]["garland"]
    garland.update(
        {
            "power": True,
            "color": "#8FA8FF",
            "brightness": 75,
            "speed": 55,
            "active_effect": "pattern:1",
            "boost": False,
            "mic_sensitivity": 60,
        }
    )
    data["favorites"]["garland"] = ["pattern:1", "pattern:83", "pattern:199", "classic:137"]
    data["favorites"]["strip"] = ["classic:138", "classic:144"]
    data["ui"].update({"selected": "garland", "effects_target": "garland", "page": "control"})
    data["schedules"] = [
        {"id": "demoa001", "time": "19:00", "weekdays": [0, 1, 2, 3, 4], "action": "on", "target": "garland", "enabled": True, "last_fired": None, "created": 0},
        {"id": "demoa002", "time": "23:30", "weekdays": [6], "action": "off", "target": "both", "enabled": True, "last_fired": None, "created": 0},
    ]


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    args = _parse_args(argv)
    _debug(f"main args={args!r} frozen={getattr(sys, 'frozen', False)} exe={sys.executable}")

    if args.ble_helper:
        from .ble_helper import run_ble_helper

        return run_ble_helper()

    if args.data_dir:
        os.environ["ARTISHA_GLOW_DATA"] = str(Path(args.data_dir).expanduser().resolve())
    elif args.demo:
        os.environ["ARTISHA_GLOW_DATA"] = tempfile.mkdtemp(prefix="artisha-glow-demo-")
    _debug(f"data env={os.environ.get('ARTISHA_GLOW_DATA')!r}")

    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Artisha.Glow." + __version__)
        except Exception:
            pass
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Artisha Glow")
    app.setApplicationDisplayName("Artisha Glow")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("Artisha")
    apply_theme(app)

    icon_path = Path(__file__).resolve().parent / "assets" / "app.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    if args.demo:
        # Демо никогда не пишет в постоянные данные пользователя.
        store = Store(Path(os.environ["ARTISHA_GLOW_DATA"]) / "state.json", autosave=False)
        _populate_demo(store)
    else:
        store = Store(resolve_state_path())
    _debug(f"store.path={store.path} data_dir={data_dir()} autosave={store.autosave}")

    controller = GlowController(store, demo=args.demo)
    window = MainWindow(controller, startup_minimized=args.minimized)
    _debug("main window created")
    app.aboutToQuit.connect(controller.shutdown)
    def _startup():
        _debug("startup timer fired")
        try:
            controller.startup()
            _debug("controller.startup returned")
        except BaseException:
            _debug("controller.startup EXC\n" + traceback.format_exc())

    QTimer.singleShot(220, _startup)
    window.raise_()
    if window.isVisible():
        window.activateWindow()
    rc = app.exec()
    _debug(f"app.exec returned {rc}")
    controller.shutdown()
    return int(rc)


if __name__ == "__main__":
    raise SystemExit(main())
