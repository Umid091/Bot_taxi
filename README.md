# Taxi & Commerce Telegram Bot

Python (aiogram 3.x) yordamida yaratilgan taxi va commerce xizmatlari uchun Telegram bot.

## Xususiyatlari

- 🚕 Taxi buyurtma berish (lokatsiya orqali)
- 🛒 Commerce xizmatlari (mahsulot xaridi)
- 👤 Foydalanuvchi autentifikatsiyasi
- 📊 Buyurtmalar tarixi
- ⚙️ Shaxsiy sozlamalar
- 🇺🇿 O'zbek tilida interfeys

## Texnologiyalar

- Python 3.12+
- aiogram 3.x (async Telegram bot framework)
- aiohttp (HTTP so'rovlar)
- FastAPI backend API

## O'rnatish

1. Repozitoriyani kloning:
```bash
git clone <repository-url>
cd Taxi_bot
```

2. Virtual muhit yaratish:
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. Dependentsiyalarni o'rnatish:
```bash
pip install -r requirements.txt
```

4. Konfiguratsiya faylini yaratish:
```bash
cp .env.example .env
```

5. `.env` faylini to'ldiring:
```env
BOT_TOKEN=your_telegram_bot_token
API_BASE_URL=http://localhost:8000
ADMIN_IDS=123456789,987654321
DEBUG=False
```

## Ishga tushurish

```bash
cd bot
python main.py
PYTHONPATH=. python bot/main.py
```

## Fayl tuzilmasi

```
bot/
├── main.py                 # Asosiy bot fayli
├── config.py              # Konfiguratsiya
├── handlers/              # Handlerlar
│   ├── start.py          # Start komandasi
│   ├── auth.py           # Autentifikatsiya
│   ├── taxi.py           # Taxi xizmatlari
│   └── commerce.py       # Commerce xizmatlari
├── keyboards/             # Klaviaturalar
│   ├── reply.py          # Reply klaviaturalar
│   └── inline.py         # Inline klaviaturalar
├── states/                # FSM state'lari
│   └── user_states.py    # Foydalanuvchi state'lari
├── services/              # Xizmatlar
│   └── api_client.py     # API client
└── utils/                 # Yordamchi funksiyalar
    └── helpers.py        # Helper funksiyalar
```

## Backend API

Bot quyidagi API endpointlaridan foydalanadi:

### Auth
- `POST /api/v1/auth/customer/signup` - Ro'yxatdan o'tish
- `POST /api/v1/auth/login` - Kirish

### Taxi
- `POST /api/v1/customer/trips` - Sayohat yaratish
- `GET /api/v1/customer/trips` - Sayohatlar ro'yxati
- `POST /api/v1/customer/trips/{id}/cancel` - Bekor qilish

## Bot komandalari

- `/start` - Botni ishga tushirish
- `/help` - Yordam
- `/cancel` - Amalni bekor qilish
- `/profile` - Profil

## Rivojlanish

Loyihani rivojlantirish uchun quyidagi qadamlarni bajaring:

1. Yangi xususiyat qo'shish uchun tegishli handler faylini tanlang
2. Kerakli state'larni `states/user_states.py` ga qo'shing
3. Klaviaturalarni `keyboards/` papkasida yarating
4. API integratsiyasi uchun `services/api_client.py` ni yangilang

## Contributing

1. Fork qiling
2. Feature branch yarating (`git checkout -b feature/AmazingFeature`)
3. Commit qiling (`git commit -m 'Add some AmazingFeature'`)
4. Push qiling (`git push origin feature/AmazingFeature`)
5. Pull request oching

## Litsenziya

Bu loyiha MIT litsenziyasi ostida tarqatiladi.

## Muallif

[Elbek] - [elbek@example.com]

## Support

Agar savollaringiz bo'lsa, iltimos, bog'laning:
- Telegram: @your_username
- Email: support@example.com
