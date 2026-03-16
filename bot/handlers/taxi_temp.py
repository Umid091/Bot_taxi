@router.callback_query(F.data.startswith("confirm_service:"))
async def handle_confirm_service_impl(callback: CallbackQuery, state: FSMContext):
    """Eski confirm_service implementatsiyasi - endi ishlatilmaydi"""
    await callback.answer("Bu funksiya endi ishlatilmaydi. Note so'rash funksiyasidan foydalaning.")
