import os
import subprocess

WINDOWS_APPS = {
    "calculator": r"C:\Windows\System32\calc.exe",
    "notepad": r"C:\Windows\System32\notepad.exe",
    "paint": r"C:\Windows\System32\mspaint.exe",
}

# On Windows 10/11, Calculator (and sometimes Paint) are Store apps whose
# real process name differs from the launcher, so several names are tried.
PROCESS_NAMES = {
    "calculator": ["CalculatorApp.exe", "Calculator.exe", "calc.exe"],
    "notepad": ["notepad.exe"],
    "paint": ["mspaint.exe", "mspaintapp.exe"],
}

NOT_FOUND = 128      # taskkill exit code when the process is not running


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

def _taskkill(process, force):
    cmd = ["taskkill", "/im", process] + (["/f"] if force else [])
    return subprocess.run(cmd, capture_output=True, text=True)

def close_app(name: str):
    warning = _windows_only()
    if warning:
        return warning
    candidates = PROCESS_NAMES.get(name.lower())
    if not candidates:
        return f"I don't know how to close {name}."

    for process in candidates:
        # 1st try: polite close (an app with unsaved work can ask to save)
        result = _taskkill(process, force=False)
        if result.returncode == 0:
            return f"Closed {name}."
        # running but would not close politely -> force it
        if result.returncode != NOT_FOUND:
            if _taskkill(process, force=True).returncode == 0:
                return f"Closed {name}."
    return f"{name} was not running or could not be closed."
