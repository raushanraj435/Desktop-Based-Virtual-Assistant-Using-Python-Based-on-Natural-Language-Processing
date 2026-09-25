import os
import subprocess
import sys

WINDOWS_APPS = {
    "calculator": r"C:\Windows\System32\calc.exe",
    "notepad": r"C:\Windows\System32\notepad.exe",
    "paint": r"C:\Windows\System32\mspaint.exe",
}

def _windows_only():
    if os.name != "nt":
        return "Desktop application control is currently configured for Windows."

def open_app(name: str):
    warning = _windows_only()
    if warning:
        return warning
    path = WINDOWS_APPS.get(name.lower())
    if not path:
        return f"I don't know how to open {name}."
    try:
        os.startfile(path)
        return f"Opening {name}."
    except OSError as exc:
        return f"I could not open {name}: {exc}"

def close_app(name: str):
    warning = _windows_only()
    if warning:
        return warning
    process = {
        "calculator": "calc.exe",
        "notepad": "notepad.exe",
        "paint": "mspaint.exe"
    }.get(name.lower())
    if not process:
        return f"I don't know how to close {name}."
    completed = subprocess.run(
        ["taskkill", "/f", "/im", process],
        capture_output=True,
        text=True
    )
    if completed.returncode == 0:
        return f"Closed {name}."
    return f"{name} was not running or could not be closed."
