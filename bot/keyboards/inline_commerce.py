from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_commerce_categories_keyboard(categories: list) -> InlineKeyboardMarkup:
    """Yaqin atrofga asoslangan kategoriyalarni chiqarish"""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.add(InlineKeyboardButton(text=cat['name'], callback_data=f"com_cat:{cat['id']}"))
    builder.adjust(2)
    return builder.as_markup()

def get_commerce_stores_keyboard(stores: list, category_id: str) -> InlineKeyboardMarkup:
    """Kategoriyadagi do'kon/restoranlarni baholar va eltish narxi bilan chiqarish"""
    builder = InlineKeyboardBuilder()
    for store in stores:
        text = f"{store['name']} ⭐️{store.get('rating', 'Yangi')} | ⏱{store.get('delivery_time', 0)}m | 🚚{store.get('delivery_price', 0)} UZS"
        builder.add(InlineKeyboardButton(text=text, callback_data=f"com_store:{store['id']}"))
    builder.adjust(1)
    builder.add(InlineKeyboardButton(text="🔙 Kategoriyalarga qaytish", callback_data="com_back_to_cat"))
    return builder.as_markup()

def get_commerce_products_keyboard(products: list, store_id: int) -> InlineKeyboardMarkup:
    """Restoran menyusi va mahsulotlar"""
    builder = InlineKeyboardBuilder()
    for product in products:
        text = f"{product['name']} - {product['price']} so'm"
        builder.add(InlineKeyboardButton(text=text, callback_data=f"com_prod:{product['id']}_{store_id}"))
    builder.adjust(1)
    # Savatga o'tish tugmasi
    builder.row(InlineKeyboardButton(text="🛒 Savatchaga o'tish", callback_data="com_view_cart"))
    builder.row(InlineKeyboardButton(text="🔙 Do'konlarga qaytish", callback_data="com_back_to_stores"))
    return builder.as_markup()

def get_commerce_product_detail_keyboard(product_id: int, store_id: int, cart_count: int = 0) -> InlineKeyboardMarkup:
    """Mahsulot tafsilotlari va savatga qo'shish"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="➕ Savatga qo'shish", callback_data=f"com_add_cart:{product_id}"))
    
    if cart_count > 0:
        builder.add(InlineKeyboardButton(text=f"🛒 Savat ({cart_count})", callback_data="com_view_cart"))
        
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="🔙 Menyuga qaytish", callback_data=f"com_store:{store_id}"))
    return builder.as_markup()

def get_commerce_cart_keyboard(cart: list) -> InlineKeyboardMarkup:
    """Savatcha va checkout tugmalari"""
    builder = InlineKeyboardBuilder()
    for i, item in enumerate(cart):
        text = f"❌ {item['name']} ni o'chirish"
        builder.add(InlineKeyboardButton(text=text, callback_data=f"com_rm_cart:{i}"))
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="✅ Buyurtma berish (Checkout)", callback_data="com_checkout"))
    builder.row(InlineKeyboardButton(text="🔙 Do'kon tanlash", callback_data="com_back_to_stores"))
    return builder.as_markup()
