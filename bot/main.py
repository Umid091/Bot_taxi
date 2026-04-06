import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from bot.config import config
from bot.handlers import start, auth, taxi, commerce
from bot.services.api_client import api_client


# Logging sozlamalari
logging.basicConfig(
    level=logging.INFO if not config.DEBUG else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def set_bot_commands(bot: Bot):
    """Bot komandalarini o'rnatish"""
    commands = [
        BotCommand(command="/start", description="🚀 Botni ishga tushirish"),
        BotCommand(command="/help", description="❓ Yordam"),
        BotCommand(command="/cancel", description="❌ Amalni bekor qilish"),
        BotCommand(command="/profile", description="👤 Profil"),
    ]
    await bot.set_my_commands(commands)


async def on_startup(dispatcher: Dispatcher, bot: Bot):
    """Bot ishga tushganda bajariladigan funksiya"""
    logger.info("Bot ishga tushdi!")
    await set_bot_commands(bot)
    
    # Adminlarga xabar yuborish
    if config.ADMIN_IDS:
        for admin_id in config.ADMIN_IDS:
            try:
                await bot.send_message(
                    admin_id,
                    "🚀 Bot muvaffaqiyatli ishga tushdi!"
                )
            except Exception as e:
                logger.error(f"Admin {admin_id} ga xabar yuborishda xatolik: {e}")


async def on_shutdown(dispatcher: Dispatcher, bot: Bot):
    """Bot to'xtaganda bajariladigan funksiya"""
    logger.info("Bot to'xtayapti...")
    
    # API client ni yopish
    await api_client.close()
    
    # Adminlarga xabar yuborish
    if config.ADMIN_IDS:
        for admin_id in config.ADMIN_IDS:
            try:
                await bot.send_message(
                    admin_id,
                    "🛑 Bot to'xtatildi."
                )
            except Exception as e:
                logger.error(f"Admin {admin_id} ga xabar yuborishda xatolik: {e}")


def register_handlers(dp: Dispatcher):
    """Handlerlarni ro'yxatdan o'tkazish"""
    dp.include_router(start.router)
    dp.include_router(auth.router)
    dp.include_router(commerce.router)
    dp.include_router(taxi.router)


async def main():
    """Asosiy funksiya"""
    # Botni yaratish
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.MARKDOWN
        )
    )
    
    # Dispatcher yaratish
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Handlerlarni ro'yxatdan o'tkazish
    register_handlers(dp)
    
    # Startup va shutdown eventlari
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    try:
        # Botni ishga tushurish
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )
    except KeyboardInterrupt:
        logger.info("Bot to'xtatildi (KeyboardInterrupt)")
    except Exception as e:
        logger.error(f"Botni ishga tushurishda xatolik: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot to'xtatildi!")
    except Exception as e:
        print(f"Xatolik: {e}")
