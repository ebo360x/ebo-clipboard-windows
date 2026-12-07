"""تصدير رسايل ebo clipboard لقاعدة بيانات Ditto.

بيعمل ملف SQLite بنفس جداول Ditto (Main و Data و Types ...)، كل مجموعة صف في
Main عليه bIsGroup=1 والرسايل جواه بـ lParentID. النص بيتخزن CF_UNICODETEXT
(UTF-16 بصفر في الآخر)، والاختصارات بنفس الصيغة اللي ditto_import بيقراها.
"""
import os
import sqlite3
import time
import zlib

from ditto_import import _DITTO_ALT, _DITTO_CTRL, _DITTO_SHIFT, _DITTO_WIN, _VK_TO_NAME, _VK_TO_SCAN

NOT_STICKY = -2147483647
DESCRIPTION_LENGTH = 500
_SCAN_TO_VK = {scan: vk for vk, scan in _VK_TO_SCAN.items()}
_NAME_TO_VK = {name: vk for vk, name in _VK_TO_NAME.items()}
_MODIFIERS = {"ctrl": _DITTO_CTRL, "alt": _DITTO_ALT, "shift": _DITTO_SHIFT,
              "windows": _DITTO_WIN, "win": _DITTO_WIN}
_DEFAULT_TYPES = ("CF_UNICODETEXT", "CF_TEXT", "Rich Text Format", "HTML Format", "CF_HDROP", "CF_DIB", "PNG")

_SCHEMA = """
CREATE TABLE Main(lID INTEGER PRIMARY KEY AUTOINCREMENT, lDate INTEGER, mText TEXT, lShortCut INTEGER,
    lDontAutoDelete INTEGER, CRC INTEGER, bIsGroup INTEGER, lParentID INTEGER, QuickPasteText TEXT,
    clipOrder REAL, clipGroupOrder REAL, globalShortCut INTEGER, lastPasteDate INTEGER,
    stickyClipOrder REAL, stickyClipGroupOrder REAL, MoveToGroupShortCut INTEGER, GlobalMoveToGroupShortCut INTEGER);
CREATE TABLE Data(lID INTEGER PRIMARY KEY AUTOINCREMENT, lParentID INTEGER, strClipBoardFormat TEXT, ooData BLOB);
CREATE TABLE Types(lID INTEGER PRIMARY KEY AUTOINCREMENT, TypeText TEXT);
CREATE TABLE CopyBuffers(lID INTEGER PRIMARY KEY AUTOINCREMENT, lClipID INTEGER, lCopyBuffer INTEGER);
CREATE TABLE MainDeletes(clipID INTEGER, modifiedDate);
CREATE UNIQUE INDEX Main_ID on Main(lID ASC);
CREATE UNIQUE INDEX Data_ID on Data(lID ASC);
CREATE INDEX Main_ClipOrder on Main(clipOrder DESC);
CREATE INDEX Main_ClipGroupOrder on Main(clipGroupOrder DESC);
CREATE INDEX Main_ParentId on Main(lParentID DESC);
CREATE INDEX Main_IsGroup on Main(bIsGroup DESC);
CREATE INDEX Data_ParentId_Format ON Data(lParentID COLLATE BINARY ASC, strClipBoardFormat COLLATE NOCASE ASC);
CREATE INDEX Main_TopLevelParentID ON Main(lParentId ASC, stickyClipOrder DESC, bIsGroup ASC, clipOrder DESC);
CREATE INDEX Main_TopLevel ON Main(stickyClipOrder DESC, bIsGroup ASC, clipOrder DESC);
CREATE INDEX Main_InGroup2 ON Main(lParentId ASC, stickyClipGroupOrder DESC, bIsGroup ASC, clipGroupOrder DESC);
CREATE INDEX Main_ShortCut2 on Main(lShortCut DESC, globalShortCut DESC);
CREATE INDEX Main_MoveToGroup on Main(MoveToGroupShortCut DESC, GlobalMoveToGroupShortCut DESC);
CREATE INDEX Main_CRC on Main(CRC ASC);
CREATE TRIGGER delete_data_trigger BEFORE DELETE ON Main FOR EACH ROW
    BEGIN INSERT INTO MainDeletes VALUES(old.lID, datetime('now')); END;
CREATE TRIGGER MainDeletes_delete_data_trigger BEFORE DELETE ON MainDeletes FOR EACH ROW
    BEGIN DELETE FROM CopyBuffers WHERE lClipID = old.clipID; DELETE FROM Data WHERE lParentID = old.clipID; END;
"""


def combo_to_ditto_hotkey(combo):
    """عكس ditto_import.ditto_hotkey_to_combo: "ctrl+f1" -> رقم Ditto، أو 0 لو مايتحولش."""
    if not combo:
        return 0
    parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
    if not parts:
        return 0
    key, mods = parts[-1], 0
    for part in parts[:-1]:
        if part not in _MODIFIERS:
            return 0
        mods |= _MODIFIERS[part]
    if len(key) == 1 and "a" <= key <= "z":
        vk = ord(key.upper())
    elif len(key) == 1 and "0" <= key <= "9":
        vk = ord(key)
    elif key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        vk = 0x6F + int(key[1:])
    elif key.startswith("scan:") and key[5:].isdigit() and int(key[5:]) in _SCAN_TO_VK:
        vk = _SCAN_TO_VK[int(key[5:])]
    elif key in _NAME_TO_VK:
        vk = _NAME_TO_VK[key]
    else:
        return 0
    return vk | (mods << 8)


def _crc(blob):
    value = zlib.crc32(blob) & 0xFFFFFFFF
    return value - (1 << 32) if value >= (1 << 31) else value


def write_ditto_db(path, groups):
    """groups: [{"name": ..., "messages": [{"name", "content", "keybind"}]}] بالترتيب.
    بيرجع (عدد المجموعات، عدد الرسايل، عدد الاختصارات اللي اتنقلت)."""
    if os.path.exists(path):
        os.remove(path)
    now = int(time.time())
    conn = sqlite3.connect(path)
    group_count = message_count = shortcut_count = 0
    try:
        conn.execute("PRAGMA auto_vacuum = 1")
        conn.executescript(_SCHEMA)
        conn.executemany("INSERT INTO Types(TypeText) VALUES (?)", [(t,) for t in _DEFAULT_TYPES])
        # Ditto بيرتب من الأكبر للأصغر، فأول عنصر عندنا ياخد أكبر رقم
        group_order = float(len(groups))
        for group in groups:
            cursor = conn.execute(
                "INSERT INTO Main (lDate, mText, lShortCut, lDontAutoDelete, CRC, bIsGroup, lParentID, "
                "QuickPasteText, clipOrder, clipGroupOrder, globalShortCut, lastPasteDate, stickyClipOrder, "
                "stickyClipGroupOrder, MoveToGroupShortCut, GlobalMoveToGroupShortCut) "
                "VALUES (?, ?, 0, 1, 0, 1, -1, '', ?, ?, 0, ?, ?, ?, 0, 0)",
                (now, group["name"], group_order, group_order, now, NOT_STICKY, NOT_STICKY),
            )
            group_id = cursor.lastrowid
            group_order -= 1
            group_count += 1
            messages = group["messages"]
            order = float(len(messages))
            for message in messages:
                text = message["content"] or ""
                blob = (text + "\0").encode("utf-16-le")
                hotkey = combo_to_ditto_hotkey(message.get("keybind"))
                shortcut_count += 1 if hotkey else 0
                cursor = conn.execute(
                    "INSERT INTO Main (lDate, mText, lShortCut, lDontAutoDelete, CRC, bIsGroup, lParentID, "
                    "QuickPasteText, clipOrder, clipGroupOrder, globalShortCut, lastPasteDate, stickyClipOrder, "
                    "stickyClipGroupOrder, MoveToGroupShortCut, GlobalMoveToGroupShortCut) "
                    "VALUES (?, ?, ?, 1, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)",
                    (now, text[:DESCRIPTION_LENGTH], hotkey, _crc(blob), group_id,
                     (message.get("name") or "").strip(), order, order, 1 if hotkey else 0, now,
                     NOT_STICKY, NOT_STICKY),
                )
                conn.execute(
                    "INSERT INTO Data (lParentID, strClipBoardFormat, ooData) VALUES (?, 'CF_UNICODETEXT', ?)",
                    (cursor.lastrowid, blob),
                )
                order -= 1
                message_count += 1
        conn.commit()
    except Exception:
        conn.close()
        os.remove(path)
        raise
    conn.close()
    return group_count, message_count, shortcut_count


def export_store(store, path):
    groups = []
    for group in store.list_groups():
        messages = [
            {"name": m["name"], "content": m["content"], "keybind": m["keybind"]}
            for m in store.list_messages(group["id"])
            if (m["content"] or "").strip()
        ]
        groups.append({"name": group["name"], "messages": messages})
    return write_ditto_db(path, groups)
