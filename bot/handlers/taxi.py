from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from aiogram.dispatcher.event.bases import SkipHandler

from bot.keyboards.reply import get_main_menu_keyboard, get_taxi_menu_keyboard, get_location_keyboard, get_back_keyboard, get_auth_keyboard
from bot.keyboards.inline import get_confirm_trip_keyboard, get_trip_actions_keyboard, get_service_types_keyboard, get_service_confirmation_keyboard, get_trip_status_keyboard, get_driver_info_keyboard
from bot.services.api_client import api_client
from bot.services.mqtt_client import mqtt_listener
from bot.services.trip_status_listener import setup_trip_status_listener
from bot.states.user_states import TaxiStates, UserStates

router = Router()


# Umumiy callback handler - barcha callback larni qabul qilish
@router.callback_query()
async def handle_all_callbacks(callback: CallbackQuery, state: FSMContext):
    """Barcha callback larni qabul qilish"""
    print(f"DEBUG: Callback received: {callback.data}")
    print(f"DEBUG: User ID: {callback.from_user.id}")
    
    try:
        # Bu callbacklar uchun alohida (filtered) handlerlar bor.
        # Catch-all ularni ishlatmasin, aks holda 2 marta ishlashi mumkin.
        if (
            callback.data.startswith("select_service:")
            or callback.data.startswith("confirm_service:")
            or callback.data == "back_to_services"
            or callback.data.startswith("history_date:")
            or callback.data == "back_to_taxi_menu"
            or callback.data.startswith("cancel_trip:")
            or callback.data.startswith("confirm_cancel:")
        ):
            raise SkipHandler()

        if callback.data.startswith("select_service:"):
            await handle_select_service_impl(callback, state)
        # Note callback handlers
        elif callback.data.startswith("add_note:"):
            await handle_add_note_callback(callback, state)
        # Rating callback handlers
        elif callback.data.startswith("rate_trip:"):
            await handle_rate_trip_callback(callback, state)
        elif callback.data.startswith("confirm_service:"):
            await handle_confirm_service_impl(callback, state)
        elif callback.data == "back_to_services":
            await handle_back_to_services_impl(callback, state)
        elif callback.data.startswith("history_date:"):
            await handle_history_date_selection(callback, state)
        elif callback.data == "back_to_taxi_menu":
            await handle_back_to_taxi_menu(callback, state)
        elif callback.data.startswith("cancel_trip:"):
            await handle_cancel_trip(callback, state)
        elif callback.data.startswith("confirm_cancel:"):
            # Bu alohida handler bor, shu uchun to'g'ridan-to'g'ri chaqiramiz
            await handle_confirm_cancel(callback, state)
        elif callback.data.startswith("back_to_trip:"):
            # Trip ga qaytish
            trip_id = int(callback.data.split(":")[1])
            await callback.answer()
            await callback.message.answer(
                f"🚗 *Sayohat #{trip_id}* holati:\n\n"
                "Sayohat davom etmoqda...",
                reply_markup=get_trip_actions_keyboard(trip_id)
            )
        elif callback.data.startswith("call_driver:"):
            await handle_call_driver(callback, state)
        else:
            print(f"DEBUG: Unhandled callback: {callback.data}")
            await callback.answer("Noma'lum callback")
    except Exception as e:
        import traceback
        import sys
        error_msg = str(e) if str(e) else "Unknown error"
        traceback_str = traceback.format_exc()
        print(f"DEBUG: Callback handler error: {error_msg}")
        print(f"DEBUG: Exception type: {type(e).__name__}")
        print(f"DEBUG: Traceback: {traceback_str}")
        print(f"DEBUG: Callback data: {callback.data}")
        print(f"DEBUG: User ID: {callback.from_user.id}")
        
        try:
            await callback.answer(f"Xatolik: {error_msg}")
        except Exception as answer_error:
            print(f"DEBUG: Failed to answer callback: {answer_error}")


async def handle_select_service_impl(callback: CallbackQuery, state: FSMContext):
    """Xizmat turini tanlash implementatsiyasi"""
    await callback.answer("Xizmat tanlandi...")
    
    service_id = int(callback.data.split(":")[1])
    print(f"Service selected: {service_id}")
    
    user_data = await state.get_data()
    available_services = user_data.get('available_services', [])
    current_location = user_data.get('current_location')
    
    print(f"Available services: {len(available_services)}")
    print(f"Current location: {current_location}")
    
    # Tanlangan xizmatni topish
    selected_service = None
    for service in available_services:
        if service.get('id') == service_id:
            selected_service = service
            break
    
    if not selected_service or not current_location:
        await callback.message.answer(
            "❌ Xizmat yoki lokatsiya topilmadi. Qaytadan urinib ko'ring.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    print(f"Selected service: {selected_service}")
    
    # Xizmat ma'lumotlarini ko'rsatish
    pricing = selected_service.get('pricing', {})
    service_text = f"🚕 *Tanlangan xizmat: {selected_service.get('name', 'Noma\'lum')}*\n\n"
    service_text += f"📝 *Tavsif:* {selected_service.get('description', 'Tavsif mavjud emas')}\n\n"
    service_text += f"💰 *Narxlar:*\n"
    service_text += f"   • Boshlang'ich narx: {pricing.get('base_fare', 0)} so'm\n"
    service_text += f"   • Har km uchun: {pricing.get('per_km_rate', 0)} so'm\n"
    service_text += f"   • Har daqiqa uchun: {pricing.get('per_minute_rate', 0)} so'm\n"
    service_text += f"   • Minimal narx: {pricing.get('minimum_fare', 0)} so'm\n"
    service_text += f"   • Namunaviy narx: {pricing.get('sample_fare', 0)} so'm\n\n"
    service_text += f"📍 *Lokatsiyangiz:*\n"
    service_text += f"   Latitude: {current_location['latitude']:.6f}\n"
    service_text += f"   Longitude: {current_location['longitude']:.6f}\n\n"
    service_text += "✅ Tasdiqlaysizmi?"
    
    # Xizmatlar ro'yxati turgan xabarni yangilaymiz (yangi xabar tashlamaymiz)
    try:
        await callback.message.edit_text(
            service_text,
            reply_markup=get_service_confirmation_keyboard(selected_service.get('id')),
            parse_mode="Markdown"
        )
    except Exception:
        await callback.message.answer(
            service_text,
            reply_markup=get_service_confirmation_keyboard(selected_service.get('id'))
        )
    
    # Tanlangan xizmatni saqlash
    await state.update_data(
        selected_service=selected_service
    )


async def handle_confirm_service_impl(callback: CallbackQuery, state: FSMContext):
    """Xizmatni tasdiqlash implementatsiyasi"""
    await callback.answer("Trip yaratilmoqda...")
    
    service_id = int(callback.data.split(":")[1])
    print(f"Confirm service: {service_id}")
    
    user_data = await state.get_data()
    selected_service = user_data.get('selected_service')
    current_location = user_data.get('current_location')
    
    print(f"Selected service for trip: {selected_service}")
    print(f"Location for trip: {current_location}")
    
    if not selected_service or not current_location:
        await callback.message.answer(
            "❌ Ma'lumotlar to'liq emas. Qaytadan boshlang.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    try:
        # Trip yaratish
        print("Creating trip...")
        trip_result = await api_client.create_trip(
            telegram_id=callback.from_user.id,  # Callback dan to'g'ridan-to'g'ri olish
            service_type_id=selected_service.get('id'),
            pickup_latitude=current_location['latitude'],
            pickup_longitude=current_location['longitude'],
            pickup_address=""  # Default bo'sh string
        )
        
        print(f"Trip creation result: {trip_result}")
        
        # Response ni tekshirish
        if trip_result.get('success') and trip_result.get('trip'):
            # Trip muvaffaqiyatli yaratildi
            trip = trip_result['trip']
            
            trip_number = trip.get('trip_number')
            if not trip_number:
                trip_number = f"#{trip.get('id')}"
            
            response_text = f"✅ *Trip muvaffaqiyatli yaratildi!*\n\n"
            response_text += f"🚖 Buyurtma raqami: {trip_number}\n"
            response_text += f"🚕 Xizmat turi: {selected_service.get('name', 'Noma\'lum')}\n"
            response_text += f"📍 Holati: {trip.get('status', 'pending')}\n"
            
            if trip.get('estimated_fare'):
                response_text += f"💰 Taxminiy narx: {trip.get('estimated_fare', 0):.0f} so'm\n"
            
            if trip.get('estimated_distance_km'):
                response_text += f"📏 Masofa: {trip.get('estimated_distance_km', 0)} km\n"
            
            response_text += f"\n⏳ Haydovchi qidirilmoqda..."
            
            from bot.keyboards.inline import get_trip_status_keyboard
            # Tasdiqlash xabarini trip status xabariga aylantiramiz
            try:
                await callback.message.edit_text(
                    response_text,
                    reply_markup=get_trip_status_keyboard(trip.get('id')),
                    parse_mode="Markdown"
                )
            except Exception:
                await callback.message.answer(
                    response_text,
                    reply_markup=get_trip_status_keyboard(trip.get('id'))
                )
            
            # MQTT listener ga ulanish va trip statuslarini tinglash
            trip_id = trip.get('id')
            print(f"DEBUG: About to setup MQTT listener for trip #{trip_id}")
            await setup_trip_status_listener(callback.message.chat.id, trip_id, state)
            
            await state.update_data(
                current_trip=trip,
                selected_service=None,
                waiting_for_pickup=False,
                trip_status='searching_driver'
            )
            
        else:
            print(f"Trip creation failed: {trip_result}")
            
            # Backend response ni tekshirish
            if isinstance(trip_result, dict):
                success = trip_result.get('success', False)
                status = trip_result.get('status', '')
                message = trip_result.get('message', 'Noma\'lum xatolik')
                
                if not success and status == 'no_driver':
                    # Haydovchilar yo'q
                    error_text = "❌ *Hozircha online haydovchilar yo'q*\n\n"
                    error_text += "Iltimos, birozdan so'ng qaytadan urinib ko'ring yoki boshqa vaqtda buyurtma bering."
                    
                    await callback.message.answer(
                        error_text,
                        reply_markup=get_main_menu_keyboard()
                    )
                    return
                
                # Boshqa xatolik holatlari
                await callback.message.answer(
                    f"❌ *Xatolik:* {message}\n\n"
                    "Qaytadan urinib ko'ring:",
                    reply_markup=get_main_menu_keyboard()
                )
            else:
                # String response (eski versiya uchun)
                error_text = str(trip_result)
                if 'No available ONLINE drivers' in error_text or 'mavjud haydovchi yo\'q' in error_text:
                    error_text = "❌ *Hozircha online haydovchilar yo'q*\n\n"
                    error_text += "Iltimos, birozdan so'ng qaytadan urinib ko'ring."
                
                await callback.message.answer(
                    error_text,
                    reply_markup=get_main_menu_keyboard()
                )
    
    except Exception as e:
        print(f"Trip creation exception: {e}")
        await callback.message.answer(
            f"❌ Xatolik yuz berdi: {str(e)}\n\n"
            "Qaytadan urinib ko'ring:",
            reply_markup=get_main_menu_keyboard()
        )


async def handle_back_to_services_impl(callback: CallbackQuery, state: FSMContext):
    """Xizmatlarga qaytish implementatsiyasi"""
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
        
        try:
            await callback.message.edit_text(
                response_text,
                reply_markup=get_service_types_keyboard(available_services),
                parse_mode="Markdown"
            )
        except Exception:
            await callback.message.answer(
                response_text,
                reply_markup=get_service_types_keyboard(available_services)
            )
    else:
        await callback.message.answer(
            "❌ Xizmatlar topilmadi. Qaytadan boshlang.",
            reply_markup=get_main_menu_keyboard()
        )


async def handle_history_date_selection(callback: CallbackQuery, state: FSMContext):
    """Tarix uchun sana tanlash"""
    print(f"DEBUG: handle_history_date_selection called with data: {callback.data}")
    
    await callback.answer("Sana tanlandi...")
    
    try:
        # Callback datadan sanalarni olish
        parts = callback.data.split(":")
        print(f"DEBUG: Callback parts: {parts}")
        
        if len(parts) < 3:
            raise ValueError(f"Invalid callback data format: {callback.data}")
        
        start_date = parts[1]
        end_date = parts[2]
        print(f"DEBUG: Start date: {start_date}, End date: {end_date}")
        
        # Offset ni olish (agar bor bo'lsa)
        offset = 0
        if len(parts) > 3:
            offset = int(parts[3])
            print(f"DEBUG: Offset: {offset}")
        
        # Foydalanuvchi buyurtmalarini olish (limit 10, offset bilan)
        telegram_id = callback.from_user.id
        print(f"DEBUG: Getting trips for user {telegram_id}")
        
        trips = await api_client.get_user_trips(telegram_id, start_date=start_date, end_date=end_date, limit=10, offset=offset)
        
        print(f"History trips API response: {trips}")
        
        # Sanani chiroyli ko'rsatish
        from datetime import datetime
        if start_date == end_date:
            date_text = f"{datetime.strptime(start_date, '%Y-%m-%d').strftime('%d-%m-%Y')}"
        else:
            date_text = f"{datetime.strptime(start_date, '%Y-%m-%d').strftime('%d-%m-%Y')} - {datetime.strptime(end_date, '%Y-%m-%d').strftime('%d-%m-%Y')}"
        
        if trips.get('trips') and len(trips['trips']) > 0:
            response_text = f"📊 Sayohatlar tarixi ({date_text}):\n\n"
            
            for i, trip in enumerate(trips['trips'], 1):
                status_emoji = {
                    'pending': '⏳',
                    'accepted': '✅',
                    'in_progress': '🚗',
                    'completed': '✅',
                    'cancelled': '❌',
                    'driver_arrived': '🚗'
                }.get(trip['status'], '❓')
                
                # Vaqtni formatlash
                created_at = trip.get('created_at', '')
                if created_at and 'T' in created_at:
                    try:
                        # ISO format datetime ni parse qilish
                        dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        formatted_time = dt.strftime('%d-%m-%Y %H:%M')
                    except:
                        formatted_time = created_at[:16]  # Faqat vaqt qismini olish
                else:
                    formatted_time = 'Noma lum'
                
                response_text += f"{status_emoji} Sayohat #{trip['id']}\n"
                response_text += f"Holat: {trip['status']}\n"
                response_text += f"Vaqt: {formatted_time}\n"
                
                if trip.get('total_fare'):
                    response_text += f"Narx: {trip.get('total_fare', 0):.0f} UZS\n"
                
                if trip.get('driver'):
                    driver = trip['driver']
                    driver_name = driver.get('name', driver.get('full_name', 'Noma lum'))
                    # Driver name dan barcha special characters ni olib tashlash
                    driver_name = driver_name.replace("'", "").replace('"', "").replace("`", "").replace("'", "").replace('"', "")
                    response_text += f"Haydovchi: {driver_name}\n"
                
                response_text += "\n"
            
            # Yana ko'rish tugmasi (agar ko'p trip bo'lsa)
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            from aiogram.types import InlineKeyboardButton
            
            builder = InlineKeyboardBuilder()
            
            # Agar API da ko'proq trip bo'lsa, "Yana ko'rish" tugmasini ko'rsatish
            total_trips = trips.get('total', 0)
            current_offset = offset
            current_count = len(trips['trips'])
            
            if total_trips > (current_offset + current_count):
                next_offset = current_offset + current_count
                builder.add(InlineKeyboardButton(
                    text="🔄 Yana ko'rish",
                    callback_data=f"history_date:{start_date}:{end_date}:{next_offset}"
                ))
            
            builder.add(InlineKeyboardButton(
                text="🔙 Orqaga",
                callback_data="back_to_taxi_menu"
            ))
            builder.adjust(1)
            
            # Message ni yuborish (har doim yangi message)
            await callback.message.answer(
                response_text, 
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
        else:
            await callback.message.answer(
                f"📋 Bu davrda sayohatlar yo'q ({date_text})\n\n"
                "Boshqa sanani tanlang:",
                reply_markup=get_taxi_menu_keyboard()
            )
    
    except Exception as e:
        import traceback
        error_msg = str(e) if str(e) else "Unknown error"
        traceback_str = traceback.format_exc()
        print(f"DEBUG: History selection error: {error_msg}")
        print(f"DEBUG: Exception type: {type(e).__name__}")
        print(f"DEBUG: Traceback: {traceback_str}")
        print(f"DEBUG: Callback data: {callback.data}")
        
        await callback.message.answer(
            f"❌ Tarixni yuklashda xatolik: {error_msg}\n\n"
            "Qaytadan urinib ko'ring:",
            reply_markup=get_taxi_menu_keyboard()
        )


async def handle_back_to_taxi_menu(callback: CallbackQuery, state: FSMContext):
    """Taxi menyusiga qaytish"""
    await callback.answer("Taxi menyusiga qaytish...")
    await callback.message.answer(
        "🚕 *Taxi xizmati*\n\n"
        "Quyidagi xizmatlardan birini tanlang:",
        reply_markup=get_taxi_menu_keyboard()
    )


async def handle_call_driver(callback: CallbackQuery, state: FSMContext):
    """Haydovchani chaqirish"""
    await callback.answer()
    
    # Telefon raqamini olish
    phone_number = callback.data.split(":", 1)[1]
    
    # Telegram tel: link yaratish
    tel_link = f"tel:{phone_number}"
    
    await callback.message.answer(
        f"📞 *Haydovchani chaqirish*\n\n"
        f"Telefon raqami: {phone_number}\n\n"
        f"Quyidagi tugmaga bosib qo'ng'iroq qiling:",
        reply_markup=get_driver_info_keyboard(phone_number)
    )


@router.message(F.text == "🚕 Taxi")
async def handle_taxi_menu(message: types.Message, state: FSMContext):
    """Taxi menyu ochish"""
    user_data = await state.get_data()
    
    if not user_data.get('is_authenticated'):
        await message.answer(
            "❌ Avval tizimga kiring!",
            reply_markup=get_auth_keyboard()
        )
        return
    
    await message.answer(
        "🚕 *Taxi xizmati*\n\n"
        "Quyidagi xizmatlardan birini tanlang:",
        reply_markup=get_taxi_menu_keyboard()
    )
    
    await state.set_state(TaxiStates.taxi_menu)


@router.message(F.text == "🚖 Yangi buyurtma", TaxiStates.taxi_menu)
async def handle_new_trip(message: types.Message, state: FSMContext):
    """Yangi sayohat boshlash"""
    await message.answer(
        "📍 *Qayerdan olish kerak?*\n\n"
        "Iltimos, manzilingizni yuboring. "
        "Xaritadan lokatsiyani tanlash yoki manzilni matn shaklida yozishingiz mumkin.",
        reply_markup=get_location_keyboard()
    )
    
    await state.set_state(TaxiStates.waiting_pickup_location)


@router.message(F.text == "🔙 Orqaga", TaxiStates.waiting_pickup_location)
async def handle_back_from_pickup_location(message: types.Message, state: FSMContext):
    """Pickup location dan orqaga qaytish"""
    await message.answer(
        "🚕 *Taxi menyusi:*\n\n"
        "🚖 Yangi buyurtma - Yangi sayohat boshlash\n"
        "📋 Faol buyurtmalar - Joriy sayohatlar\n"
        "📊 Tarix - Sayohatlar tarixi\n"
        "⭐ Baholash - Haydovchini baholash",
        reply_markup=get_taxi_menu_keyboard()
    )
    
    await state.set_state(TaxiStates.taxi_menu)


@router.message(F.location, TaxiStates.waiting_pickup_location)
async def handle_pickup_location(message: types.Message, state: FSMContext):
    """Qabul qilish lokatsiyasini qabul qilish va xizmat turlarini ko'rsatish"""
    pickup_lat = message.location.latitude
    pickup_lng = message.location.longitude
    
    print(f"Taxi pickup location qabul qilindi: {pickup_lat}, {pickup_lng}")
    
    loading_msg = await message.answer("🔄 Xizmat turlari yuklanmoqda...")
    
    try:
        # Xizmat turlarini olish
        service_types = await api_client.get_service_types(pickup_lat, pickup_lng)
        print(f"Taxi service types API response: {service_types}")
        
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
            response_text += f"   Latitude: {pickup_lat:.6f}\n"
            response_text += f"   Longitude: {pickup_lng:.6f}\n\n"
            response_text += "🚗 Iltimos, xizmat turini tanlang:"
            
            # "loading" xabarini yangilab yuboramiz (chatni spam qilmaymiz)
            try:
                await loading_msg.edit_text(
                    response_text,
                    reply_markup=get_service_types_keyboard(service_types['services']),
                    parse_mode="Markdown"
                )
            except Exception:
                try:
                    await loading_msg.delete()
                except Exception:
                    pass
                await message.answer(
                    response_text,
                    reply_markup=get_service_types_keyboard(service_types['services'])
                )
            
            # Foydalanuvchi ma'lumotlarini saqlash
            await state.update_data(
                current_location={'latitude': pickup_lat, 'longitude': pickup_lng},
                available_services=service_types['services'],
                current_region=region
            )
            
            # State ni o'zgartiramiz - endi location kutmasligi kerak
            await state.set_state(UserStates.main_menu)
            
        else:
            await message.answer(
                "❌ Bu lokatsiyada xizmatlar mavjud emas.\n\n"
                "Iltimos, boshqa lokatsiyani urinib ko'ring:",
                reply_markup=get_location_keyboard()
            )
    
    except Exception as e:
        print(f"Taxi service types xatolik: {e}")
        await message.answer(
            f"❌ Xizmat turlarini yuklashda xatolik: {str(e)}\n\n"
            "Qaytadan urinib ko'ring:",
            reply_markup=get_location_keyboard()
        )


@router.callback_query(F.data.startswith("select_service:"))
async def handle_select_service(callback: CallbackQuery, state: FSMContext):
    """Xizmat turini tanlash va to'g'ridan-to'g'ri trip yaratish"""
    await callback.answer("Xizmat tanlandi...")
    
    service_id = int(callback.data.split(":")[1])
    print(f"Service selected: {service_id}")
    
    user_data = await state.get_data()
    available_services = user_data.get('available_services', [])
    current_location = user_data.get('current_location')
    
    print(f"Available services: {len(available_services)}")
    print(f"Current location: {current_location}")
    
    # Tanlangan xizmatni topish
    selected_service = None
    for service in available_services:
        if service.get('id') == service_id:
            selected_service = service
            break
    
    if not selected_service or not current_location:
        await callback.message.answer(
            "❌ Xizmat yoki lokatsiya topilmadi. Qaytadan urinib ko'ring.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    print(f"Selected service: {selected_service}")
    
    # Xizmat ma'lumotlarini ko'rsatish
    pricing = selected_service.get('pricing', {})
    service_text = f"🚕 *Tanlangan xizmat: {selected_service.get('name', 'Noma\'lum')}*\n\n"
    service_text += f"📝 *Tavsif:* {selected_service.get('description', 'Tavsif mavjud emas')}\n\n"
    service_text += f"💰 *Narxlar:*\n"
    service_text += f"   • Boshlang'ich narx: {pricing.get('base_fare', 0)} so'm\n"
    service_text += f"   • Har km uchun: {pricing.get('per_km_rate', 0)} so'm\n"
    service_text += f"   • Har daqiqa uchun: {pricing.get('per_minute_rate', 0)} so'm\n"
    service_text += f"   • Minimal narx: {pricing.get('minimum_fare', 0)} so'm\n"
    service_text += f"   • Namunaviy narx: {pricing.get('sample_fare', 0)} so'm\n\n"
    service_text += f"📍 *Lokatsiyangiz:*\n"
    service_text += f"   Latitude: {current_location['latitude']:.6f}\n"
    service_text += f"   Longitude: {current_location['longitude']:.6f}\n\n"
    service_text += "✅ Tasdiqlaysizmi?"
    
    try:
        await callback.message.edit_text(
            service_text,
            reply_markup=get_service_confirmation_keyboard(selected_service.get('id')),
            parse_mode="Markdown"
        )
    except Exception:
        await callback.message.answer(
            service_text,
            reply_markup=get_service_confirmation_keyboard(selected_service.get('id'))
        )
    
    # Tanlangan xizmatni saqlash
    await state.update_data(
        selected_service=selected_service
    )


@router.callback_query(F.data.startswith("confirm_service:"))
async def handle_confirm_service(callback: CallbackQuery, state: FSMContext):
    """Xizmatni tasdiqlash - note so'rash"""
    await callback.answer("Xizmat tasdiqlanmoqda...")
    
    service_id = int(callback.data.split(":")[1])
    print(f"Confirm service: {service_id}")
    
    user_data = await state.get_data()
    selected_service = user_data.get('selected_service')
    current_location = user_data.get('current_location')
    
    print(f"Selected service for trip: {selected_service}")
    print(f"Location for trip: {current_location}")
    
    if not selected_service or not current_location:
        await callback.message.answer(
            "❌ Ma'lumotlar to'liq emas. Qaytadan boshlang.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    # Note so'rash
    response_text = f"🚕 *Xizmat tasdiqlandi*\n\n"
    response_text += f"📍 Xizmat turi: {selected_service.get('name', 'Noma\'lum')}\n"
    response_text += f"💰 Narxi: {selected_service.get('price', 0):.0f} so'm\n\n"
    response_text += f"📝 *Qo'shimcha izoh qo'shmoqchimisiz?*\n\n"
    response_text += "Iltimos, izohni kiriting yoki pastdagi tugmalardan birini bosing:"
    
    from bot.keyboards.inline import get_note_keyboard
    try:
        await callback.message.edit_text(
            response_text,
            reply_markup=get_note_keyboard(),
            parse_mode="Markdown"
        )
    except Exception:
        await callback.message.answer(
            response_text,
            reply_markup=get_note_keyboard()
        )
    
    # State ni yangilash
    await state.set_state(TaxiStates.waiting_trip_note)


async def handle_add_note_callback(callback: CallbackQuery, state: FSMContext):
    """Note qo'shish callback"""
    action = callback.data.split(":")[1]
    
    if action == "yes":
        # Izoh qo'shishni so'rash
        await callback.answer("Izohni kiriting...")
        await callback.message.answer(
            "📝 *Izohni kiriting:*\n\n"
            "Iltimos, haydovchi uchun qo'shimcha ma'lumot yoki iltimosni kiriting.\n"
            "Masalan: 'Iltimos, tezroq boring' yoki 'Esingizda bo'lsin, eshik oldida kutaman'",
            reply_markup=get_back_keyboard()
        )
        # State ni o'zgartirmaymiz, waiting_trip_note holatida qolamiz
    else:
        # Izohsiz trip yaratish
        await callback.answer("Izohsiz trip yaratilmoqda...")
        await create_trip_with_note(callback, state, None)


@router.message(F.text, TaxiStates.waiting_trip_note)
async def handle_trip_note(message: types.Message, state: FSMContext):
    """Sayohat uchun qo'shimcha izoh qo'shish"""
    note = message.text.strip()
    
    if note == "🔙 Orqaga":
        await message.answer(
            "🚕 *Taxi xizmati*\n\n"
            "Quyidagi xizmatlardan birini tanlang:",
            reply_markup=get_taxi_menu_keyboard()
        )
        await state.set_state(UserStates.main_menu)
        return
    
    # Note bilan trip yaratish
    await create_trip_with_note(message, state, note)


async def create_trip_with_note(message_or_callback, state: FSMContext, note: str):
    """Note bilan trip yaratish"""
    try:
        user_data = await state.get_data()
        selected_service = user_data.get('selected_service')
        current_location = user_data.get('current_location')
        
        if not selected_service or not current_location:
            if hasattr(message_or_callback, 'message'):
                await message_or_callback.message.answer(
                    "❌ Ma'lumotlar to'liq emas. Qaytadan boshlang.",
                    reply_markup=get_main_menu_keyboard()
                )
            else:
                await message_or_callback.answer(
                    "❌ Ma'lumotlar to'liq emas. Qaytadan boshlang.",
                    reply_markup=get_main_menu_keyboard()
                )
            return
        
        # Trip yaratish
        print("Creating trip...")
        trip_result = await api_client.create_trip(
            telegram_id=message_or_callback.from_user.id if hasattr(message_or_callback, 'from_user') else message_or_callback.message.from_user.id,
            service_type_id=selected_service.get('id'),
            pickup_latitude=current_location['latitude'],
            pickup_longitude=current_location['longitude'],
            pickup_address="",  # Default bo'sh string
            note=note if note else None  # Note ni qo'shish
        )
        
        print(f"Trip creation result: {trip_result}")
        
        # Response ni tekshirish
        if trip_result.get('success') and trip_result.get('trip'):
            # Trip muvaffaqiyatli yaratildi
            trip = trip_result['trip']
            
            trip_number = trip.get('trip_number')
            if not trip_number:
                trip_number = f"#{trip.get('id')}"
            
            response_text = f"✅ *Trip muvaffaqiyatli yaratildi!*\n\n"
            response_text += f"🚖 Buyurtma raqami: {trip_number}\n"
            response_text += f"🚕 Xizmat turi: {selected_service.get('name', 'Noma\'lum')}\n"
            response_text += f"📍 Holati: {trip.get('status', 'pending')}\n"
            
            if trip.get('estimated_fare'):
                response_text += f"💰 Taxminiy narx: {trip.get('estimated_fare', 0):.0f} so'm\n"
            
            if trip.get('estimated_distance_km'):
                response_text += f"📏 Masofa: {trip.get('estimated_distance_km', 0)} km\n"
            
            if note:
                response_text += f"📝 Izoh: {note}\n"
            
            response_text += f"\n⏳ Haydovchi qidirilmoqda..."
            
            from bot.keyboards.inline import get_trip_status_keyboard
            if hasattr(message_or_callback, 'message'):
                sent_message = await message_or_callback.message.answer(
                    response_text,
                    reply_markup=get_trip_status_keyboard(trip.get('id'))
                )
            else:
                sent_message = await message_or_callback.answer(
                    response_text,
                    reply_markup=get_trip_status_keyboard(trip.get('id'))
                )
            
            # Trip yaratilgandagi message ID ni saqlash
            await state.update_data(trip_created_message_id=sent_message.message_id)
            print(f"DEBUG: Saved trip created message ID: {sent_message.message_id}")
            
            # MQTT listener ga ulanish va trip statuslarini tinglash
            trip_id = trip.get('id')
            print(f"DEBUG: About to setup MQTT listener for trip #{trip_id}")
            await setup_trip_status_listener(
                message_or_callback.message.chat.id if hasattr(message_or_callback, 'message') else message_or_callback.chat.id, 
                trip_id, 
                state
            )
            
            await state.update_data(
                current_trip=trip,
                selected_service=None,
                waiting_for_pickup=False,
                trip_status='searching_driver'
            )
            
        else:
            print(f"Trip creation failed: {trip_result}")
            
            # Backend response ni tekshirish
            if isinstance(trip_result, dict):
                success = trip_result.get('success', False)
                status = trip_result.get('status', '')
                message = trip_result.get('message', 'Noma\'lum xatolik')
                
                if not success and status == 'no_driver':
                    # Haydovchilar yo'q
                    error_text = "❌ *Hozircha online haydovchilar yo'q*\n\n"
                    error_text += "Iltimos, birozdan so'ng qaytadan urinib ko'ring yoki boshqa vaqtda buyurtma bering."
                    
                    if hasattr(message_or_callback, 'message'):
                        await message_or_callback.message.answer(
                            error_text,
                            reply_markup=get_taxi_menu_keyboard()
                        )
                    else:
                        await message_or_callback.answer(
                            error_text,
                            reply_markup=get_taxi_menu_keyboard()
                        )
                else:
                    # Boshqa xatolik
                    error_text = f"❌ *Buyurtma berishda xatolik*\n\n"
                    error_text += f"Xatolik: {message}\n\n"
                    error_text += "Iltimos, qaytadan urinib ko'ring."
                    
                    if hasattr(message_or_callback, 'message'):
                        await message_or_callback.message.answer(
                            error_text,
                            reply_markup=get_taxi_menu_keyboard()
                        )
                    else:
                        await message_or_callback.answer(
                            error_text,
                            reply_markup=get_taxi_menu_keyboard()
                        )
            else:
                # Umumiy xatolik
                error_text = "❌ *Buyurtma berishda xatolik*\n\n"
                error_text += "Iltimos, qaytadan urinib ko'ring."
                
                if hasattr(message_or_callback, 'message'):
                    await message_or_callback.message.answer(
                        error_text,
                        reply_markup=get_taxi_menu_keyboard()
                    )
                else:
                    await message_or_callback.answer(
                        error_text,
                        reply_markup=get_taxi_menu_keyboard()
                    )
            
            await state.set_state(UserStates.main_menu)
    
    except Exception as e:
        logger.error(f"Trip creation error: {e}")
        print(f"Trip creation error: {e}")
        
        error_text = "❌ *Buyurtma berishda xatolik*\n\n"
        error_text += f"Xatolik: {str(e)}\n\n"
        error_text += "Iltimos, qaytadan urinib ko'ring."
        
        if hasattr(message_or_callback, 'message'):
            await message_or_callback.message.answer(
                error_text,
                reply_markup=get_taxi_menu_keyboard()
            )
        else:
            await message_or_callback.answer(
                error_text,
                reply_markup=get_taxi_menu_keyboard()
            )
        
        await state.set_state(UserStates.main_menu)


    
    await state.set_state(TaxiStates.waiting_pickup_location)


@router.callback_query(F.data.startswith("cancel_trip:"))
async def handle_cancel_trip(callback: types.CallbackQuery, state: FSMContext):
    """Sayohatni bekor qilish - reason tanlash"""
    trip_id = int(callback.data.split(":")[1])
    
    # Bekor qilish sabablari klaviaturasi
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    
    reasons = [
        "Manzilga boshqa mashinada ketdim",
        "Haydovchi kelmadi",
        "Vaqt yo'q",
        "Boshqa sabab",
        "Xaydovchi rad etdi",
        "Narx juda qimmat"
    ]
    
    for reason in reasons:
        builder.add(InlineKeyboardButton(
            text=reason,
            callback_data=f"confirm_cancel:{trip_id}:{reason}"
        ))
    
    builder.adjust(1)
    
    # Orqaga tugmasi
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data=f"back_to_trip:{trip_id}"
    ))
    
    await callback.answer()
    # Eski trip status xabarini yangilaymiz (alohida yangi xabar tashlamaymiz)
    try:
        await callback.message.edit_text(
            f"🚫 *Sayohat #{trip_id} ni bekor qilish*\n\n"
            "Iltimos, bekor qilish sababini tanlang:",
            reply_markup=builder.as_markup(),
            parse_mode="Markdown"
        )
    except Exception:
        await callback.message.answer(
            f"🚫 *Sayohat #{trip_id} ni bekor qilish*\n\n"
            "Iltimos, bekor qilish sababini tanlang:",
            reply_markup=builder.as_markup()
        )


@router.callback_query(F.data.startswith("confirm_cancel:"))
async def handle_confirm_cancel(callback: types.CallbackQuery, state: FSMContext):
    """Sayohatni bekor qilishni tasdiqlash"""
    print(f"DEBUG: confirm_cancel handler called with: {callback.data}")
    await callback.answer("Sayohat bekor qilinmoqda...")
    
    parts = callback.data.split(":")
    trip_id = int(parts[1])
    cancellation_reason = ":".join(parts[2:])  # Reason da : bo'lishi mumkin
    
    print(f"DEBUG: trip_id={trip_id}, reason={cancellation_reason}")
    
    try:
        telegram_id = callback.from_user.id
        print(f"DEBUG: Calling cancel_trip API...")
        result = await api_client.cancel_trip(trip_id, telegram_id, cancellation_reason)
        
        print(f"Cancel trip API response: {result}")
        
        if result.get('success'):
            # Reason tanlash xabarini natijaga aylantiramiz
            try:
                await callback.message.edit_text(
                    f"✅ *Sayohat #{trip_id} muvaffaqiyatli bekor qilindi.*\n\n"
                    f"*Sabab:* {cancellation_reason}",
                    reply_markup=None,
                    parse_mode="Markdown"
                )
            except Exception:
                await callback.message.answer(
                    f"✅ Sayohat #{trip_id} muvaffaqiyatli bekor qilindi.\n\n"
                    f"Sabab: {cancellation_reason}",
                    reply_markup=get_taxi_menu_keyboard()
                )
        else:
            error_msg = result.get('message', 'Noma\'lum xatolik')
            try:
                await callback.message.edit_text(
                    f"❌ *Sayohatni bekor qilishda xatolik*\n\n{error_msg}",
                    reply_markup=get_trip_actions_keyboard(trip_id),
                    parse_mode="Markdown"
                )
            except Exception:
                await callback.message.answer(
                    f"❌ Sayohatni bekor qilishda xatolik: {error_msg}",
                    reply_markup=get_trip_actions_keyboard(trip_id)
                )
    
    except Exception as e:
        try:
            await callback.message.edit_text(
                f"❌ *Sayohatni bekor qilishda xatolik*\n\n{str(e)}",
                reply_markup=get_trip_actions_keyboard(trip_id),
                parse_mode="Markdown"
            )
        except Exception:
            await callback.message.answer(
                f"❌ Sayohatni bekor qilishda xatolik: {str(e)}",
                reply_markup=get_trip_actions_keyboard(trip_id)
            )


@router.message(F.text == "📋 Faol buyurtmalar", TaxiStates.waiting_pickup_location)
async def handle_active_trips(message: types.Message, state: FSMContext):
    """Faol sayohatlarni ko'rsatish"""
    try:
        trips = await api_client.get_trips()
        
        active_trips = [
            trip for trip in trips.get('trips', [])
            if trip.get('status') in ['pending', 'accepted', 'in_progress']
        ]
        
        if active_trips:
            response_text = "📋 *Faol sayohatlar:*\n\n"
            for trip in active_trips:
                status_emoji = {
                    'pending': '⏳',
                    'accepted': '✅',
                    'in_progress': '🚗'
                }.get(trip['status'], '❓')
                
                response_text += f"{status_emoji} Sayohat #{trip['id']}\n"
                response_text += f"   Holati: {trip['status']}\n\n"
                
                await message.answer(
                    response_text,
                    reply_markup=get_trip_actions_keyboard(trip['id'])
                )
        else:
            await message.answer(
                "📋 Sizda faol sayohatlar yo'q",
                reply_markup=get_taxi_menu_keyboard()
            )
    
    except Exception as e:
        await message.answer(
            f"❌ Sayohlarni yuklashda xatolik: {str(e)}",
            reply_markup=get_taxi_menu_keyboard()
        )


@router.message(F.text == "📊 Tarix")
async def handle_trip_history(message: types.Message, state: FSMContext):
    """Sayohatlar tarixi - sana tanlash"""
    from datetime import datetime, timedelta
    
    # Sana tanlash klaviaturasi
    today = datetime.now()
    yesterday = today - timedelta(days=1)
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    response_text = "📊 *Sayohatlar tarixi*\n\n"
    response_text += "Qaysi davrdagi sayohlarni ko'rmoqchisiz?\n\n"
    response_text += "🗓️ *Sana tanlang:*"
    
    # Inline klaviatura yaratish
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    builder = InlineKeyboardBuilder()
    
    # Sana variantlari
    builder.add(InlineKeyboardButton(
        text="📅 Bugun",
        callback_data=f"history_date:{today.strftime('%Y-%m-%d')}:{today.strftime('%Y-%m-%d')}"
    ))
    builder.add(InlineKeyboardButton(
        text="📅 Kecha",
        callback_data=f"history_date:{yesterday.strftime('%Y-%m-%d')}:{yesterday.strftime('%Y-%m-%d')}"
    ))
    builder.add(InlineKeyboardButton(
        text="📅 Oxirgi 7 kun",
        callback_data=f"history_date:{week_ago.strftime('%Y-%m-%d')}:{today.strftime('%Y-%m-%d')}"
    ))
    builder.add(InlineKeyboardButton(
        text="📅 Oxirgi 30 kun",
        callback_data=f"history_date:{month_ago.strftime('%Y-%m-%d')}:{today.strftime('%Y-%m-%d')}"
    ))
    builder.adjust(2)
    
    # Orqaga tugmasi
    builder.add(InlineKeyboardButton(
        text="🔙 Orqaga",
        callback_data="back_to_taxi_menu"
    ))
    
    await message.answer(response_text, reply_markup=builder.as_markup())


@router.message(F.text == "🔙 Asosiy menyu")
async def handle_back_to_main_from_taxi(message: types.Message, state: FSMContext):
    """Taxi menyusidan asosiy menuga qaytish"""
    await message.answer(
        "🏠 Asosiy menyu:",
        reply_markup=get_main_menu_keyboard()
    )
    await state.set_state(UserStates.main_menu)


async def handle_rate_trip_callback(callback: CallbackQuery, state: FSMContext):
    """Driver baholash callback"""
    try:
        parts = callback.data.split(":")
        trip_id = int(parts[1])
        rating = int(parts[2])
        
        await callback.answer(f"Baholash: {rating} yulduz")
        
        print(f"DEBUG: Rating trip #{trip_id} with {rating} stars by user {callback.from_user.id}")
        
        # 3 yulduz va undan past bo'lsa comment so'rash
        if rating <= 3:
            # Comment so'rash uchun state ni saqlash
            await state.update_data(
                pending_rating_trip_id=trip_id,
                pending_rating_score=rating
            )
            
            await callback.message.answer(
                f"⭐ *{rating} yulduz baho berdingiz*\n\n"
                "📝 *Iltimos, fikringizni yozing:*\n\n"
                "Qaysi jihatdan norozi bo'ldingiz? "
                "Xizmat sifatini yaxshilash uchun sizning fikringiz muhim.",
                reply_markup=get_back_keyboard()
            )
            await state.set_state(TaxiStates.waiting_rating_comment)
            return
        
        # 4-5 yulduz bo'lsa comment so'ramasdan yuborish
        await submit_rating(callback, trip_id, callback.from_user.id, rating, "")
        
    except Exception as e:
        logger.error(f"Rating callback error: {e}")
        print(f"DEBUG: Rating callback error: {e}")
        
        await callback.message.answer(
            "❌ *Baholashda xatolik*\n\n"
            f"Xatolik: {str(e)}\n\n"
            "Iltimos, qaytadan urinib ko'ring.",
            reply_markup=get_taxi_menu_keyboard()
        )
        
        await state.clear()


@router.message(F.text, TaxiStates.waiting_rating_comment)
async def handle_rating_comment(message: types.Message, state: FSMContext):
    """Rating comment qabul qilish"""
    comment = message.text.strip()
    
    if comment == "🔙 Orqaga":
        await message.answer(
            "🏠 *Asosiy menyu*\n\n"
            "Quyidagi xizmatlardan birini tanlang:",
            reply_markup=get_taxi_menu_keyboard()
        )
        await state.clear()
        return
    
    user_data = await state.get_data()
    trip_id = user_data.get('pending_rating_trip_id')
    rating = user_data.get('pending_rating_score')
    
    if not trip_id or not rating:
        await message.answer(
            "❌ *Xatolik yuz berdi*\n\n"
            "Iltimos, qaytadan boshlang.",
            reply_markup=get_taxi_menu_keyboard()
        )
        await state.clear()
        return
    
    # Rating va comment ni yuborish
    await submit_rating(message, trip_id, message.from_user.id, rating, comment)


async def submit_rating(message_or_callback, trip_id: int, telegram_id: int, rating: int, comment: str):
    """Rating yuborish va message o'chirish"""
    try:
        print(f"DEBUG: Submitting rating trip #{trip_id} with {rating} stars, comment: '{comment}'")
        
        # API ga rating yuborish
        rating_result = await api_client.rate_trip(
            trip_id=trip_id,
            telegram_id=telegram_id,
            rating=rating,
            comment=comment
        )
        
        print(f"DEBUG: Rating result: {rating_result}")
        
        # Rating message ni o'chirish
        if hasattr(message_or_callback, 'message'):
            # Callback dan
            try:
                await message_or_callback.message.delete()
                print(f"DEBUG: Deleted rating message")
            except Exception as delete_error:
                print(f"DEBUG: Could not delete rating message: {delete_error}")
        else:
            # Message dan
            try:
                await message_or_callback.delete()
                print(f"DEBUG: Deleted rating message")
            except Exception as delete_error:
                print(f"DEBUG: Could not delete rating message: {delete_error}")
        
        # Response ni tekshirish
        if rating_result and isinstance(rating_result, dict) and rating_result.get('success', False):
            # Muvaffaqiyatli baholandi
            response_text = "✅ *Baholash muvaffaqiyatli qabul qilindi!*\n\n"
            response_text += "🙏 *Izohingiz uchun rahmat!*\n\n"
            response_text += "Sizning fikringiz biz uchun juda muhim. "
            response_text += "Xizmat sifatini yaxshilashda yordam berasiz."
            
            if hasattr(message_or_callback, 'message'):
                await message_or_callback.message.answer(
                    response_text,
                    reply_markup=get_taxi_menu_keyboard()
                )
            else:
                await message_or_callback.answer(
                    response_text,
                    reply_markup=get_taxi_menu_keyboard()
                )
        else:
            # Xatolik
            error_msg = rating_result.get('message', 'Noma\'lum xatolik') if rating_result else 'Noma\'lum xatolik'
            error_text = f"❌ *Baholashda xatolik*\n\n"
            error_text += f"Xatolik: {error_msg}\n\n"
            error_text += "Iltimos, qaytadan urinib ko'ring."
            
            if hasattr(message_or_callback, 'message'):
                await message_or_callback.message.answer(
                    error_text,
                    reply_markup=get_taxi_menu_keyboard()
                )
            else:
                await message_or_callback.answer(
                    error_text,
                    reply_markup=get_taxi_menu_keyboard()
                )
        
    except Exception as e:
        logger.error(f"Submit rating error: {e}")
        print(f"DEBUG: Submit rating error: {e}")
        
        error_text = "❌ *Baholashda xatolik*\n\n"
        error_text += f"Xatolik: {str(e)}\n\n"
        error_text += "Iltimos, qaytadan urinib ko'ring."
        
        if hasattr(message_or_callback, 'message'):
            await message_or_callback.message.answer(
                error_text,
                reply_markup=get_taxi_menu_keyboard()
            )
        else:
            await message_or_callback.answer(
                error_text,
                reply_markup=get_taxi_menu_keyboard()
            )
