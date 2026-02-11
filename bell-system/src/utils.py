from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAY_INDEX = {name: idx for idx, name in enumerate(WEEKDAYS)}


def resource_path(relative: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path.cwd()))
    return (base / relative).resolve()


def now_time_string() -> str:
    return datetime.now().strftime("%H:%M:%S")


def now_weekday_tag() -> str:
    return WEEKDAYS[datetime.now().weekday()]


def validate_hhmm(text: str) -> bool:
    try:
        datetime.strptime(text, "%H:%M")
        return True
    except ValueError:
        return False


def ensure_windows_autostart(enabled: bool, app_name: str, launch_script: str) -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "Autostart currently supported on Windows only."

    try:
        import winreg  # type: ignore

        key_path = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, launch_script)
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
        return True, "Autostart setting updated."
    except Exception as err:  # pragma: no cover - platform specific
        return False, f"Failed to update autostart: {err}"
