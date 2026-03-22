import TOKEN
import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
from aiogram.client.default import DefaultBotProperties

# Налаштування логування (обов'язково для відлову помилок)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Краще винести в окремий конфіг
BOT_TOKEN = TOKEN.TOKEN
ADMIN_IDS = TOKEN.ADMIN_ID  # Замініть на реальний ID
GROUP_ID = TOKEN.GROUP_ID  # Замініть на реальний ID

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()



def get_admin_markup():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Опублікувати", callback_data="post_approve"),
        InlineKeyboardButton(text="❌ Ігнорувати", callback_data="post_ignore")
    )
    return builder.as_markup()


@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(TOKEN.Hello_text)

@dp.message(Command("stop"))
async def cmd_stop(message: Message, state: FSMContext):    
    await state.clear()
    await message.answer(
        "⏸ Дані сесії очищено. Щоб почати знову — /start",
        reply_markup=types.ReplyKeyboardRemove()
    )

@dp.message()
async def handle_message(message: Message):
    # Отримуємо дані користувача безпосередньо з message
    user = message.from_user
    
    if not message.text:
        await message.answer("🤖 Будь ласка, надішліть текст або посилання.")
        return
    
    #if message.from_user.id == ADMIN_ID:
    #   await message.answer("Ви адмін, ваші повідомлення не пересилаються.")
    #    return
        
    
    # Формуємо посилання на користувача
    if user.username:
        user_link = f"<a href='https://t.me/{user.username}'>@{user.username}</a>"
    else:
        user_link = f"<a href='tg://user?id={user.id}'>{user.full_name}</a>"
    bot_link = f"<a href='https://t.me/{TOKEN.BOT_USERNAME}'>@{TOKEN.BOT_USERNAME}</a>"
    admin_text = (
        f"🔔 <b>НОВИЙ ЗАПИТ!</b>\n\n"
        f"👤 Користувач: {user_link}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"📝 Текст: {message.text}"
    )
    
    #new_future_post = (f'Ви маєте повідомлення, то пишіть мені {bot_link}')

    try:
        # Розсилаємо повідомлення ВСІМ адмінам зі списку
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(admin_id, admin_text, reply_markup=get_admin_markup())
            except Exception as e:
                logger.error(f"Не вдалося надіслати адміну {admin_id}: {e}")
        
        #await bot.send_message(GROUP_ID, new_future_post)
        #await message.reply("✅ Ваше повідомлення отримано.")
        await message.answer("✅ Ваше повідомлення отримано.")
    except Exception as e:
        logger.error(f"Загальна помилка: {e}")
        
        # Відправка адміну та в групу
        await bot.send_message(GROUP_ID, new_future_post)
        
        # Підтвердження користувачу
        #await message.reply("✅ Повідомлення прийнято! Ми розглянемо його найближчим часом.")
        await message.answer("✅ Повідомлення прийнято! Ми розглянемо його найближчим часом.")
    except Exception as e:
        logger.error(f"Помилка відправки: {e}")
        await message.answer("Вибачте, сталася помилка при обробці запиту.")


@dp.callback_query(F.data.startswith("post_"))
async def process_admin_decision(callback: types.CallbackQuery):
    # Отримуємо текст самого повідомлення, де були кнопки
    # (Ми беремо текст з цитати <blockquote>, якщо вона там є)
    original_text = callback.message.text
    
    if callback.data == "post_approve":
        # Логіка публікації: надсилаємо чистий текст у групу
        # Можна витягнути саме текст повідомлення користувача
        text_to_publish = original_text.split("Текст:")[1].strip() if "Текст:" in original_text else original_text
        
        await bot.send_message(GROUP_ID, f"📢 <b>Опубліковано:</b>\n\n{text_to_publish}")
        await callback.message.edit_text(f"{original_text}\n\n✅ <b>ОПУБЛІКОВАНО</b>", reply_markup=None)
        await callback.answer("Опубліковано!")
        
    elif callback.data == "post_ignore":
        # Просто прибираємо кнопки і пишемо, що проігноровано
        await callback.message.edit_text(f"{original_text}\n\n💤 <b>ПРОІГНОРОВАНО</b>", reply_markup=None)
        await callback.answer("Проігноровано")




async def main():
    # Видаляємо старі оновлення, щоб бот не відповідав на все підряд після запуску
    await bot.delete_webhook(drop_pending_updates=False)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот вимкнений")