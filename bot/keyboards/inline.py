from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_confirm_trip_keyboard(pickup_lat: float, pickup_lng: float, 
                            dropoff_lat: float, dropoff_lng: float) -> InlineKeyboardMarkup:
    """Sayohatni tasdiqlash klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="✅ Tasdiqlash",
        callback_data=f"confirm_trip:{pickup_lat}:{pickup_lng}:{dropoff_lat}:{dropoff_lng}"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ Bekor qilish",
        callback_data="cancel_trip_creation"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_trip_actions_keyboard(trip_id: int) -> InlineKeyboardMarkup:
    """Sayohat harakatlari klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="📍 Lokatsiya",
        callback_data=f"trip_location:{trip_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ Bekor qilish",
        callback_data=f"cancel_trip:{trip_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="📞 Haydovchi",
        callback_data=f"call_driver:{trip_id}"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_category_keyboard(categories: list) -> InlineKeyboardMarkup:
    """Kategoriyalar klaviaturasi"""
    builder = InlineKeyboardBuilder()
    for category in categories:
        builder.add(InlineKeyboardButton(
            text=category['name'],
            callback_data=f"category:{category['id']}"
        ))
    builder.adjust(2)
    return builder.as_markup()


def get_product_keyboard(products: list, category_id: int) -> InlineKeyboardMarkup:
    """Mahsulotlar klaviaturasi"""
    builder = InlineKeyboardBuilder()
    for product in products:
        builder.add(InlineKeyboardButton(
            text=f"{product['name']} - {product['price']} so'm",
            callback_data=f"product:{product['id']}"
        ))
    builder.adjust(1)
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data="back_to_categories"
    ))
    return builder.as_markup()


def get_product_detail_keyboard(product_id: int) -> InlineKeyboardMarkup:
    """Mahsulot tafsilotlari klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="🛒 Savatchaga qo'shish",
        callback_data=f"add_to_cart:{product_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data="back_to_products"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_cart_keyboard(cart_items: list) -> InlineKeyboardMarkup:
    """Savatcha klaviaturasi"""
    builder = InlineKeyboardBuilder()
    for item in cart_items:
        builder.add(InlineKeyboardButton(
            text=f"❌ {item['name']}",
            callback_data=f"remove_from_cart:{item['id']}"
        ))
    builder.adjust(1)
    builder.add(InlineKeyboardButton(
        text="💳 Buyurtma berish",
        callback_data="checkout"
    ))
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data="back_to_categories"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_settings_keyboard() -> InlineKeyboardMarkup:
    """Sozlamalar klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="👤 Profil",
        callback_data="profile"
    ))
    builder.add(InlineKeyboardButton(
        text="🔔 Bildirishnomalar",
        callback_data="notifications"
    ))
    builder.add(InlineKeyboardButton(
        text="🌐 Til",
        callback_data="language"
    ))
    builder.add(InlineKeyboardButton(
        text="❓ Yordam",
        callback_data="help"
    ))
    builder.adjust(2)
    return builder.as_markup()


def get_service_types_keyboard(services: list) -> InlineKeyboardMarkup:
    """Xizmat turlari klaviaturasi"""
    builder = InlineKeyboardBuilder()
    
    for service in services:
        pricing = service.get('pricing', {})
        service_text = f"🚕 {service.get('name', 'Noma\'lum')}"
        service_text += f"\n💰 {pricing.get('sample_fare', 0)} so'm"
        
        builder.add(InlineKeyboardButton(
            text=service_text,
            callback_data=f"select_service:{service.get('id')}"
        ))
    
    builder.adjust(1)
    return builder.as_markup()


def get_service_confirmation_keyboard(service_id: int) -> InlineKeyboardMarkup:
    """Xizmat tasdiqlash klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="✅ Tasdiqlash va trip yaratish",
        callback_data=f"confirm_service:{service_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data="back_to_services"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_note_keyboard() -> InlineKeyboardMarkup:
    """Note so'rash klaviaturasi"""
    builder = InlineKeyboardBuilder()
    
    builder.add(InlineKeyboardButton(
        text="✅ Izoh qo'shish",
        callback_data="add_note:yes"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ Izohsiz",
        callback_data="add_note:no"
    ))
    builder.adjust(2)
    return builder.as_markup()


def get_rating_keyboard(trip_id: int) -> InlineKeyboardMarkup:
    """Driver baholash klaviaturasi"""
    builder = InlineKeyboardBuilder()
    
    # Rating tugmalari
    builder.add(InlineKeyboardButton(
        text="⭐⭐⭐⭐⭐ (5)",
        callback_data=f"rate_trip:{trip_id}:5"
    ))
    builder.add(InlineKeyboardButton(
        text="⭐⭐⭐⭐ (4)",
        callback_data=f"rate_trip:{trip_id}:4"
    ))
    builder.add(InlineKeyboardButton(
        text="⭐⭐⭐ (3)",
        callback_data=f"rate_trip:{trip_id}:3"
    ))
    builder.add(InlineKeyboardButton(
        text="⭐⭐ (2)",
        callback_data=f"rate_trip:{trip_id}:2"
    ))
    builder.add(InlineKeyboardButton(
        text="⭐ (1)",
        callback_data=f"rate_trip:{trip_id}:1"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_trip_status_keyboard(trip_id: int, driver_id: int = None) -> InlineKeyboardMarkup:
    """Sayohat holati klaviaturasi"""
    builder = InlineKeyboardBuilder()
    
    # Faqat bekor qilish tugmasi
    builder.add(InlineKeyboardButton(
        text="🚫 Bekor qilish",
        callback_data=f"cancel_trip:{trip_id}"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_driver_info_keyboard(driver_phone: str) -> InlineKeyboardMarkup:
    """Haydovchi ma'lumotlari klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="📞 Qo'ng'iroq qilish",
        url=f"tel:{driver_phone}"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_help_keyboard() -> InlineKeyboardMarkup:
    """Yordam klaviaturasi"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="📞 Bog'lanish",
        callback_data="contact_support"
    ))
    builder.add(InlineKeyboardButton(
        text="📖 Qo'llanma",
        callback_data="user_guide"
    ))
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data="back_to_settings"
    ))
    builder.adjust(1)
    return builder.as_markup()
