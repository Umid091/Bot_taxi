import asyncio
import logging
from typing import Dict, Any
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from bot.services.mqtt_client import mqtt_listener
from bot.services.api_client import api_client
from bot.keyboards.inline import get_trip_status_keyboard, get_driver_info_keyboard
from bot.states.user_states import TaxiStates

logger = logging.getLogger(__name__)

async def setup_trip_status_listener(chat_id: int, trip_id: int, state: FSMContext):
    """Trip status listenerini o'rnatish"""
    try:
        print(f"DEBUG: Setting up MQTT listener for trip #{trip_id}")
        
        # MQTT ga ulanish
        if not mqtt_listener.connected:
            print("DEBUG: MQTT not connected, connecting...")
            await mqtt_listener.connect()
            print(f"DEBUG: MQTT connected: {mqtt_listener.connected}")
        else:
            print("DEBUG: MQTT already connected")
        
        # Status listener callback
        async def on_trip_status_update(status_data: Dict[str, Any]):
            """Trip status o'zgarganda chaqiriladi"""
            try:
                print(f"DEBUG: MQTT status update received: {status_data}")
                await handle_trip_status_change(chat_id, status_data, state)
            except Exception as e:
                logger.error(f"Trip status update error: {e}")
                print(f"DEBUG: Status update error: {e}")
        
        # Trip statuslarini tinglash
        mqtt_listener.subscribe_to_trip(trip_id, on_trip_status_update)
        logger.info(f"Trip #{trip_id} statuslarini tinglash boshlandi")
        print(f"DEBUG: Subscribed to trip #{trip_id} status updates")
        
        # State ga message ID larini saqlash uchun
        await state.update_data(
            trip_status_message_id=None,
            current_trip_id=trip_id,
            status_update_message_id=None,  # Status update message uchun
            trip_created_message_id=None   # Trip yaratilgandagi message uchun
        )
        
    except Exception as e:
        logger.error(f"MQTT listener setup error: {e}")
        print(f"DEBUG: MQTT setup error: {e}")

async def handle_trip_status_change(chat_id: int, status_data: Dict[str, Any], state: FSMContext):
    """Trip status o'zgarishini qayta ishlash"""
    try:
        trip_id = status_data.get('trip_id')
        status = status_data.get('status')
        driver_id = status_data.get('driver_id')
        timestamp = status_data.get('timestamp')
        
        logger.info(f"Trip #{trip_id} status changed to: {status}")
        
        # Statuslarga qarab xabar yuborish
        if status == 'accepted' and driver_id:
            await handle_trip_accepted(chat_id, trip_id, driver_id, state)
        elif status == 'driver_arriving':
            await handle_driver_arriving(chat_id, trip_id, driver_id, state)
        elif status == 'driver_arrived':
            await handle_driver_arrived(chat_id, trip_id, driver_id, state)
        elif status == 'waiting':
            await handle_waiting_for_customer(chat_id, trip_id, driver_id, state)
        elif status == 'in_progress':
            await handle_trip_in_progress(chat_id, trip_id, driver_id, state)
        elif status == 'completed':
            await handle_trip_completed(chat_id, trip_id, driver_id, state)
        else:
            # Boshqa statuslar
            await send_status_update(chat_id, trip_id, status)
            
    except Exception as e:
        logger.error(f"Status change handling error: {e}")

async def handle_trip_accepted(chat_id: int, trip_id: int, driver_id: int, state: FSMContext):
    """Trip qabul qilinganda"""
    try:
        print(f"DEBUG: Handling trip accepted for trip #{trip_id}, driver #{driver_id}")
        
        # Driver ma'lumotlarini olish
        print(f"DEBUG: Getting driver info for driver #{driver_id}")
        driver_info = await api_client.get_driver_info(driver_id)
        print(f"DEBUG: Driver info response: {driver_info}")
        
        if driver_info.get('success') and driver_info.get('driver'):
            driver = driver_info['driver']
            print(f"DEBUG: Driver data: {driver}")
            
            response_text = "🎉 *Buyurtmangiz qabul qilindi!*\n\n"
            response_text += f"🚗 *Haydovchi ma'lumotlari:*\n"
            response_text += f"👤 Ism: {driver.get('full_name', 'Noma\'lum')}\n"
            response_text += f"📞 Telefon: {driver.get('phone_number', 'Noma\'lum')}\n"
            response_text += f"🚗 Mashina: {driver.get('car_model', 'Noma\'lum')}\n"
            response_text += f"🎨 Rangi: {driver.get('car_color', 'Noma\'lum')}\n"
            response_text += f"🔢 Raqami: {driver.get('car_number', 'Noma\'lum')}\n"
            
            if driver.get('rating'):
                response_text += f"⭐ Reyting: {driver.get('rating', 0)}/5\n"
            
            response_text += f"\n📍 Haydovchi sizga yo'lga chiqdi!"
            
            # Driver telefonini callback data qilib yuborish
            driver_phone = driver.get('phone_number', '').replace('+', '').replace(' ', '')
            
            # State ga driver ma'lumotlarini saqlash
            await state.update_data(
                current_driver=driver,
                trip_status='driver_assigned'
            )
            
        if driver_info and isinstance(driver_info, dict) and 'id' in driver_info and 'full_name' in driver_info:
            # To'g'ridan-to'g'ri driver ma'lumotlari keladi
            print(f"DEBUG: Direct driver data received: {driver_info}")
            driver = driver_info
            
            response_text = "🎉 *Buyurtmangiz qabul qilindi!*\n\n"
            response_text += f"🚗 *Haydovchi ma'lumotlari:*\n"
            response_text += f"👤 Ism: {driver.get('full_name', 'Noma\'lum')}\n"
            response_text += f"📞 Telefon: {driver.get('phone_number', 'Noma\'lum')}\n"
            response_text += f"🚗 Mashina: {driver.get('car_model', 'Noma\'lum')}\n"
            response_text += f"🎨 Rangi: {driver.get('car_color', 'Noma\'lum')}\n"
            response_text += f"🔢 Raqami: {driver.get('car_number', 'Noma\'lum')}\n"
            
            if driver.get('rating'):
                response_text += f"⭐ Reyting: {driver.get('rating', 0)}/5\n"
            
            response_text += f"\n📍 Haydovchi sizga yo'lga chiqdi!"
            
            # Driver telefonini callback data qilib yuborish
            driver_phone = driver.get('phone_number', '').replace('+', '').replace(' ', '')
            
            # State ga driver ma'lumotlarini saqlash
            await state.update_data(
                current_driver=driver,
                trip_status='driver_assigned'
            )
        else:
            # Fallback
            print(f"DEBUG: Driver info failed, using fallback")
            response_text = f"🎉 *Buyurtmangiz qabul qilindi!*\n\n"
            response_text += f"📍 Haydovchi #{driver_id} sizga yo'lga chiqdi!"
            driver_phone = ""
        
        # Xabar yuborish - Bot ni to'g'ri initialize qilish
        try:
            # Avval bot instance ni olishga urinish
            from aiogram import Bot
            from bot.config import config
            
            # Agar bot instance mavjud bo'lsa, uni ishlatish
            try:
                bot = Bot.get_current()
                if not bot:
                    bot = Bot(token=config.BOT_TOKEN)
            except:
                bot = Bot(token=config.BOT_TOKEN)
            
            # Oldingi status message ni o'chirish
            user_data = await state.get_data()
            old_message_id = user_data.get('trip_status_message_id')
            trip_created_message_id = user_data.get('trip_created_message_id')
            
            print(f"DEBUG: Sending driver info message to chat {chat_id}")
            
            # Trip yaratilgandagi message ni o'chirish
            if trip_created_message_id:
                try:
                    await bot.delete_message(chat_id, trip_created_message_id)
                    print(f"DEBUG: Deleted trip created message {trip_created_message_id}")
                except Exception as delete_error:
                    print(f"DEBUG: Could not delete trip created message: {delete_error}")
            
            if old_message_id:
                try:
                    await bot.delete_message(chat_id, old_message_id)
                    print(f"DEBUG: Deleted old status message {old_message_id}")
                except Exception as delete_error:
                    print(f"DEBUG: Could not delete old message: {delete_error}")
            
            # Yangi message yuborish
            sent_message = await bot.send_message(
                chat_id,
                response_text,
                reply_markup=get_trip_status_keyboard(trip_id, driver_id)
            )
            
            # Yangi message ID ni saqlash
            await state.update_data(trip_status_message_id=sent_message.message_id)
            print(f"DEBUG: Driver info message sent successfully, new message ID: {sent_message.message_id}")
            
        except Exception as bot_error:
            print(f"DEBUG: Bot initialization error: {bot_error}")
            raise bot_error
        
    except Exception as e:
        logger.error(f"Trip accepted handling error: {e}")
        print(f"DEBUG: Trip accepted handling error: {e}")
        
        # Fallback xabar
        try:
            from aiogram import Bot
            from bot.config import config
            bot = Bot(token=config.BOT_TOKEN)
            
            await bot.send_message(
                chat_id,
                f"🎉 *Buyurtmangiz qabul qilindi!*\n\n"
                f"📍 Haydovchi #{driver_id} sizga yo'lga chiqdi!",
                reply_markup=get_trip_status_keyboard(trip_id, driver_id)
            )
            print(f"DEBUG: Fallback message sent")
        except Exception as fallback_error:
            print(f"DEBUG: Fallback message error: {fallback_error}")

async def handle_driver_arriving(chat_id: int, trip_id: int, driver_id: int, state: FSMContext):
    """Haydovchi yaqinlashganda"""
    await send_status_update(chat_id, trip_id, "🚗 Haydovchi yaqinlashmoqda...", state)

async def handle_driver_arrived(chat_id: int, trip_id: int, driver_id: int, state: FSMContext):
    """Haydovchi yetib kelganda"""
    await send_status_update(chat_id, trip_id, "📍 Haydovchi manzilga yetib keldi!", state)

async def handle_waiting_for_customer(chat_id: int, trip_id: int, driver_id: int, state: FSMContext):
    """Mijozni kutishda"""
    await send_status_update(chat_id, trip_id, "⏳ Haydovchi sizni kutmoqda...", state)

async def handle_trip_in_progress(chat_id: int, trip_id: int, driver_id: int, state: FSMContext):
    """Trip boshlanganda"""
    await send_status_update(chat_id, trip_id, "🚕 Sayohat boshlandi!", state)

async def handle_trip_completed(chat_id: int, trip_id: int, driver_id: int, state: FSMContext):
    """Trip tugaganda - driver ma'lumotlari message ni o'chiradi va detail ma'lumotlarini ko'rsatadi"""
    try:
        from aiogram import Bot
        from bot.config import config
        
        # Bot ni to'g'ri initialize qilish
        try:
            bot = Bot.get_current()
            if not bot:
                bot = Bot(token=config.BOT_TOKEN)
        except:
            bot = Bot(token=config.BOT_TOKEN)
        
        # Trip detail ma'lumotlarini olish
        print(f"DEBUG: Getting trip detail for trip #{trip_id}")
        trip_detail = await api_client.get_trip_detail(trip_id)
        print(f"DEBUG: Trip detail response: {trip_detail}")
        
        # Response ni tekshirish
        if trip_detail and isinstance(trip_detail, dict):
            trip_number = trip_detail.get('trip_number', f"#{trip_id}")
            total_fare = trip_detail.get('total_fare', 0)
            actual_distance = trip_detail.get('actual_distance_km', 0)
            driver = trip_detail.get('driver', {})
            completed_at = trip_detail.get('completed_at', '')
            
            response_text = "✅ *Sayohat tugadi!*\n\n"
            response_text += f"🚖 Buyurtma raqami: {trip_number}\n"
            response_text += f"💰 Jami to'lov: {total_fare} so'm\n"
            
            if actual_distance:
                response_text += f"📏 Masofa: {actual_distance} km\n"
            
            if driver:
                response_text += f"\n🚗 *Haydovchi ma'lumotlari:*\n"
                response_text += f"👤 Ism: {driver.get('full_name', 'Noma\'lum')}\n"
                response_text += f"🚗 Mashina: {driver.get('car_model', 'Noma\'lum')} ({driver.get('car_color', 'Noma\'lum')})\n"
                response_text += f"🔢 Raqami: {driver.get('car_number', 'Noma\'lum')}\n"
            
            response_text += f"\n⭐ Haydovchini baholang:\n"
            response_text += "👍 Yaxshi (5 yulduz)\n"
            response_text += "👎 Yomon (1 yulduz)\n\n"
            response_text += "🏠 Asosiy menyu:"
        else:
            # Fallback response
            response_text = "✅ *Sayohat tugadi!*\n\n"
            response_text += f"🚖 Buyurtma #{trip_id} muvaffaqiyatli yakunlandi.\n\n"
            response_text += f"\n⭐ Haydovchini baholang:\n"
            response_text += "👍 Yaxshi (5 yulduz)\n"
            response_text += "👎 Yomon (1 yulduz)\n\n"
            response_text += "🏠 Asosiy menyu:"
        
        # Driver ma'lumotlari message ni o'chirish
        user_data = await state.get_data()
        driver_message_id = user_data.get('trip_status_message_id')
        status_update_message_id = user_data.get('status_update_message_id')
        trip_created_message_id = user_data.get('trip_created_message_id')
        
        if driver_message_id:
            try:
                await bot.delete_message(chat_id, driver_message_id)
                print(f"DEBUG: Deleted driver info message {driver_message_id}")
            except Exception as delete_error:
                print(f"DEBUG: Could not delete driver message: {delete_error}")
        
        if status_update_message_id:
            try:
                await bot.delete_message(chat_id, status_update_message_id)
                print(f"DEBUG: Deleted status update message {status_update_message_id}")
            except Exception as delete_error:
                print(f"DEBUG: Could not delete status update message: {delete_error}")
        
        if trip_created_message_id:
            try:
                await bot.delete_message(chat_id, trip_created_message_id)
                print(f"DEBUG: Deleted trip created message {trip_created_message_id}")
            except Exception as delete_error:
                print(f"DEBUG: Could not delete trip created message: {delete_error}")
        
        # Final message yuborish - rating klaviaturasi bilan
        from bot.keyboards.inline import get_rating_keyboard
        await bot.send_message(
            chat_id,
            response_text,
            reply_markup=get_rating_keyboard(trip_id)
        )
        
    except Exception as e:
        logger.error(f"Trip completed handling error: {e}")
        print(f"DEBUG: Trip completed handling error: {e}")

# ... (rest of the code remains the same)
async def send_status_update(chat_id: int, trip_id: int, status_text: str, state: FSMContext):
    """Status yangilanishini yuborish - bir xil message da yangilaydi"""
    try:
        from aiogram import Bot
        from bot.config import config
        
        # Bot ni to'g'ri initialize qilish
        try:
            bot = Bot.get_current()
            if not bot:
                bot = Bot(token=config.BOT_TOKEN)
        except:
            bot = Bot(token=config.BOT_TOKEN)
        
        response_text = f"📊 *Buyurtma #{trip_id} holati*\n\n"
        response_text += f"{status_text}"
        
        # Oldingi status update message ni o'chirish
        user_data = await state.get_data()
        old_status_message_id = user_data.get('status_update_message_id')
        
        if old_status_message_id:
            try:
                await bot.delete_message(chat_id, old_status_message_id)
                print(f"DEBUG: Deleted old status update message {old_status_message_id}")
            except Exception as delete_error:
                print(f"DEBUG: Could not delete old status update message: {delete_error}")
        
        # Yangi status update message yuborish
        sent_message = await bot.send_message(
            chat_id,
            response_text,
            reply_markup=get_trip_status_keyboard(trip_id)
        )
        
        # Yangi status update message ID ni saqlash
        await state.update_data(status_update_message_id=sent_message.message_id)
        print(f"DEBUG: Status update message sent, new message ID: {sent_message.message_id}")
        
    except Exception as e:
        logger.error(f"Status update error: {e}")
        print(f"DEBUG: Status update error: {e}")
