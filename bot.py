import os
import logging
from contextlib import asynccontextmanager

import phonenumbers
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, Update
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")

if not BOT_TOKEN:
    raise RuntimeError("Set the BOT_TOKEN environment variable.")
if not WEBHOOK_SECRET or len(WEBHOOK_SECRET) < 16:
    raise RuntimeError("Set WEBHOOK_SECRET to a random value of at least 16 characters.")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)


@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я бот для проверки открытых справочных данных.\n\n"
        "Команды:\n"
        "/tg username — ссылка на публичный Telegram-профиль\n"
        "/phone +79991234567 — общая информация о формате номера\n\n"
        "Я не ищу владельцев номеров, скрытые данные или личные адреса."
    )


@router.message(Command("tg"))
async def telegram_profile(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Формат: /tg username")
        return

    username = parts[1].strip().lstrip("@")
    if not username.replace("_", "").isalnum() or len(username) < 5 or len(username) > 32:
        await message.answer("Похоже, username указан неверно. Проверь написание.")
        return

    await message.answer(
        f"Публичная ссылка: https://t.me/{username}\n"
        "Ссылка не подтверждает личность владельца аккаунта."
    )


@router.message(Command("phone"))
async def phone_info(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Формат: /phone +79991234567")
        return

    raw_number = parts[1].strip()
    try:
        number = phonenumbers.parse(raw_number, None)
    except phonenumbers.NumberParseException:
        await message.answer("Не удалось распознать формат. Используй международный формат, например +79991234567.")
        return

    if not phonenumbers.is_possible_number(number):
        await message.answer("Номер имеет неподходящий формат.")
        return

    region = phonenumbers.region_code_for_number(number) or "Не определён"
    number_type = phonenumbers.number_type(number)
    type_names = {
        phonenumbers.PhoneNumberType.MOBILE: "мобильный",
        phonenumbers.PhoneNumberType.FIXED_LINE: "стационарный",
        phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "стационарный или мобильный",
        phonenumbers.PhoneNumberType.VOIP: "VoIP",
        phonenumbers.PhoneNumberType.TOLL_FREE: "бесплатный сервисный",
    }
    kind = type_names.get(number_type, "не определён")
    valid = "да" if phonenumbers.is_valid_number(number) else "нет"

    await message.answer(
        f"Общая информация о номере:\n"
        f"Страна/регион: {region}\n"
        f"Тип номера: {kind}\n"
        f"Формат корректен: {valid}\n\n"
        "Это справочная проверка формата, а не поиск владельца. "
        "Оператор и личность абонента не определяются."
    )


@router.message()
async def fallback(message: Message):
    await message.answer("Используй /start, чтобы посмотреть доступные команды.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if RENDER_EXTERNAL_URL:
        webhook_url = f"{RENDER_EXTERNAL_URL.rstrip('/')}/telegram/webhook"
        await bot.set_webhook(
            webhook_url,
            secret_token=WEBHOOK_SECRET,
            allowed_updates=dp.resolve_used_update_types(),
        )
        logger.info("Webhook configured.")
    else:
        logger.warning("RENDER_EXTERNAL_URL is missing; webhook was not configured.")
    yield
    await bot.session.close()


app = FastAPI(title="Telegram Public Info Bot", lifespan=lifespan)


@app.get("/")
async def health():
    return {"status": "ok", "service": "telegram-bot"}


@app.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    if x_telegram_bot_api_secret_token != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid webhook secret")

    try:
        data = await request.json()
        update = Update.model_validate(data, context={"bot": bot})
        await dp.feed_update(bot, update)
    except Exception:
        logger.exception("Failed to process Telegram update")
        raise HTTPException(status_code=400, detail="Invalid update")

    return JSONResponse({"ok": True})
