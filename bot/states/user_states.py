from aiogram.fsm.state import State, StatesGroup


class AuthStates(StatesGroup):
    """Autentifikatsiya uchun state'lar"""
    waiting_phone = State()
    waiting_full_name = State()
    waiting_signup_password = State()
    waiting_login_password = State()
    waiting_password = State()
    waiting_service_location = State()


class TaxiStates(StatesGroup):
    """Taxi buyurtma uchun state'lar"""
    taxi_menu = State()
    waiting_pickup_location = State()
    waiting_dropoff_location = State()
    confirming_trip = State()
    waiting_trip_note = State()
    waiting_rating_comment = State()


class CommerceStates(StatesGroup):
    """Commerce xizmatlari uchun state'lar"""
    browsing_categories = State()
    browsing_products = State()
    viewing_product = State()
    adding_to_cart = State()
    checkout = State()


class UserStates(StatesGroup):
    """Umumiy foydalanuvchi state'lari"""
    main_menu = State()
    settings = State()
    support = State()
