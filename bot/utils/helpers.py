import re
from typing import Optional, Dict, Any
from aiogram.types import Message, Location
from datetime import datetime


def format_phone_number(phone: str) -> str:
    """Telefon raqamini formatlash"""
    # Raqamlardan tashqari belgilarni olib tashlash
    phone = re.sub(r'[^\d]', '', phone)
    
    # 998 prefiksi bo'lmasa qo'shish
    if not phone.startswith('998'):
        if len(phone) == 9:  # XX XXX XX XX format
            phone = '998' + phone
        elif len(phone) == 12 and phone.startswith('+'):
            phone = phone[1:]  # + belgisini olib tashlash
    
    # + belgisini qo'shish
    if not phone.startswith('+'):
        phone = '+' + phone
    
    return phone


def validate_phone_number(phone: str) -> bool:
    """Telefon raqamini tekshirish"""
    phone = format_phone_number(phone)
    # Uzbekiston telefon raqami formati: +998 XX XXX XX XX
    pattern = r'^\+998\d{9}$'
    return bool(re.match(pattern, phone))


def format_price(price: int) -> str:
    """Narxni formatlash"""
    return f"{price:,}".replace(",", " ") + " so'm"


def format_datetime(dt: Optional[str]) -> str:
    """Vaqtni formatlash"""
    if not dt:
        return "Noma'lum"
    
    try:
        # ISO formatdagi vaqtni parse qilish
        dt_obj = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        return dt_obj.strftime("%d.%m.%Y %H:%M")
    except:
        return dt


def get_trip_status_emoji(status: str) -> str:
    """Sayohat holati uchun emoji"""
    status_emojis = {
        'pending': '⏳',
        'accepted': '✅',
        'in_progress': '🚗',
        'completed': '✅',
        'cancelled': '❌',
        'driver_assigned': '👨‍✈️'
    }
    return status_emojis.get(status, '❓')


def get_trip_status_text(status: str) -> str:
    """Sayohat holati uchun matn"""
    status_texts = {
        'pending': 'Kutilmoqda',
        'accepted': 'Qabul qilindi',
        'in_progress': 'Yo\'lda',
        'completed': 'Bajarildi',
        'cancelled': 'Bekor qilindi',
        'driver_assigned': 'Haydovchi tayinlandi'
    }
    return status_texts.get(status, 'Noma\'lum')


def format_location(location: Location) -> str:
    """Lokatsiyani formatlash"""
    return f"📍 {location.latitude:.6f}, {location.longitude:.6f}"


def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Ikki nuqta orasidagi masofani hisoblash (km)"""
    from math import radians, cos, sin, asin, sqrt
    
    # Earth radius in kilometers
    R = 6371
    
    # convert decimal degrees to radians 
    lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
    
    # haversine formula 
    dlng = lng2 - lng1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
    c = 2 * asin(sqrt(a)) 
    
    return R * c


def format_distance(distance: float) -> str:
    """Masofani formatlash"""
    if distance < 1:
        return f"{int(distance * 1000)} m"
    else:
        return f"{distance:.1f} km"


def escape_markdown(text: str) -> str:
    """Markdown belgilarini escape qilish"""
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return ''.join(f'\\{char}' if char in escape_chars else char for char in text)


def truncate_text(text: str, max_length: int = 100) -> str:
    """Matnni qisqartirish"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."


def validate_password(password: str) -> Dict[str, Any]:
    """Parolni tekshirish"""
    result = {
        'is_valid': True,
        'errors': []
    }
    
    if len(password) < 6:
        result['is_valid'] = False
        result['errors'].append("Parol kamida 6 ta belgidan iborat bo'lishi kerak")
    
    if len(password) > 20:
        result['is_valid'] = False
        result['errors'].append("Parol 20 ta belgidan oshmasligi kerak")
    
    if not re.search(r'[a-zA-Z]', password):
        result['is_valid'] = False
        result['errors'].append("Parolda kamida bitta harf bo'lishi kerak")
    
    if not re.search(r'\d', password):
        result['is_valid'] = False
        result['errors'].append("Parolda kamida bitta raqam bo'lishi kerak")
    
    return result


def get_user_full_name(message: Message) -> str:
    """Foydalanuvchi to'liq ismini olish"""
    if message.from_user.full_name:
        return message.from_user.full_name
    elif message.from_user.first_name:
        if message.from_user.last_name:
            return f"{message.from_user.first_name} {message.from_user.last_name}"
        else:
            return message.from_user.first_name
    else:
        return f"User {message.from_user.id}"


def is_admin(user_id: int) -> bool:
    """Admin ekanligini tekshirish"""
    from bot.config import config
    return user_id in config.ADMIN_IDS


def log_user_action(user_id: int, action: str, details: Optional[str] = None):
    """Foydalanuvchi harakatini log qilish"""
    import logging
    logger = logging.getLogger(__name__)
    
    log_message = f"User {user_id}: {action}"
    if details:
        log_message += f" - {details}"
    
    logger.info(log_message)


def create_error_message(error: Exception, context: str = "") -> str:
    """Xatolik xabarini yaratish"""
    error_text = f"❌ Xatolik yuz berdi"
    
    if context:
        error_text += f" ({context})"
    
    if config.DEBUG:
        error_text += f":\n`{escape_markdown(str(error))}`"
    else:
        error_text += ". Iltimos, qaytadan urinib ko'ring."
    
    return error_text
