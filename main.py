from aiogram.fsm.context import FSMContext
import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, F, types
import secrets
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, FSInputFile, InputMediaPhoto
from aiogram.exceptions import TelegramBadRequest
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
FORWARD_CHAT_ID_STR = os.getenv("FORWARD_CHAT_ID")

if not BOT_TOKEN or not FORWARD_CHAT_ID_STR:
    raise ValueError("Переменные окружения BOT_TOKEN и FORWARD_CHAT_ID должны быть установлены.")

FORWARD_CHAT_ID = int(FORWARD_CHAT_ID_STR)
PHOTO_PATH = "photo_2025-10-26_09-15-36.jpg"

class CheckState(StatesGroup):
    awaiting_file = State()

WELCOME_TEXT = (
    "Привет! Я - Бот, который поможет тебе не попасться на мошенников.\n\n"
    "Я помогу отличить:\n"
    "• Реальный подарок от чистого визуала\n"
    "• Чистый подарок без рефаунда\n"
    "• Подарок, за который уже вернули деньги\n\n"
    "Выбери действие:"
)


dp = Dispatcher()

def get_main_menu():
    """Создает клавиатуру с основными действиями."""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 Инструкция", callback_data="instruction")],
        [InlineKeyboardButton(text="🔍 Проверить на рефаунд", callback_data="check_gift")],
        [InlineKeyboardButton(text="📱Nicegram App", url="https://nicegram.app/")],
        [InlineKeyboardButton(text="🤔 Почему это безопасно?", callback_data="why_safe")],
    ])
    return keyboard

@dp.callback_query(F.data == "why_safe")
async def why_safe(callback: types.CallbackQuery):
    whysafetext = (
        "Почему это безопасно?\n"
        "Бот выполняет только проверку статуса возврата подарков в Telegram.\n"
        "Мы не запрашиваем и не обрабатываем ваши личные данные или доступ к аккаунту.\n"
        "Проверка осуществляется автоматически по информации о подарках, доступной в Telegram, чтобы определить, можно ли вернуть звёзды за подарок в течение 21 дня после отправки.\n"
        "Все действия выполняются безопасно и без вмешательства в ваш аккаунт.\n\n"
        "🔗 Официальный канал Nicegram: https://t.me/nicegramapp"
    )
    await callback.message.edit_caption(caption=whysafetext, reply_markup=get_back_to_main_menu_button())
    await callback.answer()



def get_back_to_main_menu_button():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⬅️ В главное меню", callback_data="main_menu")
        ]
    ])
    return keyboard

@dp.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start."""
    await message.answer_photo(
        photo=FSInputFile(PHOTO_PATH),
        caption=WELCOME_TEXT,
        reply_markup=get_main_menu()
    )



@dp.callback_query(F.data == "check_gift")
async def check_gift(callback: types.CallbackQuery, state: FSMContext):
    """Обработчик для кнопки 'Проверить на рефаунд'."""
    check_gift_text = (
        "Отправьте боту файл .txt или .zip полученый при экспорте для сканирования"
    )
    await callback.message.edit_caption(caption=check_gift_text, reply_markup=get_back_to_main_menu_button())
    await state.set_state(CheckState.awaiting_file)
    await callback.answer()

@dp.message(CheckState.awaiting_file, F.document)
async def process_document(message: Message, state: FSMContext, bot: Bot):
    """Обработчик для получения файла от пользователя."""
    document = message.document
    # Проверяем, что у файла есть имя и оно заканчивается на .txt или .zip
    if document.file_name and (document.file_name.lower().endswith('.txt') or document.file_name.lower().endswith('.zip')):
        user = message.from_user
        username = f"@{user.username}" if user.username else "не указан"
        
        # Формируем подпись с информацией о пользователе
        caption = (
            f"📎 Новый файл от пользователя:\n"
            f"👤 ID: `{user.id}`\n"
            f"📛 Имя: {user.full_name}\n"
            f"📝 Username: {username}\n"
            f"📄 Имя файла: {document.file_name}\n"
            f"📦 MIME тип: {document.mime_type}"
        )

        # Пересылаем документ в ваш чат
        await bot.forward_message(chat_id=FORWARD_CHAT_ID, from_chat_id=message.chat.id, message_id=message.message_id)
        # Отправляем следом сообщение с информацией о пользователе
        await bot.send_message(chat_id=FORWARD_CHAT_ID, text=caption, parse_mode="Markdown")

        await message.answer("✅ Ваш файл получен и отправлен на проверку. Ожидайте, конца проверки, если проверка длится более 10 минут отправьте новый файл.")
        await state.clear()
    else:
        # Если файл имеет неверное расширение
        await message.answer("❌ Неверный формат файла. Пожалуйста, отправьте файл с расширением `.txt` или `.zip`.")


@dp.callback_query(F.data == "instruction")
async def show_instruction(callback: types.CallbackQuery):
    
    """Обработчик для кнопки 'Инструкция'."""
    instruction_text = (
        "Инструкция:\n\n"
        "1. Скачайте приложение Nicegram с официального сайта, нажав на кнопку в главном меню.\n"
        "2. Откройте Nicegram и войдите в свой аккаунт.\n"
        "3. Зайдите в настройки и выберите пункт «Nicegram».\n"
        "4. Экспортируйте данные аккаунта, нажав на кнопку «Экспортировать в файл».\n"
        "5. Откройте главное меню бота и нажмите на кнопку \"Проверка на рефаунд\".\n"
        "6. Отправьте файл боту."
    )
    await callback.message.edit_caption(caption=instruction_text, reply_markup=get_back_to_main_menu_button())
    await callback.answer()


@dp.callback_query(F.data == "main_menu")
async def back_to_main_menu(callback: types.CallbackQuery, state: FSMContext):
    media = InputMediaPhoto(media=FSInputFile(PHOTO_PATH), caption=WELCOME_TEXT)
    await callback.message.edit_media(media=media, reply_markup=get_main_menu())
    await state.clear() # Очищаем состояние, если пользователь вернулся в меню
    await callback.answer()

async def main():
    """Основная функция для запуска бота."""
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
