import asyncio
import logging
import os
from dotenv import load_dotenv

load_dotenv()

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, LabeledPrice, PreCheckoutQuery, BusinessConnection
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN") 
OWNER_ID = 6564750882

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Глобальная переменная для хранения ID бизнес-подключения
BUSINESS_CONNECTION_ID = None

class GiftState(StatesGroup):
    waiting_for_text = State()       
    waiting_for_username = State()   

# --- ЛОВИМ ПОДКЛЮЧЕНИЕ К БИЗНЕС-АККАУНТУ ---
@dp.business_connection()
async def handle_business_connection(connection: BusinessConnection):
    global BUSINESS_CONNECTION_ID
    BUSINESS_CONNECTION_ID = connection.id
    print(f"✅ Бот подключен к бизнес-аккаунту! ID: {BUSINESS_CONNECTION_ID}")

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

# --- ВЫБОР ПОДАРКА (Автопоиск ID) ---
@dp.callback_query(F.data.startswith("gift_"))
async def select_gift(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    if callback.data == "gift_bear": price, name, target_emoji = 15, "Мишка", "🧸"
    elif callback.data == "gift_heart": price, name, target_emoji = 27, "Сердце", "❤️"
    elif callback.data == "gift_rose": price, name, target_emoji = 50, "Роза", "🌹"
    elif callback.data == "gift_ring": price, name, target_emoji = 130, "Кольцо", "💍"
    else: return

    await state.update_data(gift_name=name, gift_price=price, target_emoji=target_emoji)
    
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
    
    gifts_response = await bot.get_available_gifts()
    real_gift_id = next((g.id for g in gifts_response.gifts if g.sticker.emoji == data['target_emoji']), None)
    
    prices = [LabeledPrice(label=f"Подарок: {data['gift_name']}", amount=data['gift_price'])] 
    
    await callback.message.answer_invoice(
        title=f"Подарок от CR7",
        description=f"Вы дарите: {data['gift_name']}\nТекст: {data['gift_text']}\nКому: Себе",
        payload=f"gift_{real_gift_id}_{callback.from_user.id}",
        provider_token="", 
        currency="XTR", 
        prices=prices
    )

# --- ДРУГОМУ (по юзернейму) ---
@dp.callback_query(F.data == "to_other")
async def process_other(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("Напиши **@юзернейм** человека, кому подарить (например, `@username`):", parse_mode="Markdown")
    await state.set_state(GiftState.waiting_for_username)

@dp.message(GiftState.waiting_for_username)
async def process_username(message: Message, state: FSMContext):
    username = message.text.strip()
    data = await state.get_data()
    
    # Временное решение: просим ввести цифровой ID, если бизнес-подключение не сработает
    await message.answer("⏳ Ищем получателя...")
    
    # Для теста мы будем использовать ID того, кто оплачивает, если не найдем юзернейм
    # (В реальности тут нужен Telethon, но мы его убрали для простоты)
    
    await message.answer("⚠️ Пока что функция подарка другому человеку в разработке. Пожалуйста, выбери 'Подарить себе' для теста.")

# --- ОПЛАТА ---
@dp.pre_checkout_query()
async def pre_checkout(pre_checkout_q: PreCheckoutQuery):
    await pre_checkout_q.answer(ok=True)

# --- УСПЕШНАЯ ОПЛАТА И ОТПРАВКА С БИЗНЕС-АККАУНТА ---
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
        
        if not BUSINESS_CONNECTION_ID:
            await status_msg.edit_text("❌ Ошибка: бот не подключен к бизнес-аккаунту. Включите Secretary Mode в BotFather и подключите бота в настройках Telegram Business.")
            return
            
        try:
            # Передаем business_connection_id, чтобы списать звезды с аккаунта
            await bot.send_gift(
                user_id=recipient_id,
                gift_id=gift_id,
                text=gift_text,
                business_connection_id=BUSINESS_CONNECTION_ID 
            )
            await status_msg.edit_text("✅ Подарок успешно отправлен! Проверьте профиль.")
        except Exception as e:
            error_text = str(e)
            if "BOT_ACCESS_FORBIDDEN" in error_text or "temporary" in error_text.lower():
                 await status_msg.edit_text("❌ Ошибка: Telegram временно запретил бизнес-ботам отправлять подарки. Попробуйте позже.")
            else:
                 await status_msg.edit_text(f"❌ Ошибка при отправке: {e}")
            await bot.send_message(OWNER_ID, f"Ошибка sendGift: {e}\nЮзер: {message.from_user.id}")
    else:
        await status_msg.edit_text("✅ Оплата прошла, но произошла ошибка с данными.")
    
    await state.clear()

async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())