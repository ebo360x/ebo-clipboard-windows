"""تشغيل ebo clipboard مع ويندوز (مفتاح Run في الريجستري بتاع المستخدم الحالي)."""
import os
import sys

STARTUP_FLAG = "--startup"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE_NAME = "ebo clipboard"


def supported():
    return sys.platform == "win32"


def command():
    """الأمر اللي ويندوز هيشغّله: الـ exe، أو pythonw + main.py لو شغالين من الكود."""
    if getattr(sys, "frozen", False):
        parts = [os.path.abspath(sys.executable)]
    else:
        python = os.path.abspath(sys.executable)
        pythonw = os.path.join(os.path.dirname(python), "pythonw.exe")
        if os.path.isfile(pythonw):
            python = pythonw
        main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
        parts = [python, main_py]
    return " ".join(f'"{part}"' for part in parts) + f" {STARTUP_FLAG}"


def _read():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, _VALUE_NAME)
            return value
    except OSError:
        return None


def is_enabled():
    return supported() and bool(_read())


def set_enabled(enabled):
    if not supported():
        return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
        if enabled:
            winreg.SetValueEx(key, _VALUE_NAME, 0, winreg.REG_SZ, command())
        else:
            try:
                winreg.DeleteValue(key, _VALUE_NAME)
            except FileNotFoundError:
                pass


def refresh():
    """لو الخيار شغال والبرنامج اتنقل لمكان تاني، نحدّث المسار."""
    try:
        current = _read() if supported() else None
        if current and current != command():
            set_enabled(True)
    except OSError:
        pass


def launched_at_startup(argv):
    return STARTUP_FLAG in argv
