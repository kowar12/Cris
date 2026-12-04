import asyncio
import logging
import os
from dotenv import load_dotenv

# Загружаем токен из файла .env
load_dotenv()

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, LabeledPrice, PreCheckoutQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN") 
OWNER_ID = 6564750882

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- СОСТОЯНИЯ ---
class GiftState(StatesGroup):
    waiting_for_text = State()       
    waiting_for_username = State()   

# --- 1. ГЛАВНОЕ МЕНЮ (СТАРТ) ---
@dp.message(Command("start"))
async def cmd_start(message: Message):
    builder = InlineKeyboardBuilder()
    # ТУТ ИЗМЕНЕНА ЦЕНА МИШКИ НА 15
    builder.button(text="🧸 Мишка (15 ⭐)", callback_data="gift_bear")
    builder.button(text="❤️ Сердце (27 ⭐)", callback_data="gift_heart")
    builder.button(text="🌹 Роза (50 ⭐)", callback_data="gift_rose")
    builder.button(text="💍 Кольцо (130 ⭐)", callback_data="gift_ring")
    builder.adjust(1) 
    
    text = (
        "Привет! Это бот-развлекалка.\n"
        "Здесь ты можешь заказать **подарки от Криштиану Роналду**! ⚽️\n\n"
        "⚠️ *Внимание: этот бот не имеет никакого отношения к реальному Криштиану Роналду. Это шутка.*\n\n"
        "Выбери подарок, который хочешь отправить:"
    )
    
    await message.answer(text=text, parse_mode="Markdown", reply_markup=builder.as_markup())

# --- 2. ВЫБОР ПОДАРКА (КНОПКИ) ---
@dp.callback_query(F.data.startswith("gift_"))
async def select_gift(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    # ТУТ ИЗМЕНЕНА ЦЕНА МИШКИ НА 15
    if callback.data == "gift_bear": price, name = 15, "Мишка"
    elif callback.data == "gift_heart": price, name = 27, "Сердце"
    elif callback.data == "gift_rose": price, name = 50, "Роза"
    elif callback.data == "gift_ring": price, name = 130, "Кольцо"
    else: return

    await state.update_data(gift_name=name, gift_price=price)
    
    await callback.message.answer(
        f"Ты выбрал: *{name}* за {price} ⭐.\n\nШаг 1. Напиши текст открытки:", 
        parse_mode="Markdown"
    )
    await state.set_state(GiftState.waiting_for_text)

# --- 3. ПОЛУЧЕНИЕ ТЕКСТА И ВЫБОР КОМУ ---
@dp.message(GiftState.waiting_for_text)
async def process_text(message: Message, state: FSMContext):
    await state.update_data(gift_text=message.text)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🎁 Подарить себе", callback_data="to_self")
    builder.button(text="👤 Подарить другому", callback_data="to_other")
    
    await message.answer(
        "Шаг 2. Кому подарить этот подарок?",
        reply_markup=builder.as_markup()
    )

# --- 4. ОБРАБОТКА КНОПКИ "СЕБЕ" ---
@dp.callback_query(F.data == "to_self")
async def process_self(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    
    prices = [LabeledPrice(label=f"Подарок: {data['gift_name']}", amount=data['gift_price'])] 
    
    await callback.message.answer_invoice(
        title=f"Подарок от CR7",
        description=f"Вы дарите: {data['gift_name']}\nТекст: {data['gift_text']}\nКому: Себе",
        payload=f"gift_{data['gift_name']}",
        provider_token="", 
        currency="XTR", 
        prices=prices
    )
    await state.clear()

# --- 5. ОБРАБОТКА КНОПКИ "ДРУГОМУ" ---
@dp.callback_query(F.data == "to_other")
async def process_other(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("Напиши юзернейм человека, кому подарить (например, `@username`):", parse_mode="Markdown")
    await state.set_state(GiftState.waiting_for_username)

# --- 6. ПОЛУЧЕНИЕ ЮЗЕРНЕЙМА ДРУГА ---
@dp.message(GiftState.waiting_for_username)
async def process_username(message: Message, state: FSMContext):
    username = message.text
    data = await state.get_data()
    
    prices = [LabeledPrice(label=f"Подарок: {data['gift_name']}", amount=data['gift_price'])] 
    
    await message.answer_invoice(
        title=f"Подарок от CR7",
        description=f"Вы дарите: {data['gift_name']}\nТекст: {data['gift_text']}\nКому: {username}",
        payload=f"gift_{data['gift_name']}",
        provider_token="", 
        currency="XTR", 
        prices=prices
    )
    await state.clear()

# --- 7. ОПЛАТА ---
@dp.pre_checkout_query()
async def pre_checkout(pre_checkout_q: PreCheckoutQuery):
    await pre_checkout_q.answer(ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    await message.answer("✅ Оплата прошла успешно! Твой подарок с подписью отправлен.")
    
    await bot.send_message(
        chat_id=OWNER_ID,
        text=f"💰 Новая продажа!\nПользователь: {message.from_user.full_name} (@{message.from_user.username})\nОплачено: {message.successful_payment.total_amount} Stars"
    )

# --- ЗАПУСК ---
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())