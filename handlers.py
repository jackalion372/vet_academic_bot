import logging
import io
from aiogram import Router, F, Bot
from aiogram.types import Message, BufferedInputFile
from aiogram.enums import ChatAction
from aiogram.filters import CommandStart, Command

from config import ADMIN_CHAT_ID
from database import (
    ensure_session, is_user_banned, reset_session_key,
    ban_user, log_message, get_today_report, get_all_users_report,
    get_active_chats_for_broadcast
)
from services.pdf_service import extract_text_from_pdf_bytes
from services.voice_service import transcribe_voice_bytes
from services.ai_service import generate_ai_response

logger = logging.getLogger(__name__)
router = Router()

# Middleware / Ban Check Helper
async def check_ban_status(message: Message) -> bool:
    chat_id = str(message.chat.id)
    await ensure_session(chat_id)
    if await is_user_banned(chat_id):
        await message.answer("⛔ Siz bu botdan bloklangansiz. Murojaat uchun admin bilan bog'laning.")
        return True
    return False

# --- COMMAND HANDLERS ---

@router.message(CommandStart())
async def cmd_start(message: Message):
    if await check_ban_status(message): return
    
    start_text = (
        "👋 *Salom! Men ChatGPT botman.*\n\n"
        "Men quyidagilarni qila olaman:\n"
        "💬 Har qanday savolga javob beraman\n"
        "🎤 Ovozli xabarlarni tinglab, matnga aylantiram\n"
        "🖼 Rasmlarni ko'rib, tahlil qilaman\n"
        "📄 PDF fayllarni o'qib, javob beraman\n"
        "🌐 Internetdan qidirib, ma'lumot topaman\n"
        "🧠 Suhbat tarixini eslab qolaman\n\n"
        "📝 *Buyruqlar:*\n"
        "/start — Botni ishga tushirish\n"
        "/help — Yordam\n"
        "/reset — Suhbatni tozalash va yangidan boshlash\n\n"
        "Boshlaylik! Nima haqida gaplashamiz? 🚀"
    )
    await message.answer(start_text, parse_mode="Markdown")

@router.message(Command("help"))
async def cmd_help(message: Message):
    if await check_ban_status(message): return
    
    help_text = (
        "ℹ️ *Yordam*\n\n"
        "🤖 Bu bot ChatGPT (GPT-5.5) yordamida ishlaydi.\n\n"
        "*Nima yuborishingiz mumkin:*\n"
        "💬 Har qanday matnli savol\n"
        "🎤 Ovozli xabar — avtomatik tarjimon qilinadi\n"
        "🖼 Rasm — GPT-5.5 ko'rib tahlil qiladi\n"
        "📄 PDF hujjat — matn o'qilib javob beriladi\n"
        "🌐 \"Internet\" yozing — AI qidiradi\n\n"
        "*Buyruqlar:*\n"
        "/start — Salomlashish\n"
        "/help — Ushbu yordam\n"
        "/reset — Suhbat tarixini tozalash\n\n"
        "*Eslatma:* Bot har bir foydalanuvchi bilan alohida suhbat tarixini saqlaydi."
    )
    await message.answer(help_text, parse_mode="Markdown")

@router.message(Command("reset"))
async def cmd_reset(message: Message):
    if await check_ban_status(message): return
    
    chat_id = str(message.chat.id)
    await reset_session_key(chat_id)
    
    reset_text = (
        "🔄 *Suhbat tarixi tozalandi!*\n\n"
        "Yangi suhbat boshlaylik. Nima haqida gaplashamiz? 😊"
    )
    await message.answer(reset_text, parse_mode="Markdown")

# --- ADMIN COMMAND HANDLERS ---

@router.message(Command("report"))
async def cmd_report(message: Message):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    
    if chat_id != str(ADMIN_CHAT_ID):
        await message.answer("❌ Bu buyruq faqat admin uchun.")
        return
        
    report = await get_today_report()
    await message.answer(report, parse_mode="Markdown")

@router.message(Command("users"))
async def cmd_users(message: Message):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    
    if chat_id != str(ADMIN_CHAT_ID):
        await message.answer("❌ Bu buyruq faqat admin uchun.")
        return
        
    report = await get_all_users_report()
    await message.answer(report, parse_mode="Markdown")

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, bot: Bot):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    
    if chat_id != str(ADMIN_CHAT_ID):
        await message.answer("❌ Bu buyruq faqat admin uchun.")
        return
        
    parts = message.text.split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("⚠️ Iltimos, xabar matnini yozing. Masalan: `/broadcast Hurmatli foydalanuvchilar...`", parse_mode="Markdown")
        return
        
    broadcast_text = parts[1].strip()
    active_chats = await get_active_chats_for_broadcast()
    sent_count = 0
    
    for c_id in active_chats:
        try:
            await bot.send_message(c_id, broadcast_text)
            sent_count += 1
        except Exception:
            pass
            
    await message.answer(f"✅ Xabar {sent_count} ta foydalanuvchiga yuborildi.")

@router.message(Command("ban"))
async def cmd_ban(message: Message):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    
    if chat_id != str(ADMIN_CHAT_ID):
        await message.answer("❌ Bu buyruq faqat admin uchun.")
        return
        
    parts = message.text.split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("⚠️ Iltimos, foydalanuvchi Chat ID sini kiriting. Masalan: `/ban 12345678`", parse_mode="Markdown")
        return
        
    target_id = parts[1].strip()
    await ban_user(target_id)
    await message.answer(f"🚫 Foydalanuvchi {target_id} bloklandi.")

# --- MULTI-MODAL MESSAGE HANDLERS ---

@router.message(F.voice)
async def handle_voice_message(message: Message, bot: Bot):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    user_name = message.from_user.full_name or message.from_user.username or "User"
    session = await ensure_session(chat_id)
    
    await bot.send_chat_action(chat_id, ChatAction.TYPING)
    
    # Download Voice file
    file_info = await bot.get_file(message.voice.file_id)
    voice_bytes_io = await bot.download_file(file_info.file_path)
    voice_bytes = voice_bytes_io.read()
    
    transcribed_text = await transcribe_voice_bytes(voice_bytes)
    prepared_text = f"🎤 [Ovozli xabar transkripsiyasi]: {transcribed_text}"
    
    is_admin = (chat_id == str(ADMIN_CHAT_ID))
    ai_reply = await generate_ai_response(
        prepared_text=prepared_text,
        session_key=session["session_key"],
        is_admin=is_admin
    )
    
    await log_message(chat_id, user_name, f"voice: {transcribed_text}", ai_reply)
    await message.answer(ai_reply, parse_mode="Markdown")

@router.message(F.photo)
async def handle_photo_message(message: Message, bot: Bot):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    user_name = message.from_user.full_name or message.from_user.username or "User"
    session = await ensure_session(chat_id)
    
    await bot.send_chat_action(chat_id, ChatAction.TYPING)
    
    # Get highest resolution photo
    photo = message.photo[-1]
    file_info = await bot.get_file(photo.file_id)
    photo_bytes_io = await bot.download_file(file_info.file_path)
    photo_bytes = photo_bytes_io.read()
    
    caption = message.caption.strip() if message.caption else "Iltimos, bu rasmni ko'rib, nima ko'rganingizni batafsil tushuntiring."
    
    is_admin = (chat_id == str(ADMIN_CHAT_ID))
    ai_reply = await generate_ai_response(
        prepared_text=caption,
        session_key=session["session_key"],
        is_admin=is_admin,
        image_bytes=photo_bytes
    )
    
    await log_message(chat_id, user_name, f"photo: {caption}", ai_reply)
    await message.answer(ai_reply, parse_mode="Markdown")

@router.message(F.document)
async def handle_document_message(message: Message, bot: Bot):
    if await check_ban_status(message): return
    chat_id = str(message.chat.id)
    user_name = message.from_user.full_name or message.from_user.username or "User"
    session = await ensure_session(chat_id)
    
    await bot.send_chat_action(chat_id, ChatAction.TYPING)
    
    doc = message.document
    file_info = await bot.get_file(doc.file_id)
    doc_bytes_io = await bot.download_file(file_info.file_path)
    doc_bytes = doc_bytes_io.read()
    
    if doc.file_name and doc.file_name.lower().endswith(".pdf"):
        doc_text = extract_text_from_pdf_bytes(doc_bytes)
        user_q = f"\n\nFoydalanuvchi savoli: {message.caption}" if message.caption else ""
        prepared_text = f"[PDF hujjat mazmuni]:\n\n{doc_text}{user_q}"
    else:
        default_cap = "Fayl haqida ma'lumot"
        prepared_text = f"[Fayl yuborildi: {doc.file_name}]. Caption: {message.caption or default_cap}"
        
    is_admin = (chat_id == str(ADMIN_CHAT_ID))
    ai_reply = await generate_ai_response(
        prepared_text=prepared_text,
        session_key=session["session_key"],
        is_admin=is_admin
    )
    
    await log_message(chat_id, user_name, f"document: {doc.file_name}", ai_reply)
    await message.answer(ai_reply, parse_mode="Markdown")

@router.message(F.text)
async def handle_text_message(message: Message, bot: Bot):
    if await check_ban_status(message): return
    
    # Ignore unhandled commands
    if message.text.startswith("/"):
        await message.answer("❓ Noma'lum buyruq. /help yuboring.")
        return

    chat_id = str(message.chat.id)
    user_name = message.from_user.full_name or message.from_user.username or "User"
    session = await ensure_session(chat_id)
    
    await bot.send_chat_action(chat_id, ChatAction.TYPING)
    
    user_text = message.text.strip()
    is_admin = (chat_id == str(ADMIN_CHAT_ID))
    
    ai_reply = await generate_ai_response(
        prepared_text=user_text,
        session_key=session["session_key"],
        is_admin=is_admin
    )
    
    await log_message(chat_id, user_name, user_text, ai_reply)
    await message.answer(ai_reply, parse_mode="Markdown")
