import os
import re
import logging
from contextlib import asynccontextmanager
from urllib.parse import quote_plus

import phonenumbers
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, Update
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tiffany")

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")

if not BOT_TOKEN:
    raise RuntimeError("Missing BOT_TOKEN")
if not WEBHOOK_SECRET or len(WEBHOOK_SECRET) < 16:
    raise RuntimeError("WEBHOOK_SECRET must be at least 16 characters")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

PLATFORMS = [
    ("GitHub", "https://github.com/{u}"),
    ("Reddit", "https://www.reddit.com/user/{u}/"),
    ("YouTube", "https://www.youtube.com/@{u}"),
    ("TikTok", "https://www.tiktok.com/@{u}"),
    ("Instagram", "https://www.instagram.com/{u}/"),
    ("X", "https://x.com/{u}"),
    ("Pinterest", "https://www.pinterest.com/{u}/"),
]

def clean_username(raw):
    value = raw.strip().lstrip("@")
    return value if re.fullmatch(r"[A-Za-z0-9._]{1,30}", value) else None

def username_report(raw):
    u = clean_username(raw)
    if not u:
        return "Некорректный username. Используй латинские буквы, цифры, точку или подчёркивание."
    lines = [
        f"ОТЧЁТ ПО USERNAME: @{u}",
        "",
        "Ссылки ниже — возможные публичные профили. Они не подтверждают существование аккаунта или личность владельца.",
        "",
        "ВОЗМОЖНЫЕ ПУБЛИЧНЫЕ ПРОФИЛИ:"
    ]
    lines.extend(f"{name}: {url.format(u=u)}" for name, url in PLATFORMS)
    quoted = quote_plus(f'"@{u}"')
    lines += [
        "",
        "ПОИСК ОТКРЫТЫХ УПОМИНАНИЙ:",
        f"Google: https://www.google.com/search?q={quoted}",
        f"Bing: https://www.bing.com/search?q={quoted}",
        "",
        "Проверяй совпадения вручную. Совпадение username не доказывает, что профили принадлежат одному человеку."
    ]
    return "\n".join(lines)

def phone_report(raw):
    try:
        number = phonenumbers.parse(raw.strip(), None)
    except phonenumbers.NumberParseException:
        return "Не удалось распознать номер. Используй международный формат, например +79991234567."
    if not phonenumbers.is_possible_number(number):
        return "Номер имеет неподходящий формат."
    region = phonenumbers.region_code_for_number(number) or "Не определён"
    kind = {
        phonenumbers.PhoneNumberType.MOBILE: "мобильный",
        phonenumbers.PhoneNumberType.FIXED_LINE: "стационарный",
        phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "стационарный или мобильный",
        phonenumbers.PhoneNumberType.VOIP: "VoIP",
        phonenumbers.PhoneNumberType.TOLL_FREE: "бесплатный сервисный",
    }.get(phonenumbers.number_type(number), "не определён")
    valid = "да" if phonenumbers.is_valid_number(number) else "нет"
    return (
        "СПРАВОЧНЫЙ ОТЧЁТ ПО НОМЕРУ\n\n"
        f"Нормализованный формат: {phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)}\n"
        f"Страна/регион по коду: {region}\nТип номера: {kind}\n"
        f"Соответствует плану нумерации: {valid}\n\n"
        "Это не устанавливает владельца, адрес, город проживания или аккаунты человека."
    )

@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "TIFFANY OSINT — инструмент для проверки публичных профилей и справочных данных.\n\n"
        "/user username — ссылки на возможные публичные профили\n"
        "/phone +79991234567 — справочная информация о формате номера\n"
        "/help — помощь\n\n"
        "Бот не получает закрытые данные, не использует утечки и не раскрывает частные адреса."
    )

@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "Примеры:\n/user my_username\n/phone +79991234567\n\n"
        "Профили нужно проверять вручную: совпадение имени не подтверждает личность."
    )

@router.message(Command("user"))
async def user_cmd(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Формат: /user username")
        return
    await message.answer(username_report(parts[1]), disable_web_page_preview=True)

@router.message(Command("phone"))
async def phone_cmd(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Формат: /phone +79991234567")
        return
    await message.answer(phone_report(parts[1]))

@router.message()
async def fallback(message: Message):
    await message.answer("Используй /help, чтобы посмотреть команды.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    if RENDER_EXTERNAL_URL:
        await bot.set_webhook(
            f"{RENDER_EXTERNAL_URL.rstrip('/')}/telegram/webhook",
            secret_token=WEBHOOK_SECRET,
            allowed_updates=dp.resolve_used_update_types(),
        )
        logger.info("Telegram webhook configured")
    else:
        logger.warning("RENDER_EXTERNAL_URL missing; webhook not configured")
    yield
    await bot.session.close()

app = FastAPI(title="Tiffany OSINT", lifespan=lifespan)

@app.get("/")
async def health():
    return {"status": "ok", "service": "tiffany-osint"}

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    if x_telegram_bot_api_secret_token != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid webhook secret")
    try:
        payload = await request.json()
        update = Update.model_validate(payload, context={"bot": bot})
        await dp.feed_update(bot, update)
    except Exception:
        logger.exception("Could not process Telegram update")
        raise HTTPException(status_code=400, detail="Invalid update")
    return JSONResponse({"ok": True})
