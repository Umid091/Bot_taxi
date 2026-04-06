# Telegram Commerce Bot (Location-First Flow)

 Ushbu loyiha Glovo / Yandex Eats kabi **Location-first** (Avval lokatsiya so'raladigan) arxitekturada qurilgan. Bot Clean Code qoidalariga asoslanib, backend bilan juda oson va muammosiz bog'lanishi uchun maxsus obstraksiyalar qilingan.

## 🧭 Flow (To'liq Ketma-Ketlik)

Bot foydalanuvchidan qadam-ba-qadam ma'lumotlarni yig'ib boradi:

1. **Start va Auth (Userni tekshirish):**
   Foydalanuvchi `/start` bosganda, xuddi TZ da aytilganidek, darhol **Bazada bor yoki yo'qligi** tekshiriladi (`GET /api/v1/user/by-telegram/{id}`). Agar yo'q bo'lsa, ro'yxatdan o'tish (Telefon raqam so'rash) jarayoniga yo'naltiriladi.

2. **Lokatsiya so'rash (Location Request):**
   Kliend "🛒 Commerce" tugmasini bosganda, uning yetkazib berish manzili so'raladi (📍 *Buyurtma berish uchun joylashuvingizni yuboring*).

3. **Dinamik Kategoriyalar (Nearby Stores radiusida):**
   Bot `POST /api/v1/commerce/stores/nearby` orqali berilgan lokatsiya atrofidagi do'konlarni tekshiradi. Foydalanuvchiga **faqat uning atrofida bor bo'lgan** do'konlarning kategoriyalarigina (Masalan, atrofda faqat dorixona bo'lsa faqat 💊 Dorixona) ko'rsatiladi. 

4. **Kategoriyadan -> Do'konlar ro'yxatiga:**
   Foydalanuvchi Kategoriyani tanlaydi (Masalan: 🍔 Ovqat). Shundan so'ng, qidirilgan do'konlar ichidan faqat Ovqatga tegishli do'konlar (Restoranlar) reytingi bilan chiqadi (Masalan: *1. Oqtepa Lavash ⭐️4.8*).

5. **Do'kondan -> Mahsulotlarga:**
   Kliend restoranni tanlaganda, backendga `GET /api/v1/commerce/stores/{id}/products` uriladi. Restoranning nima taomlari bo'lsa klaviaturada chiqib keladi.

6. **Savat (Cart) shakllanishi:**
   Foydalanuvchi "Savatga qo'shish"ni bosganda, mahsulotlar uning FSM (MemoryStorage/Redis) sessiyasida to'planib boradi. U istalgancha mahsulot qo'shishi yoki savatdan o'chirishi mumkin.

7. **Buyurtmani rasmiylashtirish (Checkout):**
   Kliend "✅ Buyurtma berish" tugmasini bossa, yig'ilgan Savat (Cart), umumiy summa, foydalanuvchi Telegram ID va barcha koordinatalari (lat, lng) **bitta tayyor JSON orqali** haqiqiy Backend tranzaksiyasi uchun yuboriladi (`POST /api/v1/commerce/orders`).

---

## 🛠️ Backend Dasturchi Qanday Ulaydi? (API Endpoints)

Backend dasturchining ishi nihoyatda oson! Botda qator-qator kodni kavlamaydi. Tayyor `bot/services/api_client.py` faylida **`APIClient`** klassi yozilgan. Barcha frontend (bot) amallari faqat shu klassning aniq metodlarini chaqiradi.

Baza ulash uchun u quyidagi metodlarga mos endpointlarga yo'naltirish yozadi:

1. **`get_nearby_stores(self, lat, lng)`**
   * Backend funksiyasi: radius (masalan 3000 metr) bo'yicha masofani hisoblab (PostGIS qoidasida: `ST_DWithin(...)`), faqat "active" bo'lgan restoranlarni (id, name, category_id, rating bilan) qaytarishi kerak. 
2. **`get_store_products(self, store_id)`**
   * Backend funksiyasi: Tanlangan restoranga tegishli bo'lgan mahsulotlar menyusini (id, name, price) ro'yxatda uzatadi.
3. **`create_commerce_order(self, telegram_id, cart, lat, lng)`**
   * Backend funksiyasi: Bu Checkout qismi. Savat formati va umumiy summani tekshirib (Backend logika), o'z `orders` tablitsasiga yangi zakaz yozadi va order ID (Buyurtma raqami) qaytaradi.
4. **`get_commerce_orders(self, telegram_id, limit)`**
   * Backend funksiyasi: User tarixni ("Mening buyurtmalarim") ko'rganda, uning statuslarini (`pending`, `completed` va hk.) qaytarishi lozim.

**Muhim Izoh:** 
*Hozir botni bemalol API bo'lmasdan ham sinash uchun testli (Mock) databaza ishlatilgan. Reallikka (Production) o'tkazish uchun `api_client.py` eng oxiridagi `api_client = DemoAPIClient()` yozuvini oddiy `api_client = APIClient()` qilib o'zgartirish kifoya, shunda siz ulaydigan haqiqiy API Endpointlar ishlab ketadi.*
