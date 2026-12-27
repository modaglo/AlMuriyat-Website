from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import (
    DEFAULT_BOOKING_HORIZON_DAYS,
    DEFAULT_SESSION_CAPACITY,
    IS_PRODUCTION,
    OWNER_DISPLAY_NAME,
    OWNER_PHONE_SEED,
    OWNER_PIN_SEED,
    OWNER_USERNAME_SEED,
)
from backend.database import Base, engine
from backend.models import Account, GalleryAsset, ScheduleConfig, SessionRule, SiteSetting
from backend.security import hash_pin, normalize_omani_phone, validate_pin

DEFAULT_SESSIONS = [
    ("session_1", "الحصة الأولى", "17:00", "18:00", DEFAULT_SESSION_CAPACITY, 1),
    ("session_2", "الحصة الثانية", "18:00", "19:00", DEFAULT_SESSION_CAPACITY, 2),
    ("session_3", "الحصة الثالثة", "19:00", "20:00", DEFAULT_SESSION_CAPACITY, 3),
]

DEFAULT_SETTINGS = [
    ("hero_eyebrow", "إسطبل الموريات للفروسية", "النص العلوي للواجهة", "hero"),
    ("hero_headline", "أصالة الخيل العربية، وتجربة فروسية راقية", "العنوان الرئيسي", "hero"),
    ("hero_subtitle", "ميدان مهيأ وحصص منظمة بأعداد محدودة تمنح كل فارس تجربة هادئة واحترافية.", "الوصف الرئيسي", "hero"),
    ("about_title", "عن إسطبل الموريات للفروسية", "عنوان صفحة من نحن", "about"),
    ("about_body", "يقدّم إسطبل الموريات للفروسية تجربة تدريب منظمة عبر نظام عضويات واضح وجدولة دقيقة للحصص اليومية. يمكنك تعديل هذا النص من لوحة الإدارة لإضافة نبذة الإسطبل الرسمية وتفاصيل المرافق المعتمدة.", "نبذة الإسطبل (قابلة للتعديل)", "about"),
    ("about_approach", "تركّز الحصص على أعداد محدودة (3 أعضاء كحد أقصى) لضمان الاهتمام الفردي بكل فارس.", "منهج التدريب (قابل للتعديل)", "about"),
    ("service_1_title", "حصص ركوب يومية منظمة", "عنوان الخدمة الأولى", "services"),
    ("service_1_desc", "ثلاث حصص مسائية يومياً من السبت إلى الخميس، مدة كل حصة 60 دقيقة وبسعة قصوى 3 أعضاء.", "وصف الخدمة الأولى", "services"),
    ("service_2_title", "باقات عضوية مرنة (+8 حصص)", "عنوان الخدمة الثانية", "services"),
    ("service_2_desc", "كل باقة تضيف 8 حصص إلى رصيد العضو دون انتهاء صلاحية تلقائي شهرياً أو سنوياً.", "وصف الخدمة الثانية", "services"),
    ("service_3_title", "حجز وإدارة إلكترونية", "عنوان الخدمة الثالثة", "services"),
    ("service_3_desc", "إدارة الحجوزات، متابعة المقاعد المتاحة، والإلغاء المرن قبل أكثر من 15 دقيقة من بدء الحصة.", "وصف الخدمة الثالثة", "services"),
    ("contact_phone", "يُحدّث من قِبل الإدارة — قيد التأكيد", "رقم التواصل العام", "contact"),
    ("contact_location", "يُحدّث من قِبل الإدارة — قيد التأكيد", "الموقع الجغرافي", "contact"),
    ("contact_hours", "السبت – الخميس: 17:00 – 20:00 (الجمعة راحة)", "أوقات الحصص", "contact"),
    ("contact_instagram", "", "رابط إنستغرام (اختياري)", "contact"),
    ("contact_whatsapp", "", "رقم واتساب الرسمي (اختياري)", "contact"),
]

# Strictly the 3 genuine photographs attached in this request
DEFAULT_GALLERY = [
    {
        "title_ar": "أمسية الإسطبل",
        "description_ar": "إطلالة ليلية هادئة لمرافق إسطبل الموريات مع إضاءة الفوانيس الدافئة والخيل في البوكسات.",
        "category": "stable",
        "file_path": "/assets/stable/stable-night-lanterns.jpg",
        "orientation": "portrait",
        "featured": True,
        "sort_order": 1,
    },
    {
        "title_ar": "قفز الحواجز في الميدان",
        "description_ar": "لقطة تدريبية لقفز الحواجز داخل ميدان الإسطبل أمام المبنى الرئيسي.",
        "category": "training",
        "file_path": "/assets/horses/show-jumping-arena.jpg",
        "orientation": "landscape",
        "featured": True,
        "sort_order": 2,
    },
    {
        "title_ar": "الجواد العربي وقت الغروب",
        "description_ar": "جواد عربي أبيض ينطلق بحرية في الميدان تحت إضاءة الغروب الذهبية.",
        "category": "horses",
        "file_path": "/assets/horses/white-arabian-golden-hour.jpg",
        "orientation": "landscape",
        "featured": True,
        "sort_order": 3,
    },
]


def _require_bootstrap_owner_pin() -> str:
    if not OWNER_PIN_SEED:
        env_hint = "in production" if IS_PRODUCTION else "when bootstrapping a new database"
        raise RuntimeError(
            f"OWNER_PIN environment variable is required {env_hint}. "
            "Refusing to create OWNER_ADMIN with a default or empty PIN."
        )
    try:
        return validate_pin(OWNER_PIN_SEED)
    except ValueError as exc:
        raise RuntimeError("OWNER_PIN does not meet the required PIN format (6 digits).") from exc


def init_db_and_seed(db: Session) -> None:
    if not IS_PRODUCTION:
        Base.metadata.create_all(bind=engine)

    owner_phone = normalize_omani_phone(OWNER_PHONE_SEED)
    existing_owner = db.scalar(select(Account).where((Account.role == "OWNER_ADMIN") | (Account.phone == owner_phone)))
    if not existing_owner:
        owner_pin = _require_bootstrap_owner_pin()
        db.add(Account(
            username=OWNER_USERNAME_SEED,
            full_name=OWNER_DISPLAY_NAME,
            phone=owner_phone,
            pin_hash=hash_pin(owner_pin),
            role="OWNER_ADMIN",
            status="active",
            credits=0,
            notes="حساب الإدارة الرئيسي — ليس عضواً ولا يحمل رصيد باقات.",
        ))

    for code, label_ar, st, et, cap, order in DEFAULT_SESSIONS:
        if not db.scalar(select(SessionRule).where(SessionRule.code == code)):
            db.add(SessionRule(code=code, label_ar=label_ar, start_time=st, end_time=et, capacity=cap, is_active=True, sort_order=order))

    if not db.get(ScheduleConfig, 1):
        db.add(ScheduleConfig(id=1, working_weekdays="5,6,0,1,2,3", booking_horizon_days=DEFAULT_BOOKING_HORIZON_DAYS))

    for key, val, label_ar, grp in DEFAULT_SETTINGS:
        if not db.get(SiteSetting, key):
            db.add(SiteSetting(key=key, value=val, label_ar=label_ar, group_name=grp))

    if not db.scalar(select(GalleryAsset.id).limit(1)):
        for item in DEFAULT_GALLERY:
            db.add(GalleryAsset(**item))

    db.commit()
