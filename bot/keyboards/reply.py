from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Asosiy menyu klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🚕 Taxi"))
    builder.add(KeyboardButton(text="🛒 Commerce"))
    builder.adjust(2)
    builder.add(KeyboardButton(text="📊 Mening buyurtmalarim"))
    builder.add(KeyboardButton(text="⚙️ Sozlamalar"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def get_auth_keyboard() -> ReplyKeyboardMarkup:
    """Autentifikatsiya klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📞 Telefon raqamni yuborish", request_contact=True))
    builder.add(KeyboardButton(text="🔐 Parolni kiriting"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def get_phone_keyboard() -> ReplyKeyboardMarkup:
    """Telefon raqam so'rash klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📞 Telefon raqamni yuborish", request_contact=True))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def get_location_keyboard(has_last_location: bool=False) -> ReplyKeyboardMarkup:
    """Lokatsiya yuborish klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True))
    if has_last_location:
        builder.add(KeyboardButton(text="📍 Oxirgi manzilni ishlatish"))
    builder.add(KeyboardButton(text="🔙 Orqaga"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Bekor qilish klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="❌ Bekor qilish"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def get_back_keyboard() -> ReplyKeyboardMarkup:
    """Orqaga qaytish klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🔙 Orqaga"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def get_taxi_menu_keyboard() -> ReplyKeyboardMarkup:
    """Taxi menyu klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🚖 Yangi buyurtma"))
    builder.add(KeyboardButton(text="📋 Faol buyurtmalar"))
    builder.add(KeyboardButton(text="📊 Tarix"))
    builder.add(KeyboardButton(text="🔙 Asosiy menyu"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def get_commerce_menu_keyboard() -> ReplyKeyboardMarkup:
    """Commerce menyu klaviaturasi"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🏪 Kategoriyalar"))
    builder.add(KeyboardButton(text="🛒 Savatcha"))
    builder.add(KeyboardButton(text="📦 Buyurtmalar"))
    builder.add(KeyboardButton(text="🔙 Asosiy menyu"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)
