"""ترجمات عربية لرسائل التنبيه (نسخة من App.jsx في الواجهة)."""
from datetime import datetime

AR = {
    'empty out': 'خروج الحاوية فارغة',
    'full in': 'دخول الحاوية مشحونة',
    'full out': 'خروج الحاوية مشحونة',
    'empty in': 'إعادة الحاوية فارغة',
    'vessel loaded': 'تحميل على السفينة',
    'vessel discharged': 'تفريغ من السفينة',
    'vessel departed': 'مغادرة السفينة',
    'vessel arrived': 'وصول السفينة',
    'vessel berthed': 'رسو السفينة',
    'transshipment arrived': 'وصول إلى ميناء الترانزيت',
    'transshipment discharged': 'تفريغ في ميناء الترانزيت',
    'transshipment loaded': 'تحميل في ميناء الترانزيت',
    'transshipment departed': 'مغادرة ميناء الترانزيت',
    'gate in': 'دخول البوابة',
    'gate out': 'خروج من البوابة',
    'loaded': 'تم التحميل',
    'discharged': 'تم التفريغ',
    'available': 'متاحة للاستلام',
    'delivered': 'تم التسليم',
    'on ship': 'في البحر',
    'new': 'جديدة',
    'unknown': 'غير معروف',
}

PLACES = {
    'tianjinxingang': 'ميناء تيانجين شينغانغ',
    'tianjin': 'تيانجين',
    'shanghai': 'شنغهاي',
    'nouakchott': 'نواكشوط',
    'ningbo': 'نينغبو',
    'qingdao': 'تشينغداو',
    'shenzhen': 'شنتشن',
    'guangzhou': 'قوانغتشو',
    'singapore': 'سنغافورة',
    'port said': 'بورسعيد',
    'algeciras': 'الجزيرة الخضراء',
    'tanger': 'طنجة المتوسط',
    'tangier': 'طنجة',
    'casablanca': 'الدار البيضاء',
    'dakar': 'داكار',
    'rotterdam': 'روتردام',
    'hamburg': 'هامبورغ',
    'antwerp': 'أنتويرب',
    'valencia': 'فالنسيا',
    'jeddah': 'جدة',
    'dubai': 'دبي',
}


def is_estimate(label: str) -> bool:
    return "(estimated)" in label or "(planned)" in label


def label_ar(label: str) -> str:
    key = label.replace("(estimated)", "").replace("(planned)", "").strip().lower()
    return AR.get(key, label)


def place_ar(name: str) -> str:
    k = (name or "").lower().replace(" pt", "").replace("port ", "").strip()
    hit = next((p for p in sorted(PLACES, key=len, reverse=True) if p in k), None)
    return PLACES[hit] if hit else (name or "")


def when(d) -> str:
    if not d:
        return ""
    if isinstance(d, str):
        d = datetime.fromisoformat(d.replace("Z", "+00:00"))
    return d.strftime("%Y/%m/%d %H:%M")
