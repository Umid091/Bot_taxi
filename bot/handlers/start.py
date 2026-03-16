from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.keyboards.reply import get_main_menu_keyboard, get_auth_keyboard
from bot.services.api_client import api_client
from bot.states.user_states import UserStates, AuthStates

router = Router()


@router.message(F.text == "/start")
async def handle_start(message: types.Message, state: FSMContext):
    """Start komandasini qayta ishlash"""
    telegram_id = message.from_user.id
    print(f"Start command received from telegram_id: {telegram_id}")
    
    # Avval foydalanuvchi bazada borligini tekshirish
    user_exists = False
    user_data = None
    try:
        # Backend API orqali foydalanuvchini tekshirish
        response = await api_client.get_user_by_telegram_id(telegram_id)
        print(f"API response: {response}")
        
        if response.get("exists") and response.get("user"):
            user_exists = True
            user_data = response["user"]
            print(f"Foydalanuvchi topildi: {user_data}")
        
    except Exception as e:
        # API xatolik bo'lsa, log qilamiz
        print(f"API xatolik (start handler): {e}")
        user_exists = False
    
    if user_exists and user_data:
        # Foydalanuvchi bazada bor, asosiy menyu ko'rsatish
        await message.answer(
            f"👋 Assalomu alaykum! Siz allaqachon ro'yxatdan o'tgansiz.\n\n"
            f"👤 {user_data.get('full_name', 'Noma\'lum')}\n"
            f"📞 {user_data.get('phone_number', 'Noma\'lum')}\n\n"
            "🏠 Asosiy menyu:",
            reply_markup=get_main_menu_keyboard()
        )
        
        # Foydalanuvchini autentifikatsiya qilingan deb belgilash
        await state.update_data(
            is_authenticated=True,
            user_info=user_data
        )
        await state.set_state(UserStates.main_menu)
    else:
        # Yangi foydalanuvchi, ro'yxatdan o'tish
        await message.answer(
            "👋 Assalomu alaykum! Taxi va Commerce botiga xush kelibsiz!\n\n"
            "🚕 Taxi xizmati orqali tez va qulay sayohat qiling\n"
            "🛒 Commerce orqali mahsulotlarni onlayn xarid qiling\n\n"
            "Iltimos, ro'yxatdan o'tish uchun telefon raqamingizni yuboring:",
            reply_markup=get_auth_keyboard()
        )
        
        # Telefon raqamini kutish state'iga o'tish
        await state.set_state(AuthStates.waiting_phone)
    
    # Foydalanuvchi ma'lumotlarini saqlash
    await state.update_data(
        telegram_id=telegram_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        user_exists=user_exists,
        user_info=user_data
    )


@router.message(F.text == "🔙 Asosiy menyu")
async def handle_back_to_main_menu(message: types.Message, state: FSMContext):
    """Asosiy menuga qaytish"""
    user_data = await state.get_data()
    
    if not user_data.get('is_authenticated'):
        await message.answer(
            "❌ Avval tizimga kiring!",
            reply_markup=get_auth_keyboard()
        )
        return
    
    await message.answer(
        "🏠 Asosiy menyu:\n\n"
        "🚕 Taxi - Taksi buyurtma berish\n"
        "🛒 Commerce - Mahsulot xarid qilish\n"
        "📊 Mening buyurtmalarim - Buyurtmalar tarixi\n"
        "⚙️ Sozlamalar - Shaxsiy sozlamalar",
        reply_markup=get_main_menu_keyboard()
    )
    
    await state.set_state(UserStates.main_menu)




@router.message(F.text == "⚙️ Sozlamalar")
async def handle_settings(message: types.Message, state: FSMContext):
    """Sozlamalar bo'limi"""
    user_data = await state.get_data()
    
    if not user_data.get('is_authenticated'):
        await message.answer(
            "❌ Avval tizimga kiring!",
            reply_markup=get_auth_keyboard()
        )
        return
    
    user_info = f"👤 *Profil ma'lumotlari:*\n\n"
    user_info += f"📞 Telefon: {user_data.get('phone_number', 'Kiritilmagan')}\n"
    user_info += f"👤 Ism: {user_data.get('full_name', 'Kiritilmagan')}\n"
    user_info += f"🆔 Telegram ID: {message.from_user.id}\n"
    
    await message.answer(user_info, reply_markup=get_main_menu_keyboard())
    await state.set_state(UserStates.settings)
