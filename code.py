import asyncio
import html
import logging
import os
import random
import sys
from datetime import datetime, timezone
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandObject
from aiogram.types import FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)

ADMIN_IDS = [5658244950, 6564750882]
BOT_TOKEN = "9039602119:AAHp7GbSCO7Wxs17eJjoSbltS6qFnZ0Svsw"
REF_LINK = "https://t.me/giftfreero_bot?start=sDgQw4ZSxL0JZE"

win_chance = 0.0
is_bot_enabled = True
processed_media_groups = set()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

def get_admin_keyboard():
    builder = InlineKeyboardBuilder()
    if is_bot_enabled:
        builder.add(types.InlineKeyboardButton(text="🔴 Выключить бота", callback_data="bot_disable"))
    else:
        builder.add(types.InlineKeyboardButton(text="🟢 Включить бота", callback_data="bot_enable"))
    return builder.as_markup()

def find_photo_by_prefix(prefixes: tuple) -> str | None:
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        valid_extensions = ('.jpg', '.jpeg', '.png', '.webp')
        for f in os.listdir(base_dir):
            if os.path.isfile(os.path.join(base_dir, f)) and f.lower().endswith(valid_extensions):
                if f.lower().startswith(prefixes):
                    return os.path.join(base_dir, f)
        return None
    except Exception:
        return None

@dp.message(Command("start", "admin"))
async def admin_menu(message: types.Message):
    if message.from_user and message.from_user.id in ADMIN_IDS:
        status_text = "🟢 **РАБОТАЕТ**" if is_bot_enabled else "🔴 **ВЫКЛЮЧЕН (Спит)**"
        await message.answer(
            f"⚙️ **Настройки бота**\n\n"
            f"Статус системы: {status_text}\n"
            f"Текущий шанс выпадения подарка: **{win_chance:.2f}%**\n\n"
            f"✍️ *Чтобы изменить шанс вручную, напиши команду словом:*\n"
            f"`/setchance [число]`\n_(например: /setchance 15.5 или /setchance 100)_",
            reply_markup=get_admin_keyboard(),
            parse_mode="Markdown",
        )

@dp.message(Command("setchance"))
async def set_chance_manually(message: types.Message, command: CommandObject):
    global win_chance
    if not message.from_user or message.from_user.id not in ADMIN_IDS:
        return
    if not command.args:
        await message.answer("❌ **Ошибка!** Напиши число после команды.\nПример: `/setchance 25`", parse_mode="Markdown")
        return
    try:
        new_chance = float(command.args.replace(",", "."))
        if 0.0 <= new_chance <= 100.0:
            win_chance = round(new_chance, 2)
            logging.info(f"⚙️ Админ {message.from_user.id} вручную установил шанс: {win_chance}%")
            await message.answer(f"✅ **Успешно!** Новый шанс выпадения подарков установлен: **{win_chance}%**", parse_mode="Markdown")
        else:
            await message.answer("❌ **Ошибка!** Шанс должен быть в диапазоне от **0** до **100** процентов.", parse_mode="Markdown")
    except ValueError:
        await message.answer("❌ **Ошибка!** Введи правильное число.\nПример: `/setchance 5.5`", parse_mode="Markdown")

@dp.callback_query(F.data.startswith("bot_"))
async def process_bot_toggle(callback: types.CallbackQuery):
    global is_bot_enabled
    if callback.from_user.id not in ADMIN_IDS:
        return
    action = callback.data.replace("bot_", "")
    if action == "disable":
        is_bot_enabled = False
        logging.info(f"🔴 Админ {callback.from_user.id} приостановил бота.")
        await callback.answer("Бот переведен в спящий режим 💤", show_alert=True)
    elif action == "enable":
        is_bot_enabled = True
        logging.info(f"🟢 Админ {callback.from_user.id} запустил бота.")
        await callback.answer("Бот успешно запущен в чатах! 🔥", show_alert=True)
    status_text = "🟢 **РАБОТАЕТ**" if is_bot_enabled else "🔴 **ВЫКЛЮЧЕН (Спит)**"
    await callback.message.edit_text(
        f"⚙️ **Настройки бота**\n\n"
        f"Статус системы: {status_text}\n"
        f"Текущий шанс выпадения подарка: **{win_chance:.2f}%**\n\n"
        f"✍️ *Чтобы изменить шанс вручную, напиши команду в ЛС словом:*\n"
        f"`/setchance [число]`",
        reply_markup=get_admin_keyboard(),
        parse_mode="Markdown",
    )

@dp.message(F.chat.type.in_({"group", "supergroup"}), F.is_automatic_forward)
async def reply_to_channel_post(message: types.Message):
    if not is_bot_enabled:
        return
        
    if (datetime.now(timezone.utc) - message.date).total_seconds() > 60:
        return

    if message.media_group_id:
        if message.media_group_id in processed_media_groups:
            return
        processed_media_groups.add(message.media_group_id)
        if len(processed_media_groups) > 100:
            processed_media_groups.clear()

    e_pickaxe = '<tg-emoji emoji-id="5879732515085750674">⛏</tg-emoji>'
    e_gift = '<tg-emoji emoji-id="5258247264136082007">🎁</tg-emoji>'
    e_alert = '<tg-emoji emoji-id="5395695537687123235">🚨</tg-emoji>'
    e_flower = '<tg-emoji emoji-id="5363948445105148699">🌸</tg-emoji>'

    post_comment_text = (
        f"{e_pickaxe}Обшайся в чате и получай шанс выбить подарок !\n\n"
        f"{e_gift}Каждое сообщение даёт шанс получить обычного или удалённого мишку от @viducar\n\n"
        f'{e_alert}<a href="{REF_LINK}">Получай звезды бесплатно</a>\n\n'
        f"{e_flower}Владелец @viducar"
    )

    try:
        photo_path = find_photo_by_prefix(("post", "banner"))
        if photo_path:
            await message.reply_photo(photo=FSInputFile(photo_path), caption=post_comment_text, parse_mode="HTML")
        else:
            await message.reply(post_comment_text, parse_mode="HTML")
        logging.info(f"📢 Бот оставил комментарий под постом в чате {message.chat.id}")
    except Exception as e:
        logging.error(f"Ошибка при отправке комментария под постом: {e}")

@dp.message(F.chat.type.in_({"group", "supergroup"}), F.text)
async def check_messages(message: types.Message):
    if not is_bot_enabled or not message.from_user or message.text.startswith("/"):
        return
    if (datetime.now(timezone.utc) - message.date).total_seconds() > 60:
        return
    user_id = message.from_user.id
    try:
        chat_info = await bot.get_chat(message.chat.id)
        paid_cost = getattr(chat_info, "paid_message_star_count", None) or 0
        paid_by_msg = getattr(message, "paid_star_count", None) or 0
        if paid_cost > 0 or paid_by_msg > 0:
            member = await bot.get_chat_member(message.chat.id, user_id)
            if member.status in ("administrator", "creator"):
                return
    except Exception as e:
        logging.error(f"Ошибка проверки платных сообщений: {e}")
    user_name = message.from_user.username or "без_ника"
    full_name = html.escape(message.from_user.full_name)
    safe_text = html.escape(message.text)
    text_snippet = (message.text[:30] + "...") if len(message.text) > 30 else message.text
    dice = random.uniform(0.0, 100.0)
    logging.info(f"💬 ТЕКСТ: {message.from_user.full_name} (@{user_name}) [ID: {user_id}]: '{text_snippet}' | Ролл удачи: {dice:.2f} (надо <= {win_chance}%)")
    if win_chance > 0 and dice <= win_chance:
        if message.from_user.username:
            user_mention = f"@{message.from_user.username}"
            admin_player_info = f"{full_name} (@{message.from_user.username})"
        else:
            user_mention = html.escape(message.from_user.first_name)
            admin_player_info = f'<a href="tg://user?id={user_id}">{full_name}</a>'

        e_party = '<tg-emoji emoji-id="5461151367559141950">🎉</tg-emoji>'
        e_gift = '<tg-emoji emoji-id="5258247264136082007">🎁</tg-emoji>'
        e_bear = '<tg-emoji emoji-id="5465591238461773272">🧸</tg-emoji>'
        e_check = '<tg-emoji emoji-id="5451628170933451322">✅</tg-emoji>'
        e_alert = '<tg-emoji emoji-id="5395695537687123235">🚨</tg-emoji>'
        e_star = '<tg-emoji emoji-id="5397782960512444700">⭐</tg-emoji>'

        winning_text = (
            f"{e_party} <b>ПОЗДРАВЛЯЕМ {user_mention}!</b>\n\n"
            f"{e_gift} Ты выиграл Мишка {e_bear} от @viducar\n"
            f"{e_check} Подарок будет отправлен вручную втечении дня.\n\n"
            f"{e_alert} Пишите сообщения в чате, и получайте возможность так же лутать подарки.\n\n"
            f'{e_star} Получай звезды бесплатно <a href="{REF_LINK}">тут</a>'
        )
        admin_report = (
            f"🚨 <b>НОВЫЙ ПОБЕДИТЕЛЬ В ЧАТЕ!</b>\n\n"
            f"👤 <b>Игрок:</b> {admin_player_info}\n"
            f"🆔 <b>ID пользователя:</b> <code>{user_id}</code>\n"
            f"💬 <b>Текст сообщения:</b> <i>\"{safe_text}\"</i>\n"
            f"🎲 <b>Удача:</b> выпало {dice:.2f}% при шансе {win_chance}%"
        )
        try:
            photo_path = find_photo_by_prefix(("gift", "prize"))
            if photo_path:
                await message.reply_photo(photo=FSInputFile(photo_path), caption=winning_text, parse_mode="HTML")
            else:
                await message.reply(winning_text, parse_mode="HTML")
            logging.info(f"🏆 [🎉 ВЫИГРЫШ МИШКИ!] Юзер {message.from_user.full_name} успешно выбил приз! Отправляю отчеты админам...")
            for admin_id in ADMIN_IDS:
                try:
                    await bot.send_message(chat_id=admin_id, text=admin_report, parse_mode="HTML")
                except Exception as send_err:
                    logging.error(f"Не удалось отправить отчет админу {admin_id}: {send_err}")
        except Exception as e:
            logging.error(f"Ошибка при обработке выигрыша: {e}")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Бот по мишкам успешно запущен! Старая очередь полностью удалена, логирование активно.")
    await dp.start_polling(bot, drop_pending_updates=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except RuntimeError:
        loop = asyncio.get_event_loop()
        loop.run_until_complete(main())