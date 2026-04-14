from __future__ import annotations

import platform
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path

from nova.memory import add_log

SAFE_APPS = {
    "notepad": ["notepad"] if platform.system() == "Windows" else ["gedit"],
    "vscode": ["code"],
    "chrome": ["google-chrome"] if platform.system() != "Windows" else ["cmd", "/c", "start", "chrome"],
}


def open_app(app_name: str) -> str:
    key = app_name.lower().strip()
    if key not in SAFE_APPS:
        msg = f"Blocked app request: {app_name}"
        add_log("warning", msg)
        return msg

    cmd = SAFE_APPS[key]
    try:
        subprocess.Popen(cmd)  # nosec B603,B607
        msg = f"Opened app: {key}"
        add_log("info", msg)
        return msg
    except Exception as exc:  # pragma: no cover
        msg = f"Failed opening {key}: {exc}"
        add_log("error", msg)
        return msg


def open_website(url: str) -> str:
    webbrowser.open(url)
    msg = f"Opened website: {url}"
    add_log("info", msg)
    return msg


def create_text_note(filename: str, content: str) -> str:
    notes_dir = Path("notes")
    notes_dir.mkdir(exist_ok=True)
    safe_name = "".join(ch for ch in filename if ch.isalnum() or ch in ("-", "_"))
    if not safe_name:
        safe_name = "note"
    target = notes_dir / f"{safe_name}.txt"
    target.write_text(content, encoding="utf-8")
    msg = f"Saved note to {target}"
    add_log("info", msg)
    return msg


def set_volume(direction: str) -> str:
    direction = direction.lower().strip()
    try:
        import pyautogui  # imported lazily to avoid import failures in headless envs

        if direction == "up":
            pyautogui.press("volumeup")
        elif direction == "down":
            pyautogui.press("volumedown")
        elif direction == "mute":
            pyautogui.press("volumemute")
        else:
            return "Invalid volume direction. Use up/down/mute"
        msg = f"Volume changed: {direction}"
        add_log("info", msg)
        return msg
    except Exception as exc:
        msg = f"Volume control unavailable: {exc}"
        add_log("warning", msg)
        return msg


def take_screenshot() -> str:
    shots_dir = Path("screenshots")
    shots_dir.mkdir(exist_ok=True)
    name = f"shot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    path = shots_dir / name

    try:
        import pyautogui

        image = pyautogui.screenshot()
        image.save(path)
        msg = f"Screenshot saved: {path}"
        add_log("info", msg)
        return msg
    except Exception as exc:
        msg = f"Screenshot unavailable: {exc}"
        add_log("warning", msg)
        return msg


def list_directory(path: str) -> list[str]:
    target = Path(path).resolve()
    if not target.exists() or not target.is_dir():
        return ["Path not found or not a directory"]
    items = sorted(p.name for p in target.iterdir())
    add_log("info", f"Listed directory: {target}")
    return items[:200]
