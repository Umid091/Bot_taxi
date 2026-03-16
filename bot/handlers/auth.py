import re
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import Filter
from aiogram.types import CallbackQuery

from bot.keyboards.reply import get_main_menu_keyboard, get_phone_keyboard, get_back_keyboard, get_auth_keyboard, get_location_keyboard
from bot.keyboards.inline import get_service_types_keyboard, get_service_confirmation_keyboard, get_trip_status_keyboard
from bot.services.api_client import api_client
from bot.states.user_states import AuthStates, UserStates

router = Router()


class IsAuthenticated(Filter):
    """Foydalanuvchi autentifikatsiyadan o'tganmi tekshiruvi"""
    async def __call__(self, message: types.Message, state: FSMContext) -> bool:
        user_data = await state.get_data()
        return user_data.get('is_authenticated', False)


@router.message(F.contact, AuthStates.waiting_phone)
async def handle_phone_contact(message: types.Message, state: FSMContext):
    """Telefon raqamini contact orqali qabul qilish"""
    phone_number = message.contact.phone_number
    
    # Telefon raqamini normallashtirish
    if not phone_number.startswith('+'):
        phone_number = '+' + phone_number
    
    await state.update_data(phone_number=phone_number)
    
    user_data = await state.get_data()
    telegram_id = user_data.get('telegram_id')
    
    print(f"DEBUG: Checking user by phone: {phone_number}, telegram_id: {telegram_id}")
    
    try:
        # Telefon raqam orqali foydalanuvchini tekshirish
        check_result = await api_client.check_user_by_phone(phone_number, telegram_id)
        print(f"DEBUG: Check user API response: {check_result}")
        
        if check_result.get('exists'):
            # Foydalanuvchi allaqachon bor, login qilish
            await message.answer(
                f"✅ Siz allaqachon ro'yxatdan o'tgansiz!\n\n"
                f"� Telefon: {phone_number}\n\n"
                "🔐 Iltimos, parolingizni kiriting:",
                reply_markup=get_back_keyboard()
            )
            await state.set_state(AuthStates.waiting_login_password)
        else:
            # Yangi foydalanuvchi, ro'yxatdan o'tish
            await message.answer(
                f"✅ Telefon raqamingiz qabul qilindi: {phone_number}\n\n"
                "👤 Iltimos, to'liq ismingizni kiriting:",
                reply_markup=get_back_keyboard()
            )
            await state.set_state(AuthStates.waiting_full_name)
    
    except Exception as e:
        print(f"DEBUG: Check user error: {e}")
        await message.answer(
            f"❌ Xatolik yuz berdi: {str(e)}\n\n"
            "Iltimos, qaytadan urinib ko'ring:",
            reply_markup=get_auth_keyboard()
        )
        await state.set_state(AuthStates.waiting_phone)


@router.message(F.text, AuthStates.waiting_phone)
async def handle_phone_text(message: types.Message, state: FSMContext):
    """Telefon raqamini text orqali qabul qilish"""
    phone_text = message.text.strip()
    
    # Telefon raqam formatini tekshirish
    phone_pattern = r'^(\+998|998)?\s?\d{2}\s?\d{3}\s?\d{2}\s?\d{2}$'
    if not re.match(phone_pattern, phone_text):
        await message.answer(
            "❌ Noto'g'ri telefon raqam formati!\n\n"
            "Iltimos, quyidagi formatlardan birini kiriting:\n"
            "+998 XX XXX XX XX\n"
            "998 XX XXX XX XX\n"
            "XX XXX XX XX\n\n"
            "Yoki pastdagi tugmani bosing:",
            reply_markup=get_phone_keyboard()
        )
        return
    
    # Raqamni normallashtirish
    phone_number = re.sub(r'[^\d]', '', phone_text)
    if not phone_number.startswith('998'):
        phone_number = '998' + phone_number
    phone_number = '+' + phone_number
    
    await state.update_data(phone_number=phone_number)
    
    user_data = await state.get_data()
    telegram_id = user_data.get('telegram_id')
    
    print(f"DEBUG: Checking user by phone (text): {phone_number}, telegram_id: {telegram_id}")
    
    try:
        # Telefon raqam orqali foydalanuvchini tekshirish
        check_result = await api_client.check_user_by_phone(phone_number, telegram_id)
        print(f"DEBUG: Check user API response (text): {check_result}")
        
        if check_result.get('exists'):
            # Foydalanuvchi allaqachon bor, login qilish
            await message.answer(
                f"✅ Siz allaqachon ro'yxatdan o'tgansiz!\n\n"
                f"� Telefon: {phone_number}\n\n"
                "🔐 Iltimos, parolingizni kiriting:",
                reply_markup=get_back_keyboard()
            )
            await state.set_state(AuthStates.waiting_login_password)
        else:
            # Yangi foydalanuvchi, ro'yxatdan o'tish
            await message.answer(
                f"✅ Telefon raqamingiz qabul qilindi: {phone_number}\n\n"
                "👤 Iltimos, to'liq ismingizni kiriting:",
                reply_markup=get_back_keyboard()
            )
            await state.set_state(AuthStates.waiting_full_name)
    
    except Exception as e:
        print(f"DEBUG: Check user error (text): {e}")
        await message.answer(
            f"❌ Xatolik yuz berdi: {str(e)}\n\n"
            "Iltimos, qaytadan urinib ko'ring:",
            reply_markup=get_auth_keyboard()
        )
        await state.set_state(AuthStates.waiting_phone)


@router.message(F.text, AuthStates.waiting_login_password)
async def handle_login_password(message: types.Message, state: FSMContext):
    """Login parolini qabul qilish"""
    password = message.text.strip()
    user_data = await state.get_data()
    phone_number = user_data.get('phone_number')
    
    if not phone_number:
        await message.answer(
            "❌ Telefon raqami topilmadi. Qaytadan urinib ko'ring.",
            reply_markup=get_auth_keyboard()
        )
        await state.set_state(AuthStates.waiting_phone)
        return
    
    await message.answer("🔄 Avtorizatsiya qilinmoqda...")
    
    try:
        # Login qilish
        login_result = await api_client.login(phone_number, password)
        print(f"DEBUG: Login API response: {login_result}")
        
        if login_result.get('access_token'):
            user_info = login_result.get('user', {})
            await state.update_data(
                is_authenticated=True,
                access_token=login_result['access_token'],
                user_info=user_info
            )
            
            await message.answer(
                "✅ Muvaffaqiyatli tizimga kirdingiz!\n\n"
                f"👤 {user_info.get('full_name', 'Noma\'lum')}\n"
                f"📞 {user_info.get('phone_number', 'Noma\'lum')}\n\n"
                "🏠 Asosiy menyu:\n\n"
                "🚕 Taxi - Taksi buyurtma berish\n"
                "🛒 Commerce - Mahsulot xarid qilish\n"
                "📊 Mening buyurtmalarim - Buyurtmalar tarixi\n"
                "⚙️ Sozlamalar - Shaxsiy sozlamalar",
                reply_markup=get_main_menu_keyboard()
            )
            await state.set_state(UserStates.main_menu)
        else:
            error_msg = login_result.get('message', 'Login xatolik')
            print(f"DEBUG: Login failed: {error_msg}")
            await message.answer(
                f"❌ {error_msg}\n\n"
                "Qaytadan urinib ko'ring:",
                reply_markup=get_back_keyboard()
            )
    
    except Exception as e:
        error_message = str(e)
        print(f"DEBUG: Login error: {error_message}")
        
        if "Authentication failed" in error_message or "401" in error_message:
            await message.answer(
                "❌ Telefon raqam yoki parol noto'g'ri!\n\n"
                "Qaytadan urinib ko'ring:",
                reply_markup=get_back_keyboard()
            )
        else:
            await message.answer(
                f"❌ Xatolik yuz berdi: {error_message}\n\n"
                "Iltimos, qaytadan urinib ko'ring:",
                reply_markup=get_back_keyboard()
            )


@router.message(F.text, AuthStates.waiting_full_name)
async def handle_full_name(message: types.Message, state: FSMContext):
    """To'liq ismni qabul qilish"""
    full_name = message.text.strip()
    
    if len(full_name) < 3:
        await message.answer(
            "❌ Iltimos, to'liq ismingizni kiriting (kamida 3 ta belgi):",
            reply_markup=get_back_keyboard()
        )
        return
    
    await state.update_data(full_name=full_name)
    
    await message.answer(
        f"✅ Ismingiz qabul qilindi: {full_name}\n\n"
        "🔐 Iltimos, parol yarating (kamida 6 ta belgi):",
        reply_markup=get_back_keyboard()
    )
    
    await state.set_state(AuthStates.waiting_signup_password)


@router.message(F.text, AuthStates.waiting_signup_password)
async def handle_signup_password(message: types.Message, state: FSMContext):
    """Ro'yxatdan o'tish parolini qabul qilish"""
    password = message.text.strip()
    
    if len(password) < 6:
        await message.answer(
            "❌ Parol kamida 6 ta belgidan iborat bo'lishi kerak!\n\n"
            "🔐 Iltimos, boshqa parol kiriting:",
            reply_markup=get_back_keyboard()
        )
        return
    
    user_data = await state.get_data()
    phone_number = user_data.get('phone_number')
    full_name = user_data.get('full_name')
    telegram_id = user_data.get('telegram_id')
    
    if not all([phone_number, full_name, telegram_id]):
        await message.answer(
            "❌ Ma'lumotlar to'liq emas. Qaytadan boshlang.",
            reply_markup=get_auth_keyboard()
        )
        await state.set_state(AuthStates.waiting_phone)
        return
    
    await message.answer("🔄 Ro'yxatdan o'tilmoqda...")
    
    try:
        # Ro'yxatdan o'tish
        signup_result = await api_client.customer_signup(
            phone_number, full_name, password, telegram_id
        )
        
        print(f"DEBUG: Signup API response: {signup_result}")
        
        # Login va signup javoblarini farqlash
        if (signup_result.get('success') or signup_result.get('id')) and signup_result.get('access_token') is None:
            # To'g'ri signup javobi
            await message.answer(
                "✅ Muvaffaqiyatli ro'yxatdan o'tdingiz!\n\n"
                "🏠 Asosiy menyu:\n\n"
                "🚕 Taxi - Taksi buyurtma berish\n"
                "🛒 Commerce - Mahsulot xarid qilish\n"
                "📊 Mening buyurtmalarim - Buyurtmalar tarixi\n"
                "⚙️ Sozlamalar - Shaxsiy sozlamalar",
                reply_markup=get_main_menu_keyboard()
            )
            
            await state.update_data(
                is_authenticated=True,
                user_info=signup_result
            )
            await state.set_state(UserStates.main_menu)
        elif signup_result.get('access_token'):
            # Bu login javobi, signup emas - lekin foydalanuvchi allaqachon bor
            user_info = signup_result.get('user', signup_result)
            await message.answer(
                "✅ Siz allaqachon ro'yxatdan o'tgansiz!\n\n"
                f"👤 {user_info.get('full_name', 'Noma\'lum')}\n"
                f"📞 {user_info.get('phone_number', 'Noma\'lum')}\n\n"
                "🏠 Asosiy menyu:",
                reply_markup=get_main_menu_keyboard()
            )
            
            await state.update_data(
                is_authenticated=True,
                user_info=user_info
            )
            await state.set_state(UserStates.main_menu)
        else:
            error_msg = signup_result.get('message', 'Noma\'lum xatolik')
            print(f"DEBUG: Signup failed with error: {error_msg}")
            await message.answer(
                f"❌ Ro'yxatdan o'tishda xatolik: {error_msg}\n\n"
                "Qaytadan urinib ko'ring.",
                reply_markup=get_auth_keyboard()
            )
            await state.set_state(AuthStates.waiting_phone)
    
    except Exception as e:
        await message.answer(
            f"❌ Xatolik yuz berdi: {str(e)}\n\n"
            "Qaytadan urinib ko'ring:",
            reply_markup=get_auth_keyboard()
        )
        await state.set_state(AuthStates.waiting_phone)


@router.message(F.location, AuthStates.waiting_service_location)
async def handle_service_location(message: types.Message, state: FSMContext):
    """Xizmat uchun lokatsiyani qabul qilish"""
    current_state = await state.get_state()
    print(f"Current state: {current_state}")
    
    latitude = message.location.latitude
    longitude = message.location.longitude
    
    print(f"Service location qabul qilindi: {latitude}, {longitude}")
    
    await message.answer("🔄 Xizmat turlari yuklanmoqda...")
    
    try:
        # Xizmat turlarini olish
        service_types = await api_client.get_service_types(latitude, longitude)
        print(f"Service types API response: {service_types}")
        
        if service_types.get('services') and len(service_types['services']) > 0:
            # Region ma'lumotlari
            region = service_types.get('region', {})
            region_name = region.get('name', 'Noma\'lum')
            city = region.get('city', 'Noma\'lum')
            
            response_text = f"📍 *Hudud:* {region_name}, {city}\n\n"
            response_text += "🚗 *Mavjud xizmat turlari:*\n\n"
            
            for service in service_types['services']:
                pricing = service.get('pricing', {})
                response_text += f"🚕 *{service.get('name', 'Noma\'lum')}*\n"
                response_text += f"📝 {service.get('description', 'Tavsif mavjud emas')}\n"
                response_text += f"💰 *Narxlar:*\n"
                response_text += f"   • Boshlang'ich narx: {pricing.get('base_fare', 0)} so'm\n"
                response_text += f"   • Har km uchun: {pricing.get('per_km_rate', 0)} so'm\n"
                response_text += f"   • Har daqiqa uchun: {pricing.get('per_minute_rate', 0)} so'm\n"
                response_text += f"   • Minimal narx: {pricing.get('minimum_fare', 0)} so'm\n"
                response_text += f"   • Namunaviy narx: {pricing.get('sample_fare', 0)} so'm\n\n"
            
            response_text += f"📍 *Lokatsiyangiz:*\n"
            response_text += f"   Latitude: {latitude:.6f}\n"
            response_text += f"   Longitude: {longitude:.6f}\n\n"
            response_text += "🚗 Iltimos, xizmat turini tanlang:"
            
            await message.answer(response_text, reply_markup=get_service_types_keyboard(service_types['services']))
            
            # Foydalanuvchini autentifikatsiya qilgan deb belgilash
            await state.update_data(
                is_authenticated=True,
                current_location={'latitude': latitude, 'longitude': longitude},
                available_services=service_types['services'],
                current_region=region
            )
            await state.set_state(UserStates.main_menu)
        else:
            await message.answer(
                "❌ Bu lokatsiyada xizmatlar mavjud emas.\n\n"
                "Iltimos, boshqa lokatsiyani urinib ko'ring:",
                reply_markup=get_location_keyboard()
            )
    
    except Exception as e:
        print(f"Service types xatolik: {e}")
        await message.answer(
            f"❌ Xizmat turlarini yuklashda xatolik: {str(e)}\n\n"
            "Qaytadan urinib ko'ring:",
            reply_markup=get_location_keyboard()
        )


# Umumiy location handler olib tashlandi, chunki taxi handler birinchi bo'lib ishishi kerak

@router.message(F.text, AuthStates.waiting_service_location)
async def handle_service_location_text(message: types.Message, state: FSMContext):
    """Xizmat lokatsiyasi uchun matn qabul qilish"""
    if message.text == "🔙 Orqaga":
        await message.answer(
            "🔙 Orqaga qaytdingiz. Asosiy menyu:",
            reply_markup=get_main_menu_keyboard()
        )
        await state.set_state(UserStates.main_menu)
        return
    
    await message.answer(
        "❌ Iltimos, lokatsiyani xarita orqali yuboring.\n\n"
        "📍 Lokatsiya tugmasini bosing:",
        reply_markup=get_location_keyboard()
    )


@router.callback_query(F.data == "back_to_services")
async def handle_back_to_services(callback: CallbackQuery, state: FSMContext):
    """Xizmatlarga qaytish"""
    await callback.answer("Xizmatlarga qaytish...")
    
    user_data = await state.get_data()
    available_services = user_data.get('available_services', [])
    current_region = user_data.get('current_region', {})
    
    if available_services:
        region_name = current_region.get('name', 'Noma\'lum')
        city = current_region.get('city', 'Noma\'lum')
        
        response_text = f"📍 *Hudud:* {region_name}, {city}\n\n"
        response_text += "🚗 *Mavjud xizmat turlari:*\n\n"
        
        for service in available_services:
            pricing = service.get('pricing', {})
            response_text += f"🚕 *{service.get('name', 'Noma\'lum')}*\n"
            response_text += f"📝 {service.get('description', 'Tavsif mavjud emas')}\n"
            response_text += f"💰 *Narxlar:*\n"
            response_text += f"   • Boshlang'ich narx: {pricing.get('base_fare', 0)} so'm\n"
            response_text += f"   • Har km uchun: {pricing.get('per_km_rate', 0)} so'm\n"
            response_text += f"   • Har daqiqa uchun: {pricing.get('per_minute_rate', 0)} so'm\n"
            response_text += f"   • Minimal narx: {pricing.get('minimum_fare', 0)} so'm\n"
            response_text += f"   • Namunaviy narx: {pricing.get('sample_fare', 0)} so'm\n\n"
        
        response_text += "🚗 Iltimos, xizmat turini tanlang:"
        
        await callback.message.answer(
            response_text,
            reply_markup=get_service_types_keyboard(available_services)
        )


async def handle_password(message: types.Message, state: FSMContext):
    """Parolni qabul qilish va login qilish"""
    password = message.text.strip()
    user_data = await state.get_data()
    phone_number = user_data.get('phone_number')
    
    if not phone_number:
        await message.answer(
            "❌ Telefon raqami topilmadi. Qaytadan urinib ko'ring.",
            reply_markup=get_phone_keyboard()
        )
        await state.set_state(AuthStates.waiting_phone)
        return
    
    await message.answer("🔄 Avtorizatsiya qilinmoqda...")
    
    try:
        # Login qilish
        login_result = await api_client.login(phone_number, password)
        
        if login_result.get('access_token'):
            await state.update_data(
                is_authenticated=True,
                access_token=login_result['access_token'],
                user_info=login_result.get('user', {})
            )
            
            await message.answer(
                "✅ Muvaffaqiyatli tizimga kirdingiz!\n\n"
                "🏠 Asosiy menyu:\n\n"
                "🚕 Taxi - Taksi buyurtma berish\n"
                "🛒 Commerce - Mahsulot xarid qilish\n"
                "📊 Mening buyurtmalarim - Buyurtmalar tarixi\n"
                "⚙️ Sozlamalar - Shaxsiy sozlamalar",
                reply_markup=get_main_menu_keyboard()
            )
            await state.set_state(UserStates.main_menu)
        else:
            await message.answer(
                "❌ Login xatolik. Qaytadan urinib ko'ring.",
                reply_markup=get_phone_keyboard()
            )
            await state.set_state(AuthStates.waiting_phone)
    
    except Exception as e:
        error_message = str(e)
        
        if "Authentication failed" in error_message or "401" in error_message:
            await message.answer(
                "❌ Telefon raqam yoki parol noto'g'ri!\n\n"
                "Agar ro'yxatdan o'tmagan bo'lsangiz, avval ro'yxatdan o'ting.\n"
                "Yoki qaytadan urinib ko'ring:",
                reply_markup=get_phone_keyboard()
            )
        else:
            await message.answer(
                f"❌ Xatolik yuz berdi: {error_message}\n\n"
                "Iltimos, qaytadan urinib ko'ring:",
                reply_markup=get_phone_keyboard()
            )
        
        await state.set_state(AuthStates.waiting_phone)


@router.message(F.text == "📞 Telefon raqamni yuborish")
async def handle_phone_request(message: types.Message, state: FSMContext):
    """Telefon raqam so'rash"""
    await message.answer(
        "📞 Iltimos, telefon raqamingizni yuboring:\n\n"
        "Raqamni quyidagi formatlardan birida kiriting:\n"
        "+998 XX XXX XX XX\n"
        "998 XX XXX XX XX\n"
        "XX XXX XX XX\n\n"
        "Yoki pastdagi tugmani bosing:",
        reply_markup=get_phone_keyboard()
    )
    
    await state.set_state(AuthStates.waiting_phone)
