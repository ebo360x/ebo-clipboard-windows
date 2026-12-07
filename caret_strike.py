"""إطار كهربا حوالين خانة الكتابة لما رسالة تتبعت بالكيبايند.

بنجرب بالترتيب:
1. خانة الكتابة اللي عليها الفوكس (لو صغيرة، زي خانة شات أو بحث): إطارها كله بيتكهرب.
   بعد اللصق بنقيسها تاني كذا مرة، ولو كبرت (سطر زيادة) الإطار بيكبر معاها.
2. لو الخانة كبيرة (زي Notepad و Word) أو مش لاقيينها: كبسولة كهربا صغيرة حوالين المؤشر.
3. لو مش عارفين مكان الكتابة خالص: مفيش أنيميشن.

حدود الخانة بنجيبها من ويندوز (Win32 و MSAA). كروم والبرامج المبنية عليه مابيقولوش
الخانة فين، فبنعرفها من شكلها: بنبص على البكسلات حوالين المؤشر (في الذاكرة بس)
ونلاقي الحواف من تغيّر لون الخلفية.

الإطار بيترسم في شباك شفاف فوق كل حاجة، مابياخدش الفوكس والماوس بيعدي من خلاله،
ومش بيظهر في تصوير الشاشة.
"""
import ctypes
import math
import random
import sys
from ctypes import wintypes

from PyQt6.QtCore import QPointF, QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QBrush, QCursor, QGuiApplication, QPainter, QPainterPath, QPen, QRadialGradient
from PyQt6.QtWidgets import QWidget

import effects

BOX_MAX_HEIGHT = 130   # أطول من كده (بإحداثيات Qt) يبقى الخانة هي الشباك كله تقريبًا
BOX_MIN_SIZE = (30, 14)
# الخانة اللي لقيناها من ألوان الشاشة حدودها حقيقية، فنقبلها أطول (رسالة كبيرة بتكبّر الخانة)
PIXEL_BOX_MAX_HEIGHT = 700
_PIXEL_SEARCH_UP = 1000     # بكسل فوق المؤشر بندوّر فيهم على حافة الخانة
_PIXEL_SEARCH_DOWN = 500


# ---------------------------------------------------------------- Win32 / MSAA
class _GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND), ("hwndFocus", wintypes.HWND), ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND), ("hwndMoveSize", wintypes.HWND), ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


class _VARIANT(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                ("r3", ctypes.c_ushort), ("value", ctypes.c_void_p), ("extra", ctypes.c_void_p)]


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8)]


_IID_IACCESSIBLE = _GUID(0x618736E0, 0x3C3D, 0x11CF, (ctypes.c_ubyte * 8)(0x81, 0x0C, 0x00, 0xAA, 0x00, 0x38, 0x9B, 0x71))
_OBJID_CLIENT = -4
_OBJID_CARET = -8
_VT_EMPTY, _VT_I4, _VT_DISPATCH = 0, 3, 9
_HRESULT = ctypes.c_long


def _focus_info():
    """(الشباك اللي قدام، الشباك اللي عليه الفوكس، معلومات الثريد)."""
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    foreground = user32.GetForegroundWindow()
    if not foreground:
        return None, None, None
    thread = user32.GetWindowThreadProcessId(foreground, None)
    info = _GUITHREADINFO(cbSize=ctypes.sizeof(_GUITHREADINFO))
    if not user32.GetGUIThreadInfo(thread, ctypes.byref(info)):
        return foreground, foreground, None
    return foreground, (info.hwndFocus or foreground), info


class _Acc:
    """IAccessible من غير comtypes: بننادي الدوال من الـ vtable على طول."""

    def __init__(self, pointer):
        self.ptr = pointer
        self._vtable = ctypes.cast(ctypes.cast(pointer, ctypes.POINTER(ctypes.c_void_p))[0],
                                   ctypes.POINTER(ctypes.c_void_p))

    def _fn(self, index, *argtypes):
        return ctypes.WINFUNCTYPE(_HRESULT, ctypes.c_void_p, *argtypes)(self._vtable[index])

    def release(self):
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(self._vtable[2])(self.ptr)

    def focus(self):
        variant = _VARIANT()
        if self._fn(18, ctypes.POINTER(_VARIANT))(self.ptr, ctypes.byref(variant)) != 0:
            return None
        return variant

    def role(self, child_id=0):
        variant = _VARIANT()
        call = self._fn(13, _VARIANT, ctypes.POINTER(_VARIANT))
        if call(self.ptr, _VARIANT(vt=_VT_I4, value=child_id), ctypes.byref(variant)) != 0 or variant.vt != _VT_I4:
            return None
        return ctypes.c_int32((variant.value or 0) & 0xFFFFFFFF).value

    def parent(self):
        dispatch = ctypes.c_void_p()
        if self._fn(7, ctypes.POINTER(ctypes.c_void_p))(self.ptr, ctypes.byref(dispatch)) != 0 or not dispatch.value:
            return None
        return _acc_from_dispatch(dispatch.value)

    def location(self, child_id=0):
        x, y, w, h = ctypes.c_long(), ctypes.c_long(), ctypes.c_long(), ctypes.c_long()
        child = _VARIANT(vt=_VT_I4, value=child_id)
        call = self._fn(22, *([ctypes.POINTER(ctypes.c_long)] * 4), _VARIANT)
        if call(self.ptr, ctypes.byref(x), ctypes.byref(y), ctypes.byref(w), ctypes.byref(h), child) != 0:
            return None
        return x.value, y.value, w.value, h.value


def _acc_from_window(hwnd, object_id):
    pointer = ctypes.c_void_p()
    result = ctypes.windll.oleacc.AccessibleObjectFromWindow(
        wintypes.HWND(hwnd), wintypes.DWORD(object_id & 0xFFFFFFFF),
        ctypes.byref(_IID_IACCESSIBLE), ctypes.byref(pointer),
    )
    return _Acc(pointer) if result == 0 and pointer.value else None


def _acc_from_dispatch(dispatch):
    """IDispatch -> IAccessible (QueryInterface)."""
    vtable = ctypes.cast(ctypes.cast(dispatch, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    query = ctypes.WINFUNCTYPE(_HRESULT, ctypes.c_void_p, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(vtable[0])
    pointer = ctypes.c_void_p()
    ok = query(dispatch, ctypes.byref(_IID_IACCESSIBLE), ctypes.byref(pointer)) == 0 and pointer.value
    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])(dispatch)
    return _Acc(pointer) if ok else None


def _valid(rect):
    return rect is not None and rect[2] > 0 and rect[3] > 0 and not (rect[0] == 0 and rect[1] == 0)


def _box_from_msaa(hwnd, trace=None):
    """حدود العنصر اللي عليه الفوكس جوه الشباك (x, y, w, h)، بالبكسل الحقيقي."""
    acc = _acc_from_window(hwnd, _OBJID_CLIENT)
    if acc is None:
        if trace is not None:
            trace.append("no client object")
        return None
    try:
        for _ in range(12):  # بننزل لحد أعمق عنصر عليه الفوكس
            variant = acc.focus()
            if trace is not None:
                trace.append(f"self={acc.location(0)} focus.vt={None if variant is None else variant.vt}")
            if variant is None or variant.vt == _VT_EMPTY:
                return None
            if variant.vt == _VT_I4:
                child_id = ctypes.c_int32((variant.value or 0) & 0xFFFFFFFF).value  # lVal بس (4 بايت)
                rect = acc.location(child_id)
                return rect if _valid(rect) else None
            if variant.vt != _VT_DISPATCH or not variant.value:
                return None
            child = _acc_from_dispatch(variant.value)
            if child is None:
                return None
            if child.ptr == acc.ptr:
                child.release()
                rect = acc.location(0)
                return rect if _valid(rect) else None
            acc.release()
            acc = child
        return None
    finally:
        acc.release()


_TEXT_ROLES = (42, 46)  # ROLE_SYSTEM_TEXT، ROLE_SYSTEM_COMBOBOX


def _box_at_point(x, y, trace=None):
    """العنصر اللي تحت المؤشر النصي، وبنطلع لفوق لحد أول خانة كتابة.
    كروم والبرامج المبنية عليه مابيقولوش الخانة اللي عليها الفوكس، بس بيقولوا مين تحت النقطة."""
    pointer = ctypes.c_void_p()
    child = _VARIANT()
    oleacc = ctypes.windll.oleacc
    oleacc.AccessibleObjectFromPoint.argtypes = [wintypes.POINT, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(_VARIANT)]
    if oleacc.AccessibleObjectFromPoint(wintypes.POINT(int(x), int(y)), ctypes.byref(pointer), ctypes.byref(child)) != 0             or not pointer.value:
        return None
    acc = _Acc(pointer)
    child_id = ctypes.c_int32((child.value or 0) & 0xFFFFFFFF).value if child.vt == _VT_I4 else 0
    try:
        for _ in range(10):
            role = acc.role(child_id)
            rect = acc.location(child_id)
            if trace is not None:
                trace.append(f"role={role} rect={rect}")
            if role in _TEXT_ROLES and _valid(rect):
                return rect
            if child_id:
                child_id = 0
                continue
            parent = acc.parent()
            if parent is None:
                return None
            acc.release()
            acc = parent
        return None
    finally:
        acc.release()


def _box_from_window(foreground, focus):
    """البرامج العادية: الخانة شباك صغير جوه البرنامج."""
    if not focus or focus == foreground:
        return None
    rect = wintypes.RECT()
    if not ctypes.windll.user32.GetWindowRect(focus, ctypes.byref(rect)):
        return None
    box = (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
    return box if _valid(box) else None


def _caret_from_thread(info):
    if info is None or not info.hwndCaret:
        return None
    rect = info.rcCaret
    if rect.right <= rect.left and rect.bottom <= rect.top:
        return None
    point = wintypes.POINT(rect.left, rect.top)
    if not ctypes.windll.user32.ClientToScreen(info.hwndCaret, ctypes.byref(point)):
        return None
    return point.x, point.y, max(1, rect.bottom - rect.top)


def _caret_from_msaa(hwnd):
    acc = _acc_from_window(hwnd, _OBJID_CARET) if hwnd else None
    if acc is None:
        return None
    try:
        rect = acc.location(0)
        if not rect or rect[3] <= 0 or (rect[0] == 0 and rect[1] == 0):
            return None
        return rect[0], rect[1], rect[3]
    finally:
        acc.release()


def _safe(function, *args):
    try:
        return function(*args)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- تحويل لإحداثيات Qt
class _MONITORINFOEX(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


def _to_logical(x, y):
    """ويندوز بيدّي بكسل حقيقي، و Qt شغال ببكسل مقسوم على تكبير الشاشة."""
    try:
        user32 = ctypes.windll.user32
        user32.MonitorFromPoint.restype = wintypes.HMONITOR
        monitor = user32.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)  # MONITOR_DEFAULTTONEAREST
        info = _MONITORINFOEX(cbSize=ctypes.sizeof(_MONITORINFOEX))
        screens = QGuiApplication.screens()
        if screens and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            # Qt بيسمّي الشاشة باسم موديلها، فبنطابق بالمكان والحجم: Qt بيسيب أول
            # الشاشة زي ويندوز وبيقسم الحجم على التكبير.
            rc = info.rcMonitor

            def mismatch(screen):
                geometry, ratio = screen.geometry(), screen.devicePixelRatio() or 1.0
                return (abs(geometry.x() - rc.left) + abs(geometry.y() - rc.top)
                        + abs(geometry.width() * ratio - (rc.right - rc.left))
                        + abs(geometry.height() * ratio - (rc.bottom - rc.top)))

            screen = min(screens, key=mismatch)
            ratio = screen.devicePixelRatio() or 1.0
            origin = screen.geometry().topLeft()
            return QPointF(origin.x() + (x - rc.left) / ratio, origin.y() + (y - rc.top) / ratio)
    except Exception:  # noqa: BLE001
        pass
    screen = QGuiApplication.primaryScreen()
    ratio = screen.devicePixelRatio() if screen else 1.0
    return QPointF(x / ratio, y / ratio)


def _rect_to_logical(x, y, w, h):
    top_left = _to_logical(x, y)
    bottom_right = _to_logical(x + w, y + h)
    return QRectF(top_left, bottom_right)



# ---------------------------------------------------------------- الخانة من شكلها على الشاشة
class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


def _grab(left, top, width, height):
    """بكسلات جزء من الشاشة (BGRA) في الذاكرة بس. مابتتحفظش في أي مكان."""
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    user32.GetDC.restype = wintypes.HDC
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                             wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
    gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                                ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    screen = user32.GetDC(None)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, width, height)
    old = gdi32.SelectObject(memory, bitmap)
    try:
        if not gdi32.BitBlt(memory, 0, 0, width, height, screen, left, top, 0x00CC0020):  # SRCCOPY
            return None
        header = _BITMAPINFOHEADER(biSize=ctypes.sizeof(_BITMAPINFOHEADER), biWidth=width,
                                   biHeight=-height, biPlanes=1, biBitCount=32, biCompression=0)
        buffer = ctypes.create_string_buffer(width * height * 4)
        if not gdi32.GetDIBits(memory, bitmap, 0, height, buffer, ctypes.byref(header), 0):
            return None
        return buffer.raw
    finally:
        gdi32.SelectObject(memory, old)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, screen)


_COLOR_TOLERANCE = 4


def _box_from_pixels(caret, trace=None):
    """بندوّر على حدود الخانة حوالين المؤشر من لون خلفيتها:
    بنطلع لفوق وننزل لتحت لحد ما الخلفية تتغير (إطار أو لون تاني)، وبعدين يمين وشمال."""
    cx, ctop, ch = caret
    user32 = ctypes.windll.user32
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    info = _MONITORINFOEX(cbSize=ctypes.sizeof(_MONITORINFOEX))
    if not user32.GetMonitorInfoW(user32.MonitorFromPoint(wintypes.POINT(cx, ctop), 2), ctypes.byref(info)):
        return None
    mon = info.rcMonitor
    left, right = max(mon.left, cx - 1500), min(mon.right, cx + 1500)
    top, bottom = max(mon.top, ctop - _PIXEL_SEARCH_UP), min(mon.bottom, ctop + ch + _PIXEL_SEARCH_DOWN)
    width, height = right - left, bottom - top
    if width < 60 or height < ch + 10:
        return None
    data = _grab(left, top, width, height)
    if data is None:
        return None

    def pixel(x, y):
        i = ((y - top) * width + (x - left)) * 4
        return data[i + 2], data[i + 1], data[i]

    return _detect_box(pixel, left, top, right, bottom, caret, trace)


def _detect_box(pixel, left, top, right, bottom, caret, trace=None):
    """الجزء اللي بيدوّر على الحدود، منفصل عن تصوير الشاشة علشان نقدر نجربه."""
    cx, ctop, ch = caret

    def same(a, b):
        return abs(a[0] - b[0]) <= _COLOR_TOLERANCE and abs(a[1] - b[1]) <= _COLOR_TOLERANCE             and abs(a[2] - b[2]) <= _COLOR_TOLERANCE

    # لون الخلفية: الأكتر تكرارًا فوق وتحت سطر المؤشر مباشرة (المسافة الفاضية جوه الخانة)
    samples = {}
    for y in (ctop - 3, ctop + ch + 2):
        if top <= y < bottom:
            for x in range(max(left, cx - 40), min(right, cx + 40), 2):
                color = pixel(x, y)
                samples.setdefault(color, []).append(color)
    if not samples:
        return None
    background = max(samples.values(), key=len)[0]

    def reach(x_step):
        """لحد فين الخلفية مكمّلة جنب المؤشر (أبعد سطر من اللي فوقه وتحته)، لحد 60 بكسل،
        علشان مانقيسش برّه الخانة لما المؤشر قريب من حافتها."""
        best = 0
        for y in (ctop - 3, ctop + ch + 2):
            if not top <= y < bottom:
                continue
            d = 0
            while d < 60 and left <= cx + x_step * (d + 1) < right \
                    and same(pixel(cx + x_step * (d + 1), y), background):
                d += 1
            best = max(best, d)
        return best

    reach_left, reach_right = reach(-1), reach(1)
    span = [x for x in range(cx - reach_left, cx + reach_right + 1, 3) if left <= x < right]
    if len(span) < 4:
        span = [x for x in range(cx - 60, cx + 61, 3) if left <= x < right]

    def ink(y):
        """نسبة البكسلات اللي مش بلون الخلفية في السطر ده."""
        return sum(1 for x in span if not same(pixel(x, y), background)) / len(span)

    def find_edge(y, step, limit):
        """بنمشي لفوق أو لتحت. سطر كتابة = شريط تخين وبعده الخلفية بترجع، فبنعدّيه.
        الحافة = خط رفيع كامل (إطار)، أو لون تاني مابيخلصش."""
        while top <= y < bottom and abs(y - limit) > 0:
            if ink(y) >= 0.6:
                band, thickness, full, total = y, 0, True, 0.0
                cap = ch * 2 + 6
                # سطور كتابة لازقة في بعض (عربي بتشكيل) ممكن تبقى شريط تخين، بس مش مليان
                while top <= y < bottom and thickness < 900:
                    value = ink(y)
                    if value < 0.1 or (thickness > cap and total / thickness >= 0.6):
                        break
                    full = full and value >= 0.95
                    total += value
                    y += step
                    thickness += 1
                resumed = top <= y < bottom and ink(y) < 0.1
                if thickness <= 3 and full:
                    return band  # إطار رفيع
                if not resumed or (thickness > cap and total / thickness >= 0.6):
                    return band  # لون تاني (حافة الخانة)
                continue          # سطر كتابة، نكمّل
            y += step
        return None

    edge_top = find_edge(ctop - 2, -1, top)
    edge_bottom = find_edge(ctop + ch + 1, 1, bottom)
    if trace is not None:
        trace.append(f"bg={background} top={edge_top} bottom={edge_bottom}")
    if edge_top is None or edge_bottom is None:
        return None
    box_top, box_bottom = edge_top + 1, edge_bottom - 1

    def run_to(x_step, y):
        """بنمشي يمين أو شمال لحد أول بكسل مختلف."""
        x = cx
        while left < x < right - 1:
            x += x_step
            if not same(pixel(x, y), background):
                return x - x_step
        return None

    # سطر المؤشر: الناحية الفاضية من الكلام بتدّي الحافة بالظبط.
    # سطور قريبة من الحافة اللي فوق وتحت: مافيهاش كلام بس الزوايا المدورة بتقصّرها شوية.
    middle = ctop + ch // 2
    pads = [y for y in (box_top + 3, box_bottom - 3) if box_top <= y <= box_bottom]
    mid_left, mid_right = run_to(-1, middle), run_to(1, middle)
    pad_lefts = [v for v in (run_to(-1, y) for y in pads) if v is not None]
    pad_rights = [v for v in (run_to(1, y) for y in pads) if v is not None]
    if trace is not None:
        trace.append(f"mid=({mid_left},{mid_right}) pads=({pad_lefts},{pad_rights})")
    if not pad_lefts or not pad_rights:
        return None
    box_left, box_right = min(pad_lefts), max(pad_rights)
    # فرق الزاوية المدورة: بنقيسه من الناحية الفاضية في سطر المؤشر ونطبقه على الناحيتين
    inset = 0
    if mid_left is not None and mid_left < box_left:
        inset = box_left - mid_left
    elif mid_right is not None and mid_right > box_right:
        inset = mid_right - box_right
    box_left, box_right = box_left - inset, box_right + inset
    return box_left, box_top, box_right - box_left + 1, box_bottom - box_top + 1


def find_target():
    """بيرجع ("box", مستطيل الخانة, نقطة) أو ("caret", مستطيل المؤشر, نقطة) أو ("mouse", None, نقطة)،
    بإحداثيات Qt."""
    caret = None
    boxes = []
    if sys.platform == "win32":
        foreground, focus, info = _safe(_focus_info) or (None, None, None)
        if foreground:
            caret = _safe(_caret_from_thread, info) or _safe(_caret_from_msaa, focus)
            at_caret = pixels = None
            if caret:
                at_caret = _safe(_box_at_point, caret[0] + 1, caret[1] + caret[2] // 2)
                if not at_caret:
                    pixels = _safe(_box_from_pixels, caret)
            for name, raw in (("at_caret", at_caret), ("pixels", pixels),
                              ("msaa", _safe(_box_from_msaa, focus)),
                              ("window", _safe(_box_from_window, foreground, focus))):
                if raw:
                    boxes.append((name, _rect_to_logical(*raw)))
    caret_point = None
    if caret:
        x, top, height = caret
        caret_point = _to_logical(x, top + height * 0.35)
    # أصغر خانة مقبولة الحجم، ولو المؤشر معروف لازم يكون جواها
    fits = [b for name, b in boxes if b.width() >= BOX_MIN_SIZE[0]
            and BOX_MIN_SIZE[1] <= b.height() <= (PIXEL_BOX_MAX_HEIGHT if name == "pixels" else BOX_MAX_HEIGHT)]
    if caret_point is not None:
        fits = [b for b in fits if b.adjusted(-4, -4, 4, 4).contains(caret_point)]
    if fits:
        box = min(fits, key=lambda b: b.width() * b.height())
        hit_x = box.center().x()
        if caret_point is not None and box.left() + 6 <= caret_point.x() <= box.right() - 6:
            hit_x = caret_point.x()
        result = ("box", box, QPointF(hit_x, box.top()))
    elif caret is not None:
        x, top, height = caret
        result = ("caret", _rect_to_logical(x, top, 1, height), caret_point)
    else:
        result = ("mouse", None, QPointF(QCursor.pos()))
    return result


# ---------------------------------------------------------------- الرسم
DURATION_MS = 1000
RECHECK_MS = (120, 260, 450, 700, 900)  # strike_at_caret (قبل اللصق) بيقيس الخانة تاني لو حجمها اتغير
LATE_RECHECK_MS = (120, 250, 550)  # strike_after_paste: احتياطي لو الخانة كبرت متأخر
_MARGIN = 14


def _outline(rect):
    """نقط على محيط الخانة ومعاها الاتجاه لبرة، علشان نهزّها زي إطار الكروت."""
    radius = min(12.0, rect.height() / 2)
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    count = max(40, min(360, int((rect.width() + rect.height()) * 2 / 4)))
    points = []
    for i in range(count):
        t = i / count
        point = path.pointAtPercent(t)
        angle = math.radians(path.angleAtPercent(t))
        points.append((point.x(), point.y(), math.sin(angle), math.cos(angle)))
    return points


def _jittered(points, amplitude):
    path = QPainterPath()
    for i, (x, y, nx, ny) in enumerate(points):
        offset = random.uniform(-1.0, 1.0) * amplitude
        point = QPointF(x + nx * offset, y + ny * offset)
        if i == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    path.closeSubpath()
    return path


class StrikeOverlay(QWidget):
    """إطار كهربا بيرتعش حوالين خانة الكتابة، زي إطار الكروت لما الماوس يكون عليها."""

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
                         | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._t = 1.0
        self._box = None      # بإحداثيات Qt على الشاشة
        self._outline = None  # بإحداثيات الشباك
        self._border = None
        self._seed_frame = -1
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(DURATION_MS)
        self._anim.valueChanged.connect(self._tick)
        self._anim.finished.connect(self.hide)
        self._prepared = False

    def _prepare_native(self):
        """من ناحية ويندوز: مايسرقش الفوكس ولا الماوس، ومايظهرش في تصوير الشاشة
        (علشان لما نقيس الخانة تاني مانفتكرش الإطار بتاعنا حافتها)."""
        if self._prepared or sys.platform != "win32":
            return
        self._prepared = True
        try:
            user32 = ctypes.windll.user32
            hwnd = int(self.winId())
            gwl_exstyle = -20
            style = user32.GetWindowLongW(hwnd, gwl_exstyle)
            # WS_EX_NOACTIVATE | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW
            user32.SetWindowLongW(hwnd, gwl_exstyle, style | 0x08000000 | 0x00000020 | 0x00000080)
            user32.SetWindowDisplayAffinity(wintypes.HWND(hwnd), 0x11)  # WDA_EXCLUDEFROMCAPTURE
        except Exception:  # noqa: BLE001
            pass

    def set_box(self, box):
        """يحط الإطار حوالين الخانة (أو يغيّر مقاسه لو الخانة كبرت) من غير ما يعيد الأنيميشن."""
        self._box = QRectF(box)
        area = self._box.adjusted(-_MARGIN, -_MARGIN, _MARGIN, _MARGIN).toAlignedRect()
        local = self._box.translated(-area.x(), -area.y())
        self._outline = _outline(local.adjusted(1, 1, -1, -1))
        self._border = None
        self._seed_frame = -1
        self.setGeometry(area)
        self.update()

    def electrify(self, box):
        self._anim.stop()
        self.set_box(box)
        self._t = 0.0
        if not self.isVisible():
            self._prepare_native()  # قبل الظهور، علشان ويندوز مايدّيهوش الفوكس ولا لحظة
            self.show()
        self._anim.start()

    def box(self):
        return self._box

    def running(self):
        return self._anim.state() == QVariantAnimation.State.Running

    def _tick(self, value):
        self._t = float(value)
        frame = int(self._t * 40) // 2  # الكهربا بتتغير كل فريمين زي إطار الكروت
        if frame != self._seed_frame and self._outline:
            self._seed_frame = frame
            self._border = (_jittered(self._outline, 2.6), _jittered(self._outline, 1.3))
        self.update()

    def paintEvent(self, event):
        t = self._t
        if t >= 1.0 or not self._border:
            return
        # بتولّع بسرعة، بتفضل شوية وهي بترتعش، وبعدين بتطفي بالراحة
        strength = min(1.0, t / 0.12) * (1.0 if t < 0.5 else max(0.0, 1 - (t - 0.5) / 0.5))
        strength *= random.uniform(0.8, 1.0)
        if strength <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cap, join = Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin
        outer, inner = self._border
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(effects.qcolor(effects.ACCENT, 90 * strength), 5.5, Qt.PenStyle.SolidLine, cap, join))
        painter.drawPath(outer)
        painter.setPen(QPen(effects.qcolor("#78A0FF", 210 * strength), 1.9, Qt.PenStyle.SolidLine, cap, join))
        painter.drawPath(outer)
        painter.setPen(QPen(effects.qcolor("#D6E2FF", 240 * strength), 1.1, Qt.PenStyle.SolidLine, cap, join))
        painter.drawPath(inner)
        painter.end()


_overlay = None


def _caret_box(rect):
    """لو مفيش خانة: كبسولة صغيرة حوالين المؤشر."""
    return QRectF(rect.center().x() - 7, rect.top() - 4, 14, rect.height() + 8)


def _target_box(mode, box):
    if mode == "box":
        return box
    if mode == "caret":
        return _caret_box(box)
    return None


def _recheck():
    """بعد اللصق الخانة ممكن تكبر (سطر زيادة مثلًا)، فبنقيسها تاني ونكبّر الإطار."""
    if _overlay is None or not _overlay.running():
        return
    mode, box, _hit = _safe(find_target) or ("mouse", None, None)
    target = _target_box(mode, box)
    current = _overlay.box()
    if target is None or current is None:
        return
    if mode == "caret" and current.width() > 20:
        return  # كان فيه خانة؛ مانصغّرش لكبسولة المؤشر
    if any(abs(a - b) > 2 for a, b in zip(target.getRect(), current.getRect())):
        _overlay.set_box(target)


def strike_at_caret():
    """يكهرب خانة الكتابة دلوقتي. لازم يتنادى قبل اللصق.
    بيرجع (النوع، الخانة، النقطة) للتجربة."""
    global _overlay
    from PyQt6.QtCore import QTimer
    mode, box, hit = find_target()
    target = _target_box(mode, box)
    if target is None:
        return mode, box, hit  # مش عارفين مكان الكتابة: مفيش أنيميشن
    if _overlay is None:
        _overlay = StrikeOverlay()
    _overlay.electrify(target)
    for delay in RECHECK_MS:
        QTimer.singleShot(delay, _recheck)
    return mode, box, hit


# بعد اللصق: بنقيس الخانة كل شوية لحد ما حجمها يثبت، وبعدين البرق يظهر بالحجم النهائي
SETTLE_FIRST_MS = 15
SETTLE_STEP_MS = 10
SETTLE_MAX_MS = 450
_settle = None


def strike_after_paste():
    """يتنادى بعد اللصق على طول. البرق بيظهر لما الخانة تخلص تكبر."""
    global _settle
    from PyQt6.QtCore import QTimer
    token = object()
    _settle = {"token": token, "last": None, "stable": 0, "waited": SETTLE_FIRST_MS}

    def measure():
        state = _settle
        if state is None or state["token"] is not token:
            return  # لصقة أحدث بدأت
        target = _target_box(*(_safe(find_target) or ("mouse", None, None))[:2])
        last = state["last"]
        if target is not None and last is not None and all(
                abs(a - b) <= 2 for a, b in zip(target.getRect(), last.getRect())):
            state["stable"] += 1
        else:
            state["stable"] = 0
        state["last"] = target if target is not None else last
        if state["stable"] >= 1 or state["waited"] >= SETTLE_MAX_MS:
            _fire(state["last"])
            return
        state["waited"] += SETTLE_STEP_MS
        QTimer.singleShot(SETTLE_STEP_MS, measure)

    QTimer.singleShot(SETTLE_FIRST_MS, measure)


def _fire(target):
    global _overlay, _settle
    from PyQt6.QtCore import QTimer
    _settle = None
    if target is None:
        return  # مش عارفين مكان الكتابة: مفيش أنيميشن
    if _overlay is None:
        _overlay = StrikeOverlay()
    _overlay.electrify(target)
    for delay in LATE_RECHECK_MS:
        QTimer.singleShot(delay, _recheck)
