import os
from typing import Optional

class Config:
    # Telegram Bot Token
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "8498756232:AAHgJXU3O0RJbydYxznjupulhRmoL7N0R2I")
    
    # Backend API
    API_BASE_URL: str = os.getenv("API_BASE_URL", "http://localhost:8000")
    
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

config = Config()
