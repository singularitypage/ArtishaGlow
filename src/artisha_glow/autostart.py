"""Автозапуск Artisha Glow при входе в Windows (HKCU\\...\\Run)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    import winreg  # type: ignore
except ImportError:  # pragma: no cover
    winreg = None  # type: ignore

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "ArtishaGlow"


def launch_command(minimized: bool = True) -> str:
    exe = Path(sys.executable)
    if getattr(sys, "frozen", False):
        command = f'"{exe}"'
    else:
        entry = Path(sys.argv[0]).resolve()
        command = f'"{exe}" "{entry}"'
    if minimized:
        command += " --minimized"
    return command


def is_autostart_enabled() -> bool:
    if winreg is None or os.name != "nt":
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, VALUE_NAME)
            return bool(value)
    except OSError:
        return False


def set_autostart(enabled: bool, minimized: bool = True) -> None:
    if winreg is None or os.name != "nt":
        raise RuntimeError("Автозапуск поддерживается только в Windows")
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, launch_command(minimized))
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
