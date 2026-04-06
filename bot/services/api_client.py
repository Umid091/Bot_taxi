import aiohttp
import asyncio
from typing import Dict, Any, Optional
from bot.config import config


class APIClient:
    def __init__(self):
        self.base_url = config.API_BASE_URL
        self.session: Optional[aiohttp.ClientSession] = None
        self.token: Optional[str] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=config.REQUEST_TIMEOUT)
            self.session = aiohttp.ClientSession(
                timeout=timeout,
                headers={"Content-Type": "application/json"}
            )
        return self.session
    
    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
    
    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        session = await self._get_session()
        url = f"{self.base_url}{endpoint}"
        kwargs["headers"] = self._get_headers()
        
        try:
            async with session.request(method, url, **kwargs) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 201:
                    return await response.json()
                elif response.status == 400:
                    error_data = await response.json()
                    raise ValueError(f"Bad Request: {error_data.get('detail', 'Unknown error')}")
                elif response.status == 401:
                    raise ValueError("Authentication failed")
                elif response.status == 404:
                    raise ValueError("Resource not found")
                else:
                    error_text = await response.text()
                    raise ValueError(f"HTTP {response.status}: {error_text}")
        except aiohttp.ClientError as e:
            raise ValueError(f"Network error: {str(e)}")
        except asyncio.TimeoutError:
            raise ValueError("Request timeout")
    
    async def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        return await self._request("POST", endpoint, json=data)
    
    async def get(self, endpoint: str) -> Dict[str, Any]:
        return await self._request("GET", endpoint)
    
    async def put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        return await self._request("PUT", endpoint, json=data)
    
    async def delete(self, endpoint: str) -> Dict[str, Any]:
        return await self._request("DELETE", endpoint)
    
    # Auth methods
    async def customer_signup(self, phone_number: str, full_name: str, password: str, telegram_id: int) -> Dict[str, Any]:
        data = {
            "phone_number": phone_number,
            "full_name": full_name,
            "password": password,
            "telegram_id": telegram_id
        }
        return await self.post("/api/v1/auth/customer/signup", data)
    
    async def login(self, phone_number: str, password: str) -> Dict[str, Any]:
        data = {
            "phone_number": phone_number,
            "password": password
        }
        result = await self.post("/api/v1/auth/login", data)
        if "access_token" in result:
            self.token = result["access_token"]
        return result
    
    async def get_user_by_telegram_id(self, telegram_id: int) -> Dict[str, Any]:
        """Telegram ID orqali foydalanuvchi ma'lumotlarini olish"""
        return await self.get(f"/api/v1/auth/user/by-telegram/{telegram_id}")
    
    async def check_user_exists(self, telegram_id: int) -> bool:
        """Foydalanuvchi mavjudligini tekshirish"""
        try:
            result = await self.get_user_by_telegram_id(telegram_id)
            return result.get("exists", False) or result.get("id") is not None
        except Exception as e:
            # API ishlamasa, log qilamiz va False qaytaramiz
            print(f"API xatolik (check_user_exists): {e}")
            return False
    
    async def get_service_types(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """Xizmat turlarini lokatsiya bo'yicha olish"""
        params = {
            "latitude": latitude,
            "longitude": longitude
        }
        return await self._request("GET", "/api/v1/customer/service-types", params=params)
    
    # Taxi methods
    async def create_trip(self, telegram_id: int, service_type_id: int, 
                         pickup_latitude: float, pickup_longitude: float,
                         pickup_address: str = "") -> Dict[str, Any]:
        """Trip yaratish"""
        data = {
            "telegram_id": telegram_id,
            "service_type_id": service_type_id,
            "trip_type": "unknown_destination",
            "pickup_latitude": pickup_latitude,
            "pickup_longitude": pickup_longitude,
            "pickup_address": pickup_address,
            "customer_notes": "Telegram orqali buyurtma"
        }
        return await self.post("/api/v1/auth/telegram/trips", data)
    
    async def get_trips(self) -> Dict[str, Any]:
        return await self.get("/api/v1/customer/trips")
    
    async def get_user_trips(self, telegram_id: int, start_date: str = None, end_date: str = None, limit: int = None, offset: int = None) -> Dict[str, Any]:
        """Foydalanuvchi buyurtmalarini olish"""
        # Query params bilan URL yasash
        params = []
        if start_date:
            params.append(f"start_date={start_date}")
        if end_date:
            params.append(f"end_date={end_date}")
        if limit:
            params.append(f"limit={limit}")
        if offset:
            params.append(f"offset={offset}")
        
        endpoint = f"/api/v1/auth/telegram/trips/{telegram_id}"
        if params:
            endpoint += "?" + "&".join(params)
        
        return await self.get(endpoint)
    
    async def cancel_trip(self, trip_id: int, telegram_id: int, cancellation_reason: str) -> Dict[str, Any]:
        """Tripni bekor qilish"""
        data = {
            "telegram_id": telegram_id,
            "cancellation_reason": cancellation_reason
        }
        return await self.post(f"/api/v1/auth/telegram/trips/{trip_id}/cancel", data)
    
    async def get_trip_status(self, trip_id: int) -> Dict[str, Any]:
        """Trip holatini olish"""
        return await self.get(f"/api/v1/auth/telegram/trips/{trip_id}")
    
    async def get_driver_info(self, driver_id: int) -> Dict[str, Any]:
        """Haydovchi ma'lumotlarini olish"""
        return await self.get(f"/api/v1/auth/telegram/driver/{driver_id}")
    
    async def get_trip_detail(self, trip_id: int) -> Dict[str, Any]:
        """Trip detail ma'lumotlarini olish"""
        return await self.get(f"/api/v1/auth/telegram/trips/{trip_id}/detail")
    
    async def rate_trip(self, trip_id: int, telegram_id: int, rating: int, comment: str = "") -> Dict[str, Any]:
        """Tripni baholash"""
        data = {
            "telegram_id": telegram_id,
            "rating": rating,
            "comment": comment
        }
        return await self.post(f"/api/v1/auth/telegram/trips/{trip_id}/rate", data)
    
    async def check_user_by_phone(self, phone_number: str, telegram_id: int) -> Dict[str, Any]:
        """Telefon raqam orqali foydalanuvchini tekshirish"""
        data = {
            "phone_number": phone_number,
            "telegram_id": telegram_id
        }
        return await self.post("/api/v1/auth/telegram/check-user", data)
    
    def set_token(self, token: str):
        self.token = token
    
    def clear_token(self):
        self.token = None

    # --- YANDEX EATS COMMERCE ENDPOINTS (Backend developer ulashi uchun) ---
    async def get_nearby_stores(self, lat: float, lng: float) -> list:
        """
        Lokatsiya bo'yicha yaqin atrofdagi restoran/do'konlarni olish (radius: 3-5km).
        Backendda POST /api/v1/commerce/stores/nearby yasalishi kerak.
        Faqat active bo'lgan va yetkazib beradigan storelar qaytarilishi kerak.
        """
        # data = {"lat": lat, "lng": lng}
        # return await self.post("/api/v1/commerce/stores/nearby", data)
        return []
        
    async def get_stores_by_category(self, category_slug: str, lat: float, lng: float) -> list:
        """
        Kategoriya bo'yicha filter qilingan do'konlarni olish.
        Backendda GET /api/v1/commerce/stores?category={slug}&lat={lat}&lng={lng} yasaladi.
        Asosan shu orqali: nomi, rating, delivery time, delivery price lar olinadi.
        """
        # return await self.get(f"/api/v1/commerce/stores?category={category_slug}&lat={lat}&lng={lng}")
        return []
        
    async def get_store_products(self, store_id: int) -> list:
        """Restoranning mahsulotlar menyusini olish. (GET /products?store_id=X)"""
        # return await self.get(f"/api/v1/commerce/products?store_id={store_id}")
        return []
        
    async def get_product_detail(self, product_id: int) -> Dict[str, Any]:
        """Bitta mahsulot haqida to'liq ma'lumot"""
        # return await self.get(f"/api/v1/commerce/products/{product_id}")
        return {}

    async def create_commerce_order(self, telegram_id: int, cart: list, lat: float, lng: float) -> Dict[str, Any]:
        """
        Savatdagi mahsulotlarni va yetkazib berish manzilini backendga yuborib buyurtma yaratish.
        Backendda POST /api/v1/commerce/orders yasalishi kerak.
        """
        # data = {
        #     "telegram_id": telegram_id,
        #     "lat": lat,
        #     "lng": lng,
        #     "items": [{"product_id": item['id'], "quantity": 1, "price": item['price']} for item in cart],
        #     "total_amount": sum([item['price'] for item in cart])
        # }
        # return await self.post("/api/v1/commerce/orders", data)
        return {"success": True, "order_id": 1}

    async def get_commerce_orders(self, telegram_id: int, limit: int = 5) -> Dict[str, Any]:
        """
        Foydalanuvchining avvalgi Oziq-ovqat/Commerce buyurtmalari tarixini olish.
        Backendda GET /api/v1/commerce/orders/{telegram_id} yasalishi kerak.
        """
        # params = {"limit": limit}
        # return await self.get(f"/api/v1/commerce/orders/{telegram_id}", params=params)
        return {"success": True, "orders": []}

# Global instance
api_client = APIClient()

# --- DEMO REJIM UCHUN QO'SHIMCHA ---
class DemoAPIClient(APIClient):
    # Dummy ma'lumotlar bazasi
    _users = {
        1: {
            "id": 1,
            "full_name": "Demo Foydalanuvchi",
            "phone_number": "+998901234567",
            "telegram_id": 1
        }
    }
    
    _stores = [
        {"id": 1, "name": "Oqtepa Lavash", "category": "food", "rating": 4.8, "lat": 41.3111, "lng": 69.2797, "delivery_time": 25, "delivery_price": 9000, "is_active": True},
        {"id": 2, "name": "EVOS", "category": "food", "rating": 4.6, "lat": 41.3121, "lng": 69.2787, "delivery_time": 30, "delivery_price": 10000, "is_active": True},
        {"id": 3, "name": "Max Way", "category": "food", "rating": 4.5, "lat": 41.3101, "lng": 69.2807, "delivery_time": 35, "delivery_price": 10000, "is_active": True},
        {"id": 4, "name": "Chopar Pizza", "category": "food", "rating": 4.9, "lat": 41.3150, "lng": 69.2850, "delivery_time": 40, "delivery_price": 12000, "is_active": True},
        {"id": 5, "name": "Bellissimo", "category": "food", "rating": 4.7, "lat": 41.3160, "lng": 69.2840, "delivery_time": 45, "delivery_price": 12000, "is_active": True},
        {"id": 6, "name": "Safia", "category": "food", "rating": 4.9, "lat": 41.3140, "lng": 69.2820, "delivery_time": 20, "delivery_price": 8000, "is_active": True},
        {"id": 7, "name": "Korzinka", "category": "market", "rating": 4.9, "lat": 41.3150, "lng": 69.2850, "delivery_time": 45, "delivery_price": 15000, "is_active": True},
        {"id": 8, "name": "Makro", "category": "market", "rating": 4.7, "lat": 41.3160, "lng": 69.2840, "delivery_time": 50, "delivery_price": 15000, "is_active": True},
        {"id": 9, "name": "Havas", "category": "market", "rating": 4.4, "lat": 41.3170, "lng": 69.2830, "delivery_time": 30, "delivery_price": 12000, "is_active": True},
        {"id": 10, "name": "Fix Price", "category": "market", "rating": 4.3, "lat": 41.3180, "lng": 69.2820, "delivery_time": 40, "delivery_price": 12000, "is_active": True},
        {"id": 11, "name": "OxyMed", "category": "pharmacy", "rating": 4.8, "lat": 41.3111, "lng": 69.2800, "delivery_time": 15, "delivery_price": 8000, "is_active": True},
        {"id": 12, "name": "Dori-Darmon", "category": "pharmacy", "rating": 4.6, "lat": 41.3121, "lng": 69.2810, "delivery_time": 20, "delivery_price": 8000, "is_active": True},
        {"id": 13, "name": "Arzon Apteka", "category": "pharmacy", "rating": 4.5, "lat": 41.3131, "lng": 69.2820, "delivery_time": 25, "delivery_price": 7000, "is_active": True}
    ]
    
    _products = [
        {"id": 1, "name": "Lavash Standart", "price": 28000, "store_id": 1},
        {"id": 2, "name": "Lavash Sirli", "price": 32000, "store_id": 1},
        {"id": 3, "name": "Gamburger", "price": 30000, "store_id": 2},
        {"id": 4, "name": "Chizburger", "price": 35000, "store_id": 2},
        {"id": 5, "name": "Sendvich", "price": 25000, "store_id": 3},
        {"id": 6, "name": "Margarita Pitsa", "price": 55000, "store_id": 4},
        {"id": 7, "name": "Kombos Pitsa", "price": 75000, "store_id": 5},
        {"id": 8, "name": "Asalli Tort", "price": 15000, "store_id": 6},
        {"id": 9, "name": "Sut 1L", "price": 12000, "store_id": 7},
        {"id": 10, "name": "Tuxum 10talik", "price": 15000, "store_id": 7},
        {"id": 11, "name": "Yog' 1L", "price": 18000, "store_id": 8},
        {"id": 12, "name": "Shakar 1kg", "price": 11000, "store_id": 9},
        {"id": 13, "name": "Choy", "price": 5000, "store_id": 10},
        {"id": 14, "name": "Parasetamol", "price": 2500, "store_id": 11},
        {"id": 15, "name": "Serebro", "price": 15000, "store_id": 11},
        {"id": 16, "name": "Sprey", "price": 45000, "store_id": 12},
        {"id": 17, "name": "Vitamin C", "price": 12000, "store_id": 13},
    ]

    async def check_user_exists(self, telegram_id: int) -> bool:
        return True

    async def get_user_by_telegram_id(self, telegram_id: int) -> Dict[str, Any]:
        return {
            "exists": True,
            "user": {
                "id": 1,
                "full_name": "Demo Foydalanuvchi",
                "phone_number": "+998901234567",
                "telegram_id": telegram_id
            }
        }
        
    async def check_user_by_phone(self, phone_number: str, telegram_id: int) -> Dict[str, Any]:
        return {
            "exists": True,
            "user": {
                "id": 1,
                "full_name": "Demo Foydalanuvchi",
                "phone_number": phone_number,
                "telegram_id": telegram_id
            }
        }
        
    async def login(self, phone_number: str, password: str) -> Dict[str, Any]:
        return {
            "access_token": "demo_token_12345",
            "user": {
                "id": 1,
                "full_name": "Demo Foydalanuvchi",
                "phone_number": phone_number,
                "telegram_id": 1
            }
        }
        
    async def customer_signup(self, phone_number: str, full_name: str, password: str, telegram_id: int) -> Dict[str, Any]:
        return {
            "success": True,
            "id": 2,
            "full_name": full_name,
            "phone_number": phone_number,
            "telegram_id": telegram_id
        }

    async def get_service_types(self, latitude: float, longitude: float) -> Dict[str, Any]:
        return {
            "services": [
                {"id": 1, "name": "Yandex Eats Delivery", "price_per_km": 0}
            ]
        }

    async def get_nearby_stores(self, lat: float, lng: float) -> list:
        # Mock: hamma activelarni qaytaramiz
        return [s for s in self._stores if s.get('is_active')]
        
    async def get_stores_by_category(self, category_slug: str, lat: float, lng: float) -> list:
        return [s for s in self._stores if s['category'] == category_slug]
        
    async def get_store_products(self, store_id: int) -> list:
        return [p for p in self._products if p['store_id'] == store_id]
        
    async def get_product_detail(self, product_id: int) -> Dict[str, Any]:
        for p in self._products:
            if p['id'] == product_id:
                return p
        return None

    async def create_commerce_order(self, telegram_id: int, cart: list, lat: float, lng: float) -> Dict[str, Any]:
        """Faqat xato bermay ishlasin deb uydirma (mock) javob qaytaramiz"""
        # Aytaylik, buyurtma nomeri random
        import random
        order_num = random.randint(10000, 99999)
        return {
            "success": True, 
            "order_id": order_num,
            "message": "Demo: Buyurtma qabul qilindi"
        }

    async def get_commerce_orders(self, telegram_id: int, limit: int = 5) -> Dict[str, Any]:
        """Demo rejimida o'tgan buyurtmalarni qaytarish"""
        return {
            "success": True,
            "orders": [
                {
                    "id": 84920,
                    "date": "2026-04-05",
                    "status": "pending",
                    "total_amount": 55000,
                    "items": [{"name": "Lavash", "quantity": 1}],
                    "store_name": "Oqtepa Lavash"
                },
                {
                    "id": 84890,
                    "date": "2026-04-04",
                    "status": "completed",
                    "total_amount": 115000,
                    "items": [{"name": "Qo'ziqorinli pitsa (30 sm)", "quantity": 1}, {"name": "Margarita", "quantity": 1}],
                    "store_name": "Chopar Pizza"
                }
            ]
        }

# APIClient o'rniga Demo variantni ishga tushiramiz
api_client = DemoAPIClient()