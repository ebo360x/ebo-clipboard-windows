"""أيقونات المجموعات: مجموعة أيقونات خطوط بستايل واحد، واختيار تلقائي من اسم المجموعة.

الأيقونة اللي المستخدم يختارها بنفسه بتتحفظ مع المجموعة وتتزامن. لو مفيش
اختيار، بنختار واحدة من كلمات في الاسم (عربي أو إنجليزي).
"""
from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

# (المفتاح، الاسم بالعربي، المسار) — مسارات بستايل Lucide على مساحة 24×24
_ICONS = (
    ("folder", "فولدر", '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>'),
    ("pin", "تثبيت", '<path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/>'),
    ("star", "مهم", '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>'),
    ("graduation", "كورسات", '<path d="M22 10v6"/><path d="M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>'),
    ("book", "كتب", '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>'),
    ("calendar", "مواعيد", '<rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>'),
    ("percent", "خصومات", '<path d="M19 5 5 19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>'),
    ("shield", "إدارة", '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'),
    ("check", "مهام", '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>'),
    ("globe", "منصة", '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>'),
    ("user", "حساب", '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>'),
    ("users", "عملاء", '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'),
    ("message", "ردود", '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>'),
    ("link", "روابط", '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>'),
    ("mail", "إيميل", '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>'),
    ("phone", "تليفون", '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'),
    ("card", "دفع", '<rect width="20" height="14" x="2" y="5" rx="2"/><path d="M2 10h20"/>'),
    ("money", "فلوس", '<path d="M12 2v20"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'),
    ("cart", "طلبات", '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>'),
    ("truck", "توصيل", '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>'),
    ("alert", "مشاكل", '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>'),
    ("help", "دعم", '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>'),
    ("briefcase", "شغل", '<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect width="20" height="14" x="2" y="6" rx="2"/>'),
    ("code", "كود", '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>'),
    ("megaphone", "إعلانات", '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>'),
    ("video", "فيديو", '<path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5"/><rect x="2" y="6" width="14" height="12" rx="2"/>'),
    ("camera", "صور", '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>'),
    ("music", "مزيكا", '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>'),
    ("gift", "هدايا", '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5C10 3 12 8 12 8s2-5 4.5-5a2.5 2.5 0 0 1 0 5"/>'),
    ("idea", "أفكار", '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>'),
    ("smile", "ترحيب", '<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><path d="M9 9h.01"/><path d="M15 9h.01"/>'),
    ("note", "ملاحظات", '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>'),
    ("pinmap", "عناوين", '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>'),
    ("lock", "باسوردات", '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>'),
    ("chart", "إحصائيات", '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>'),
    ("wifi", "إنترنت", '<path d="M12 20h.01"/><path d="M2 8.82a15 15 0 0 1 20 0"/><path d="M5 12.859a10 10 0 0 1 14 0"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/>'),
    ("monitor", "كمبيوتر", '<rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>'),
    ("mobile", "موبايل", '<rect width="14" height="20" x="5" y="2" rx="2"/><path d="M12 18h.01"/>'),
    ("clock", "وقت", '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>'),
    ("bell", "تنبيهات", '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>'),
    ("heart", "مفضلة", '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>'),
    ("home", "البيت", '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>'),
    ("coffee", "استراحة", '<path d="M10 2v2"/><path d="M14 2v2"/><path d="M6 2v2"/><path d="M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1"/>'),
    ("wrench", "أدوات", '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>'),
    ("archive", "أرشيف", '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>'),
    ("layers", "متنوع", '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>'),
    ("zap", "سريع", '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>'),
)

ICONS = {key: path for key, _, path in _ICONS}
LABELS = {key: label for key, label, _ in _ICONS}
ORDER = [key for key, _, _ in _ICONS]
DEFAULT = "folder"

# الترتيب مهم: أول قاعدة تطابق بتكسب (مثلًا "مواعيد المحاضرات" = مواعيد مش كورسات)
_RULES = (
    ("calendar", ("موعد", "مواعيد", "جدول", "تاريخ", "schedule", "calendar")),
    ("truck", ("شحنات", "توصيل", "delivery", "shipping")),
    ("graduation", ("كورس", "محاضر", "دروس", "درس", "course", "lesson", "class")),
    ("book", ("كتاب", "كتب", "مذكر", "ملزم", "book")),
    ("percent", ("خصم", "خصوم", "عرض", "عروض", "كوبون", "discount", "offer", "sale", "coupon", "promo")),
    ("shield", ("ادمن", "مشرف", "اداره", "admin", "moderator")),
    ("pin", ("sticky", "مثبت", "ثابت")),
    ("check", ("assigned", "تكليف", "مهام", "مهمه", "task", "todo", "done")),
    ("globe", ("منصه", "موقع", "platform", "website", "site", "web")),
    ("money", ("فلوس", "سعر", "اسعار", "money", "price", "cash")),
    ("card", ("دفع", "شحن", "محفظ", "فيزا", "payment", "pay", "wallet", "card")),
    ("users", ("عملاء", "عميل", "فريق", "طلاب", "customer", "client", "team", "students")),
    ("user", ("حساب", "اكونت", "دخول", "account", "login", "profile")),
    ("message", ("ردود", "رسائل", "رسايل", "شات", "واتس", "reply", "chat", "whatsapp", "message")),
    ("link", ("لينك", "رابط", "روابط", "link", "url")),
    ("mail", ("ايميل", "بريد", "email", "mail", "gmail")),
    ("phone", ("تليفون", "موبايل", "رقم", "ارقام", "phone", "call", "number")),
    ("alert", ("مشكل", "اعطال", "عطل", "خطا", "problem", "issue", "bug", "error")),
    ("help", ("دعم", "مساعد", "سؤال", "اسئله", "استفسار", "support", "help", "faq")),
    ("cart", ("طلب", "طلبات", "شراء", "متجر", "order", "shop", "store")),
    ("briefcase", ("شغل", "عمل", "وظيف", "work", "job", "office")),
    ("code", ("كود", "برمج", "code", "dev")),
    ("megaphone", ("اعلان", "تسويق", "marketing")),
    ("video", ("فيديو", "يوتيوب", "video", "youtube")),
    ("camera", ("صوره", "صور", "photo", "image")),
    ("music", ("اغاني", "مزيك", "music")),
    ("gift", ("هديه", "هدايا", "gift")),
    ("idea", ("فكره", "افكار", "idea")),
    ("smile", ("ترحيب", "تحيه", "شكر", "welcome", "greeting", "thanks", "hello")),
    ("note", ("ملاحظ", "نوت", "note")),
    ("pinmap", ("عنوان", "عناوين", "مكان", "address", "location")),
    ("lock", ("باسورد", "كلمه السر", "password", "secret")),
    ("chart", ("احصائ", "تقرير", "تقارير", "report", "stats")),
    ("wifi", ("انترنت", "wifi", "internet")),
    ("heart", ("مفضل", "favorite", "love")),
    ("star", ("مهم", "important")),
    ("layers", ("عام", "متنوع", "اخرى", "general", "misc", "other")),
)


def _normalize(text):
    text = (text or "").lower()
    for src, dst in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي"), ("ـ", "")):
        text = text.replace(src, dst)
    return text


def auto_icon(name):
    text = _normalize(name)
    for key, words in _RULES:
        if any(_normalize(word) in text for word in words):
            return key
    return DEFAULT


def icon_for(group):
    """الأيقونة اللي هتظهر: اختيار المستخدم لو موجود، وإلا التلقائي من الاسم."""
    chosen = group.get("icon")
    return chosen if chosen in ICONS else auto_icon(group.get("name"))


_cache = {}


def pixmap(key, color, size=18, ratio=2):
    cache_key = (key, color, size, ratio)
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f"{ICONS.get(key, ICONS[DEFAULT])}</svg>"
    )
    image = QPixmap(size * ratio, size * ratio)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter)
    painter.end()
    image.setDevicePixelRatio(ratio)
    _cache[cache_key] = image
    return image
