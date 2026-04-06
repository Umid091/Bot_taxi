import os
from typing import Optional

class Config:
    # Telegram Bot Token
    # BOT_TOKEN: str = os.getenv("BOT_TOKEN", "8498756232:AAHgJXU3O0RJbydYxznjupulhRmoL7N0R2I")
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "8592477442:AAFj0hV_g98nJkskzITmwVGaBooiApvkOiQ")
    # Backend API
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
    
    # Database (agar kerak bo'lsa)
    DATABASE_URL: Optional[str] = os.getenv("DATABASE_URL")
    
    # Admin IDs
    ADMIN_IDS: list[int] = list(map(int, os.getenv("ADMIN_IDS", "").split(","))) if os.getenv("ADMIN_IDS") else []
    
    # Debug mode
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # Session ma'lumotlari
    SESSION_TTL: int = 3600  # 1 soat
    
    # So'rovlar uchun timeout
    REQUEST_TIMEOUT: int = 30
    
    # MQTT Broker Configuration
    MQTT_BROKER_HOST: str = os.getenv("MQTT_BROKER_HOST", "localhost")
    MQTT_BROKER_PORT: int = int(os.getenv("MQTT_BROKER_PORT", "1883"))
    MQTT_USERNAME: str = os.getenv("MQTT_USERNAME", "taxi_user")
    MQTT_PASSWORD: str = os.getenv("MQTT_PASSWORD", "Elbek780900e")

config = Config()
