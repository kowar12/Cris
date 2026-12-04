import asyncio
import logging
import os
from dotenv import load_dotenv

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

class GiftState(StatesGroup):
    waiting_for_text = State()       
    waiting_for_username = State()   

# --- КОМАНДА ДЛЯ ПРОСМОТРА ID (оставил для инфы) ---
@dp.message(Command("gifts"))
async def cmd_gifts(message: Message):
    try:
        gifts = await bot.get_available_gifts()
        text = "Доступные подарки:\n"
        for gift in gifts.gifts:
            text += f"ID: `{gift.id}` | {gift.sticker.emoji} | Цена: {gift.star_count}⭐\n"
        await message.answer(text, parse_mode="Markdown")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")

# --- СТАРТ ---
@dp.message(Command("start"))
async def cmd_start(message: Message):
    builder = InlineKeyboardBuilder()
    builder.button(text="🧸 Мишка (15 ⭐)", callback_data="gift_bear")
    builder.button(text="❤️ Сердце (27 ⭐)", callback_data="gift_heart")
    builder.button(text="🌹 Роза (50 ⭐)", callback_data="gift_rose")
    builder.button(text="💍 Кольцо (130 ⭐)", callback_data="gift_ring")
    builder.adjust(1) 
    
    text = (
        "Привет! Это бот-развлекалка.\n"
        "Здесь ты можешь заказать **подарки от Криштиану Роналду**! ⚽️\n\n"
        "⚠️ *Внимание: этот бот не имеет никакого отношения к реальному Криштиану Роналду. Это шутка.*\n\n"
        "Выбери подарок:"
    )
    await message.answer(text=text, parse_mode="Markdown", reply_markup=builder.as_markup())

# --- ВЫБОР ПОДАРКА С АВТОПОИСКОМ ID ---
@dp.callback_query(F.data.startswith("gift_"))
async def select_gift(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    # 1. Определяем, что выбрал юзер (эмодзи и цену)
    if callback.data == "gift_bear": 
        price, name, target_emoji = 15, "Мишка", "🧸"
    elif callback.data == "gift_heart": 
        price, name, target_emoji = 27, "Сердце", "❤️"
    elif callback.data == "gift_rose": 
        price, name, target_emoji = 50, "Роза", "🌹"
    elif callback.data == "gift_ring": 
        price, name, target_emoji = 130, "Кольцо", "💍"
    else: 
        return

    # 2. Запрашиваем актуальный список подарков у Telegram
    try:
        gifts_response = await bot.get_available_gifts()
    except Exception as e:
        await callback.message.answer(f"Ошибка при получении подарков: {e}")
        return

    # 3. Ищем нужный ID по эмодзи
    real_gift_id = None
    for gift in gifts_response.gifts:
        if gift.sticker.emoji == target_emoji:
            real_gift_id = gift.id
            break

    if not real_gift_id:
        await callback.message.answer(f"Ошибка: подарок с эмодзи {target_emoji} не найден в магазине Telegram.")
        return

    # 4. Сохраняем реальный ID и идем дальше
    await state.update_data(gift_name=name, gift_price=price, gift_id=real_gift_id)
    
    await callback.message.answer(
        f"Ты выбрал: *{name}* за {price} ⭐.\n\nШаг 1. Напиши текст открытки:", 
        parse_mode="Markdown"
    )
    await state.set_state(GiftState.waiting_for_text)

# --- ТЕКСТ И ВЫБОР КОМУ ---
@dp.message(GiftState.waiting_for_text)
async def process_text(message: Message, state: FSMContext):
    await state.update_data(gift_text=message.text)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🎁 Подарить себе", callback_data="to_self")
    builder.button(text="👤 Подарить другому", callback_data="to_other")
    
    await message.answer("Шаг 2. Кому подарить?", reply_markup=builder.as_markup())

# --- СЕБЕ ---
@dp.callback_query(F.data == "to_self")
async def process_self(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    
    prices = [LabeledPrice(label=f"Подарок: {data['gift_name']}", amount=data['gift_price'])] 
    
    await callback.message.answer_invoice(
        title=f"Подарок от CR7",
        description=f"Вы дарите: {data['gift_name']}\nТекст: {data['gift_text']}\nКому: Себе",
        payload=f"gift_{data['gift_id']}_{callback.from_user.id}",
        provider_token="", 
        currency="XTR", 
        prices=prices
    )

# --- ДРУГОМУ ---
@dp.callback_query(F.data == "to_other")
async def process_other(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("Напиши **цифровой ID** человека (не юзернейм, а число):", parse_mode="Markdown")
    await state.set_state(GiftState.waiting_for_username)

@dp.message(GiftState.waiting_for_username)
async def process_username(message: Message, state: FSMContext):
    try:
        recipient_id = int(message.text.strip())
    except ValueError:
        await message.answer("Ошибка! Нужно ввести именно цифры (ID). Попробуй еще раз.")
        return

    data = await state.get_data()
    prices = [LabeledPrice(label=f"Подарок: {data['gift_name']}", amount=data['gift_price'])] 
    
    await message.answer_invoice(
        title=f"Подарок от CR7",
        description=f"Вы дарите: {data['gift_name']}\nТекст: {data['gift_text']}\nКому: ID {recipient_id}",
        payload=f"gift_{data['gift_id']}_{recipient_id}",
        provider_token="", 
        currency="XTR", 
        prices=prices
    )

# --- ОПЛАТА ---
@dp.pre_checkout_query()
async def pre_checkout(pre_checkout_q: PreCheckoutQuery):
    await pre_checkout_q.answer(ok=True)

# --- РЕАЛЬНЫЙ ТЕСТ ОПЛАТЫ И ОТПРАВКИ ---
@dp.message(F.successful_payment)
async def successful_payment(message: Message, state: FSMContext):
    status_msg = await message.answer("⏳ Ожидайте, скоро отправим вам подарок...")
    
    payload = message.successful_payment.invoice_payload
    parts = payload.split("_")
    
    if len(parts) == 3 and parts[0] == "gift":
        gift_id = parts[1]
        recipient_id = int(parts[2])
        
        data = await state.get_data()
        gift_text = data.get('gift_text', 'Подарок от CR7')
        
        try:
            await bot.send_gift(
                user_id=recipient_id,
                gift_id=gift_id,
                text=gift_text
            )
            await status_msg.edit_text("✅ Подарок успешно отправлен! Проверьте профиль.")
        except Exception as e:
            await status_msg.edit_text(f"❌ Ошибка при отправке подарка: {e}")
            await bot.send_message(OWNER_ID, f"Ошибка sendGift: {e}\nЮзер: {message.from_user.id}")
    else:
        await status_msg.edit_text("✅ Оплата прошла, но произошла ошибка с данными (payload).")
    
    await state.clear()

async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())