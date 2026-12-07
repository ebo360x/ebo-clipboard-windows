import sys
import time
import pyperclip
import keyboard


def _set_clipboard_private(text):
    """يحط النص في الحافظة ويطلب من ويندوز مايسجلوش في سجل الحافظة (Win+V)
    ولا يرفعه على السحابة، ومايخليش برامج الحافظة التانية تحفظه."""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterClipboardFormatW.restype = wintypes.UINT
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]

    gmem_moveable = 0x0002
    cf_unicodetext = 13

    def make_global(data):
        handle = kernel32.GlobalAlloc(gmem_moveable, len(data))
        if not handle:
            raise OSError("GlobalAlloc failed")
        pointer = kernel32.GlobalLock(handle)
        ctypes.memmove(pointer, data, len(data))
        kernel32.GlobalUnlock(handle)
        return handle

    def put(fmt, data):
        handle = make_global(data)
        if not user32.SetClipboardData(fmt, handle):
            kernel32.GlobalFree(handle)
            raise OSError(f"SetClipboardData failed ({ctypes.get_last_error()})")

    # ممكن برنامج تاني يكون فاتح الحافظة لحظتها
    for _ in range(10):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.01)
    else:
        raise OSError("OpenClipboard failed")
    try:
        user32.EmptyClipboard()
        put(cf_unicodetext, (text + "\0").encode("utf-16-le"))
        zero = (0).to_bytes(4, "little")
        put(user32.RegisterClipboardFormatW("ExcludeClipboardContentFromMonitorProcessing"), zero)
        put(user32.RegisterClipboardFormatW("CanIncludeInClipboardHistory"), zero)
        put(user32.RegisterClipboardFormatW("CanUploadToCloudClipboard"), zero)
    finally:
        user32.CloseClipboard()


def set_clipboard(text):
    if sys.platform == "win32":
        try:
            _set_clipboard_private(text)
            return
        except OSError:
            pass
    pyperclip.copy(text)


def paste():
    keyboard.send("ctrl+v")


def paste_text(text):
    set_clipboard(text)
    time.sleep(0.05)
    paste()


def simulate_backspace():
    keyboard.send("backspace")


def simulate_numpad_enter():
    keyboard.send("enter")


def simulate_tab():
    keyboard.send("tab")
