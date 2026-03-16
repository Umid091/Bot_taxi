from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext

from bot.keyboards.reply import get_main_menu_keyboard, get_commerce_menu_keyboard, get_back_keyboard
from bot.keyboards.inline import get_category_keyboard, get_product_keyboard, get_product_detail_keyboard, get_cart_keyboard
from bot.services.api_client import api_client
from bot.states.user_states import CommerceStates, UserStates

router = Router()


@router.message(F.text == "🛒 Commerce")
async def handle_commerce_menu(message: types.Message, state: FSMContext):
    """Commerce menyu ochish"""
    user_data = await state.get_data()
    
    if not user_data.get('is_authenticated'):
        await message.answer(
            "❌ Avval tizimga kiring!",
            reply_markup=get_auth_keyboard()
        )
        return
    
    await message.answer(
        "🛒 *Commerce xizmati*\n\n"
        "Quyidagi xizmatlardan birini tanlang:",
        reply_markup=get_commerce_menu_keyboard()
    )
    
    await state.set_state(CommerceStates.browsing_categories)


@router.message(F.text == "🏪 Kategoriyalar", CommerceStates.browsing_categories)
async def handle_categories(message: types.Message, state: FSMContext):
    """Kategoriyalarni ko'rsatish"""
    await message.answer("🔄 Kategoriyalar yuklanmoqda...")
    
    try:
        # Bu yerda backend API ga so'rov yuborish kerak
        # Hozircha misol kategoriyalar
        categories = [
            {"id": 1, "name": "🍔 Fast Food"},
            {"id": 2, "name": "🥐 Nonushta"},
            {"id": 3, "name": "🥤 Ichimliklar"},
            {"id": 4, "name": "🍰 Shirinliklar"},
            {"id": 5, "name": "🥗 Salatlar"},
            {"id": 6, "name": "🍕 Pitsa"}
        ]
        
        if categories:
            await message.answer(
                "🏪 *Kategoriyalar:*\n\n"
                "Kategoriyani tanlang:",
                reply_markup=get_category_keyboard(categories)
            )
        else:
            await message.answer(
                "🏪 Hozircha kategoriyalar mavjud emas.",
                reply_markup=get_commerce_menu_keyboard()
            )
    
    except Exception as e:
        await message.answer(
            f"❌ Kategoriyalarni yuklashda xatolik: {str(e)}",
            reply_markup=get_commerce_menu_keyboard()
        )


@router.callback_query(F.data.startswith("category:"))
async def handle_category_selection(callback: types.CallbackQuery, state: FSMContext):
    """Kategoriyani tanlash"""
    await callback.answer("Mahsulotlar yuklanmoqda...")
    
    category_id = int(callback.data.split(":")[1])
    
    try:
        # Bu yerda backend API ga so'rov yuborish kerak
        # Hozircha misol mahsulotlar
        products = [
            {"id": 1, "name": "Lavash", "price": 25000, "category_id": category_id},
            {"id": 2, "name": "Shaurma", "price": 20000, "category_id": category_id},
            {"id": 3, "name": "Burger", "price": 30000, "category_id": category_id},
            {"id": 4, "name": "Hot Dog", "price": 15000, "category_id": category_id}
        ]
        
        if products:
            await callback.message.answer(
                f"📦 *Mahsulotlar:*\n\n"
                "Mahsulotni tanlang:",
                reply_markup=get_product_keyboard(products, category_id)
            )
        else:
            await callback.message.answer(
                "📦 Bu kategoriyada mahsulotlar mavjud emas.",
                reply_markup=get_category_keyboard([
                    {"id": 1, "name": "🍔 Fast Food"},
                    {"id": 2, "name": "🥐 Nonushta"},
                    {"id": 3, "name": "🥤 Ichimliklar"}
                ])
            )
    
    except Exception as e:
        await callback.message.answer(
            f"❌ Mahsulotlarni yuklashda xatolik: {str(e)}",
            reply_markup=get_commerce_menu_keyboard()
        )


@router.callback_query(F.data.startswith("product:"))
async def handle_product_selection(callback: types.CallbackQuery, state: FSMContext):
    """Mahsulotni tanlash"""
    await callback.answer("Mahsulot ma'lumotlari yuklanmoqda...")
    
    product_id = int(callback.data.split(":")[1])
    
    try:
        # Bu yerda backend API ga so'rov yuborish kerak
        # Hozircha misol mahsulot ma'lumotlari
        product = {
            "id": product_id,
            "name": f"Mahsulot {product_id}",
            "price": 25000,
            "description": "Bu mahsulotning tavsifi. Juda mazali va sifatli mahsulot.",
            "image_url": None
        }
        
        product_text = f"📦 *{product['name']}*\n\n"
        product_text += f"💰 Narxi: {product['price']} so'm\n\n"
        product_text += f"📝 *Tavsif:*\n{product['description']}\n\n"
        
        await callback.message.answer(
            product_text,
            reply_markup=get_product_detail_keyboard(product_id)
        )
    
    except Exception as e:
        await callback.message.answer(
            f"❌ Mahsulot ma'lumotlarini yuklashda xatolik: {str(e)}",
            reply_markup=get_commerce_menu_keyboard()
        )


@router.callback_query(F.data.startswith("add_to_cart:"))
async def handle_add_to_cart(callback: types.CallbackQuery, state: FSMContext):
    """Mahsulotni savatchaga qo'shish"""
    await callback.answer("Savatchaga qo'shildi!")
    
    product_id = int(callback.data.split(":")[1])
    user_data = await state.get_data()
    
    # Savatchani olish
    cart = user_data.get('cart', [])
    
    # Mahsulotni savatchaga qo'shish
    cart.append({
        "id": product_id,
        "name": f"Mahsulot {product_id}",
        "price": 25000,
        "quantity": 1
    })
    
    await state.update_data(cart=cart)
    
    await callback.message.answer(
        f"✅ Mahsulot savatchaga qo'shildi!\n\n"
        f"🛒 Savatchadagi mahsulotlar soni: {len(cart)}",
        reply_markup=get_product_detail_keyboard(product_id)
    )


@router.callback_query(F.data == "back_to_categories")
async def handle_back_to_categories(callback: types.CallbackQuery, state: FSMContext):
    """Kategoriyalarga qaytish"""
    await callback.answer("Kategoriyalarga qaytish")
    
    categories = [
        {"id": 1, "name": "🍔 Fast Food"},
        {"id": 2, "name": "🥐 Nonushta"},
        {"id": 3, "name": "🥤 Ichimliklar"},
        {"id": 4, "name": "🍰 Shirinliklar"},
        {"id": 5, "name": "🥗 Salatlar"},
        {"id": 6, "name": "🍕 Pitsa"}
    ]
    
    await callback.message.answer(
        "🏪 *Kategoriyalar:*\n\n"
        "Kategoriyani tanlang:",
        reply_markup=get_category_keyboard(categories)
    )


@router.callback_query(F.data == "back_to_products")
async def handle_back_to_products(callback: types.CallbackQuery, state: FSMContext):
    """Mahsulotlarga qaytish"""
    await callback.answer("Mahsulotlarga qaytish")
    
    # Oxirgi kategoriyani olish
    user_data = await state.get_data()
    last_category_id = user_data.get('last_category_id', 1)
    
    products = [
        {"id": 1, "name": "Lavash", "price": 25000, "category_id": last_category_id},
        {"id": 2, "name": "Shaurma", "price": 20000, "category_id": last_category_id},
        {"id": 3, "name": "Burger", "price": 30000, "category_id": last_category_id},
        {"id": 4, "name": "Hot Dog", "price": 15000, "category_id": last_category_id}
    ]
    
    await callback.message.answer(
        f"📦 *Mahsulotlar:*\n\n"
        "Mahsulotni tanlang:",
        reply_markup=get_product_keyboard(products, last_category_id)
    )


@router.message(F.text == "🛒 Savatcha", CommerceStates.browsing_categories)
async def handle_view_cart(message: types.Message, state: FSMContext):
    """Savatchani ko'rish"""
    user_data = await state.get_data()
    cart = user_data.get('cart', [])
    
    if not cart:
        await message.answer(
            "🛒 Savatchangiz bo'sh!\n\n"
            "Kategoriyalardan mahsulot tanlang:",
            reply_markup=get_commerce_menu_keyboard()
        )
        return
    
    cart_text = "🛒 *Sizning savatchangiz:*\n\n"
    total_price = 0
    
    for item in cart:
        cart_text += f"📦 {item['name']} - {item['price']} so'm\n"
        total_price += item['price']
    
    cart_text += f"\n💰 *Jami:* {total_price} so'm"
    
    await message.answer(
        cart_text,
        reply_markup=get_cart_keyboard(cart)
    )


@router.callback_query(F.data.startswith("remove_from_cart:"))
async def handle_remove_from_cart(callback: types.CallbackQuery, state: FSMContext):
    """Savatchadan mahsulotni olib tashlash"""
    await callback.answer("Mahsulot savatchadan olib tashlandi")
    
    item_id = int(callback.data.split(":")[1])
    user_data = await state.get_data()
    cart = user_data.get('cart', [])
    
    # Mahsulotni savatchadan olib tashlash
    cart = [item for item in cart if item['id'] != item_id]
    
    await state.update_data(cart=cart)
    
    if cart:
        cart_text = "🛒 *Sizning savatchangiz:*\n\n"
        total_price = 0
        
        for item in cart:
            cart_text += f"📦 {item['name']} - {item['price']} so'm\n"
            total_price += item['price']
        
        cart_text += f"\n💰 *Jami:* {total_price} so'm"
        
        await callback.message.answer(
            cart_text,
            reply_markup=get_cart_keyboard(cart)
        )
    else:
        await callback.message.answer(
            "🛒 Savatchangiz bo'sh!\n\n"
            "Kategoriyalardan mahsulot tanlang:",
            reply_markup=get_commerce_menu_keyboard()
        )


@router.callback_query(F.data == "checkout")
async def handle_checkout(callback: types.CallbackQuery, state: FSMContext):
    """Buyurtmani rasmiylashtirish"""
    user_data = await state.get_data()
    cart = user_data.get('cart', [])
    
    if not cart:
        await callback.answer("Savatcha bo'sh!")
        return
    
    await callback.answer("Buyurtma rasmiylashtirilmoqda...")
    
    total_price = sum(item['price'] for item in cart)
    
    order_text = "📋 *Buyurtma ma'lumotlari:*\n\n"
    order_text += "🛒 *Mahsulotlar:*\n"
    
    for item in cart:
        order_text += f"  • {item['name']} - {item['price']} so'm\n"
    
    order_text += f"\n💰 *Jami summa:* {total_price} so'm\n\n"
    order_text += "📍 Yetkazish manzili: Kerak bo'lsa, manzilingizni yuboring\n\n"
    order_text += "✅ Buyurtmani tasdiqlaysizmi?"
    
    await callback.message.answer(
        order_text,
        reply_markup=get_back_keyboard()
    )


@router.message(F.text == "📦 Buyurtmalar", CommerceStates.browsing_categories)
async def handle_order_history(message: types.Message, state: FSMContext):
    """Buyurtmalar tarixi"""
    await message.answer(
        "📦 *Buyurtmalar tarixi*\n\n"
        "Hozircha buyurtmalar tarixi mavjud emas.\n"
        "Birinchi buyurtmani bering va u shu yerda ko'rinadi.",
        reply_markup=get_commerce_menu_keyboard()
    )


@router.message(F.text == "🔙 Asosiy menyu")
async def handle_back_to_main_from_commerce(message: types.Message, state: FSMContext):
    """Commerce menyusidan asosiy menuga qaytish"""
    await message.answer(
        "🏠 Asosiy menyu:",
        reply_markup=get_main_menu_keyboard()
    )
    await state.set_state(UserStates.main_menu)
