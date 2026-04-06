from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext

from bot.keyboards.reply import get_main_menu_keyboard, get_location_keyboard
from bot.keyboards.inline_commerce import (
    get_commerce_categories_keyboard,
    get_commerce_stores_keyboard,
    get_commerce_products_keyboard,
    get_commerce_product_detail_keyboard,
    get_commerce_cart_keyboard
)
from bot.services.api_client import api_client
from bot.states.user_states import CommerceStates, UserStates

router = Router()


@router.message(F.text == "🛒 Commerce")
async def handle_commerce_menu(message: types.Message, state: FSMContext):
    """Commerce menyu - Lokatsiya so'rash"""
    user_data = await state.get_data()
    last_lat = user_data.get("user_lat")
    last_lng = user_data.get("user_lng")
    
    # TZ: Oxirgi manzilni ishlatish tugmasi
    reply_markup = get_location_keyboard(has_last_location=bool(last_lat and last_lng))
    
    await message.answer(
        "📍 <b>Buyurtma berish uchun joylashuvingizni yuboring</b>\n\n"
        "Xaritadan lokatsiyani tanlang yoki 'Oxirgi manzil' tugmasini bosing:",
        reply_markup=reply_markup,
        parse_mode="HTML"
    )
    
    await state.set_state(CommerceStates.waiting_ecommerce_location)


@router.message(F.text == "📊 Mening buyurtmalarim")
async def handle_my_commerce_orders(message: types.Message, state: FSMContext):
    """Oziq-ovqat buyurtmalari tarixini ko'rsatish"""
    telegram_id = message.from_user.id
    
    loading_msg = await message.answer("🔄 Buyurtmalar tarixi yuklanmoqda...", parse_mode="HTML")
    
    try:
        response = await api_client.get_commerce_orders(telegram_id)
        
        if response and response.get("success") and response.get("orders"):
            orders = response["orders"]
            text = "📋 <b>Sizning Oziq-ovqat buyurtmalaringiz:</b>\n\n"
            
            for order in orders:
                status_emoji = {
                    "pending": "⏳ Kutilmoqda",
                    "in_progress": "👨‍🍳 Tayyorlanmoqda",
                    "delivering": "🚕 Yo'lda",
                    "completed": "✅ Yetkazilgan",
                    "cancelled": "❌ Bekor qilingan"
                }.get(order.get("status", ""), f"🔄 {order.get('status')}")
                
                text += f"🔖 <b>Buyurtma #{order['id']}</b>\n"
                text += f"🏬 Restoran: {order.get('store_name', 'Noma\'lum')}\n"
                text += f"📅 Sana: {order.get('date', '')}\n"
                text += f"📊 Holat: {status_emoji}\n"
                text += f"💰 Jami summa: <b>{order.get('total_amount', 0)} so'm</b>\n"
                
                items = order.get('items', [])
                if items:
                    text += "📦 Mahsulotlar:\n"
                    for item in items:
                        text += f"  - {item['name']} (x{item.get('quantity', 1)})\n"
                
                text += "——————————————\n"
            
            await loading_msg.edit_text(text, parse_mode="HTML")
        else:
            await loading_msg.edit_text(
                "📭 <b>Sizda hali oziq-ovqat buyurtmalari mavjud emas.</b>\n\n"
                "Buyurtma berish uchun <b>🛒 Commerce</b> tugmasini bosing.",
                parse_mode="HTML"
            )
            
    except Exception as e:
        await loading_msg.edit_text("❌ Buyurtmalarni yuklashda xatolik yuz berdi.", parse_mode="HTML")


@router.message(F.location, CommerceStates.waiting_ecommerce_location)
async def handle_ecommerce_location(message: types.Message, state: FSMContext):
    """Lokatsiya qabul qilish (Telegram mobile)"""
    lat = message.location.latitude
    lng = message.location.longitude
    await process_location(message, state, lat, lng)

@router.message(F.text, CommerceStates.waiting_ecommerce_location)
async def handle_ecommerce_location_text(message: types.Message, state: FSMContext):
    if message.text == "🔙 Orqaga":
        await message.answer("🏠 Asosiy menyu:", reply_markup=get_main_menu_keyboard())
        await state.set_state(UserStates.main_menu)
        return
        
    if message.text == "📍 Oxirgi manzilni ishlatish":
        user_data = await state.get_data()
        lat = user_data.get("user_lat")
        lng = user_data.get("user_lng")
        if lat and lng:
            await process_location(message, state, lat, lng)
            return
        else:
            await message.answer("Oxirgi manzil topilmadi. Iltimos yangi lokatsiya yuboring.")
            return

    # TZ bo'yicha har qanday matn yozsa ham markazga yo'naltirish (simulyatsiya)
    lat = 41.3111
    lng = 69.2797
    await process_location(message, state, lat, lng)

async def process_location(message: types.Message, state: FSMContext, lat: float, lng: float):
    # Desktopda sezdirmasdan yuklash uchun o'zgarish 
    temp_msg = await message.answer("🔄 Kategoriyalar yuklanmoqda...", reply_markup=types.ReplyKeyboardRemove())
    
    try:
        stores = await api_client.get_nearby_stores(lat, lng)
        
        if not stores:
            await temp_msg.delete()
            await message.answer("😔 Afsuski, atrofda yetkazib berish xizmati yo'q.", reply_markup=get_main_menu_keyboard())
            await state.set_state(UserStates.main_menu)
            return

        # TZ asosida faqat bor bo'lgan High-level kategoriyalarni aniqlash
        available_categories = set([s.get('category') for s in stores if s.get('category')])
        categories = []
        if 'food' in available_categories:
            categories.append({"id": "food", "name": "🍔 Ovqat"})
        if 'market' in available_categories:
            categories.append({"id": "market", "name": "🛒 Market"})
        if 'pharmacy' in available_categories:
            categories.append({"id": "pharmacy", "name": "💊 Dorixona"})
        
        # Hotirada faqat eng kerakli user informatsiyasigina qoladi
        await state.update_data(
            user_lat=lat, 
            user_lng=lng,
            nearby_categories=categories
        )
        
        await temp_msg.delete()
        await message.answer(
            "📦 <b>Nima buyurtma qilmoqchisiz?</b>",
            reply_markup=get_commerce_categories_keyboard(categories),
            parse_mode="HTML"
        )
        await state.set_state(CommerceStates.browsing_commerce_categories)
        
    except Exception as e:
        await message.answer("❌ Xatolik yuz berdi.", reply_markup=get_main_menu_keyboard())
        await state.set_state(UserStates.main_menu)


@router.callback_query(F.data == "com_back_to_cat")
async def handle_back_to_categories(callback: types.CallbackQuery, state: FSMContext):
    """Kategoriyalarga qaytish"""
    user_data = await state.get_data()
    categories = user_data.get('nearby_categories', [])
    
    await callback.message.edit_text(
        "📦 Nima buyurtma qilmoqchisiz? Kategoriyalarni tanlang:",
        reply_markup=get_commerce_categories_keyboard(categories),
        parse_mode="HTML"
    )
    await state.set_state(CommerceStates.browsing_commerce_categories)


@router.callback_query(F.data.startswith("com_cat:"))
async def handle_category_selection(callback: types.CallbackQuery, state: FSMContext):
    """Kategoriya tanlanganda do'konlarni chiqarish (API orqali)"""
    try:
        category_slug = callback.data.split(":")[1]
        user_data = await state.get_data()
        
        lat = user_data.get('user_lat')
        lng = user_data.get('user_lng')
        
        if not lat or not lng:
            await callback.answer("Session tugagan. Boshidan boshlang.", show_alert=True)
            return
            
        stores = await api_client.get_stores_by_category(category_slug, lat, lng)
        
        await state.update_data(current_category_slug=category_slug, current_stores=stores)
        
        # TZ: Bo'limga qarab matnni o'zgartirish
        prompt_text = "🍔 <b>Restoranni tanlang:</b>" if category_slug == "food" else "🏪 <b>Do'konni tanlang:</b>"
        
        await callback.message.edit_text(
            f"{prompt_text}\nMahsulot buyurtma qilish uchun birini tanlang:",
            reply_markup=get_commerce_stores_keyboard(stores, category_slug),
            parse_mode="HTML"
        )
        await state.set_state(CommerceStates.browsing_commerce_stores)
        
    except Exception as e:
        await callback.answer("Tanlashda xatolik yuz berdi", show_alert=True)


@router.callback_query(F.data == "com_back_to_stores")
async def handle_back_to_stores(callback: types.CallbackQuery, state: FSMContext):
    """Do'konlarga qaytish (API orqali qayta so'rov)"""
    user_data = await state.get_data()
    category_slug = user_data.get('current_category_slug')
    lat = user_data.get('user_lat')
    lng = user_data.get('user_lng')
    
    if not (lat and lng and category_slug):
        await callback.answer("Session tugagan. Boshidan boshlang.", show_alert=True)
        return
        
    stores = await api_client.get_stores_by_category(category_slug, lat, lng)
    
    prompt_text = "🍔 <b>Restoranni tanlang:</b>" if category_slug == "food" else "🏪 <b>Do'konni tanlang:</b>"
    
    await callback.message.edit_text(
        f"{prompt_text}\nMahsulot buyurtma qilish uchun birini tanlang:",
        reply_markup=get_commerce_stores_keyboard(stores, category_slug),
        parse_mode="HTML"
    )
    await state.set_state(CommerceStates.browsing_commerce_stores)


@router.callback_query(F.data.startswith("com_store:"))
async def handle_store_selection(callback: types.CallbackQuery, state: FSMContext):
    """Do'kon tanlanganda mahsulotlarni chiqarish"""
    try:
        store_id = int(callback.data.split(":")[1])
        await state.update_data(current_store_id=store_id)
        
        products = await api_client.get_store_products(store_id)
        
        await callback.message.edit_text(
            "🍔 Menyudan o'zingizga yoqqan mahsulotni tanlang:",
            reply_markup=get_commerce_products_keyboard(products, store_id),
            parse_mode="HTML"
        )
        await state.set_state(CommerceStates.browsing_commerce_products)
        
    except Exception as e:
        await callback.answer("Do'konni ochishda xatolik yuz berdi", show_alert=True)


@router.callback_query(F.data.startswith("com_prod:"))
async def handle_product_selection(callback: types.CallbackQuery, state: FSMContext):
    """Mahsulot ustiga bosilganda detallarini ko'rsatish"""
    try:
        parts = callback.data.split(":")[1].split("_")
        product_id = int(parts[0])
        store_id = int(parts[1])
        
        user_data = await state.get_data()
        cart = user_data.get('cart', [])
        cart_count = len(cart)
        
        product = await api_client.get_product_detail(product_id)
        
        if product:
            text = f"📦 <b>{product['name']}</b>\n"
            text += f"💰 Narxi: {product['price']} so'm\n"
            
            await callback.message.edit_text(
                text,
                reply_markup=get_commerce_product_detail_keyboard(product_id, store_id, cart_count),
                parse_mode="HTML"
            )
        else:
            await callback.answer("Mahsulot topilmadi", show_alert=True)
    except Exception as e:
        await callback.answer("Mahsulotni yuklashda xatolik", show_alert=True)


@router.callback_query(F.data.startswith("com_add_cart:"))
async def handle_add_cart(callback: types.CallbackQuery, state: FSMContext):
    """Savatga qo'shish"""
    try:
        product_id = int(callback.data.split(":")[1])
        product = await api_client.get_product_detail(product_id)
        
        if product:
            user_data = await state.get_data()
            cart = user_data.get('cart', [])
            
            cart.append({
                "id": product['id'],
                "name": product['name'],
                "price": product['price']
            })
            
            await state.update_data(cart=cart)
            
            store_id = user_data.get('current_store_id', 1)
            
            await callback.answer("✅ Savatga qo'shildi!")
            await callback.message.edit_reply_markup(
                reply_markup=get_commerce_product_detail_keyboard(product_id, store_id, len(cart))
            )
        else:
            await callback.answer("Mahsulot xatosi", show_alert=True)
    except Exception as e:
        await callback.answer("Savatga qo'shishda xato!", show_alert=True)


@router.callback_query(F.data == "com_view_cart")
async def handle_view_cart(callback: types.CallbackQuery, state: FSMContext):
    """Savatchani ko'rish"""
    user_data = await state.get_data()
    cart = user_data.get('cart', [])
    
    if not cart:
        await callback.answer("Savatcha bo'sh!", show_alert=True)
        return
        
    total = sum([item['price'] for item in cart])
    text = "🛒 <b>Sizning savatchangiz:</b>\n\n"
    for i, item in enumerate(cart, 1):
        text += f"{i}. {item['name']} - {item['price']} so'm\n"
    
    text += f"\n💰 <b>Jami:</b> {total} so'm"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_commerce_cart_keyboard(cart),
        parse_mode="HTML"
    )
    await state.set_state(CommerceStates.viewing_cart)


@router.callback_query(F.data.startswith("com_rm_cart:"))
async def handle_remove_from_cart(callback: types.CallbackQuery, state: FSMContext):
    """Savatchadan o'chirish"""
    try:
        idx = int(callback.data.split(":")[1])
        user_data = await state.get_data()
        cart = user_data.get('cart', [])
        
        if 0 <= idx < len(cart):
            cart.pop(idx)
            await state.update_data(cart=cart)
            
        if not cart:
            await callback.answer("Savat bo'shab qoldi")
            await handle_back_to_stores(callback, state)
            return
            
        total = sum([item['price'] for item in cart])
        text = "🛒 <b>Sizning savatchangiz:</b>\n\n"
        for i, item in enumerate(cart, 1):
            text += f"{i}. {item['name']} - {item['price']} so'm\n"
        text += f"\n💰 <b>Jami:</b> {total} so'm"
        
        await callback.message.edit_text(text, reply_markup=get_commerce_cart_keyboard(cart), parse_mode="HTML")
    except Exception as e:
        await callback.answer("Xatolik xuz berdi", show_alert=True)


@router.callback_query(F.data == "com_checkout")
async def handle_checkout(callback: types.CallbackQuery, state: FSMContext):
    """Buyurtmani tasdiqlash va backendga yuborish"""
    try:
        user_data = await state.get_data()
        cart = user_data.get('cart', [])
        
        if not cart:
            await callback.answer("Savatingiz bo'sh!", show_alert=True)
            return
            
        lat = user_data.get("user_lat", 0.0)
        lng = user_data.get("user_lng", 0.0)
        telegram_id = callback.from_user.id
            
        # Asl Backendga so'rov jonatish joyi!
        order_result = await api_client.create_commerce_order(
            telegram_id=telegram_id,
            cart=cart,
            lat=lat,
            lng=lng
        )
        
        if order_result and order_result.get('success'):
            product_total = sum([item['price'] for item in cart])
            
            # TZ: Delivery narxi qo'shiladi
            current_stores = user_data.get('current_stores', [])
            store_id = user_data.get('current_store_id')
            selected_store = next((s for s in current_stores if s['id'] == store_id), {})
            delivery_price = selected_store.get('delivery_price', 0)
            
            total_sum = product_total + delivery_price
            order_id = order_result.get('order_id', 'Noma\'lum')
            
            await state.update_data(cart=[]) # Savatni tozalash
            
            text = (
                f"✅ <b>Buyurtma muvaffaqiyatli qabul qilindi!</b> 🎉\n\n"
                f"🔢 Buyurtma raqami: <b>#{order_id}</b>\n"
                f"🍔 Mahsulotlar: <b>{product_total} so'm</b>\n"
                f"🚚 Yetkazib berish: <b>{delivery_price} so'm</b>\n"
                f"💰 Jami summa: <b>{total_sum} so'm</b>.\n\n"
                f"Kuryer tez orada yetib keladi. Xaridingiz uchun rahmat!"
            )
            
            await callback.message.edit_text(text, parse_mode="HTML")
            
            await callback.message.answer(
                "🏠 Asosiy menyu:",
                reply_markup=get_main_menu_keyboard(),
                parse_mode="HTML"
            )
            await state.set_state(UserStates.main_menu)
        else:
            await callback.answer("Buyurtma berishda xatolik yuz berdi!", show_alert=True)
            
    except Exception as e:
        await callback.answer("Tizimda xatolik yuz berdi", show_alert=True)

