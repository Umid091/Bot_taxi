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


# Global instance
api_client = APIClient()
