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

from keyboards import get_academic_menu_keyboard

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
        "🎓 *Assalomu alaykum! Men sizning Shaxsiy Akademik va Veterinariya AI Yordamchingizman.*\n\n"
        "Institutda a'lo baholarga o'qishingiz uchun pasdagi menyu bo'limlaridan foydalanishingiz mumkin:\n\n"
        "📚 *Akademik Yordam:*\n"
        "• Referat, Kurs ishi, Insho va Amaliyot hisobotlarini yozish\n"
        "• Uzun PDF ma'ruza va darsliklarni 1 daqiqada konspekt qilish\n"
        "• Imtihonlar va Kollokviumlar uchun testlar tuzish\n\n"
        "🔬 *Veterinariya va Tibbiyot:*\n"
        "• Lotincha medical/veterinary terminlarni izohlash va tarjima qilish\n"
        "• Hayvonlar anatomiyasi, fiziologiyasi, farmakologiya va patologiya\n"
        "• Anatomiya, gistologiya va rentgen rasmlarini tahlil qilish\n\n"
        "👇 *Bo'limni tanlang yoki savolingizni yozing:* "
    )
    await message.answer(start_text, reply_markup=get_academic_menu_keyboard(), parse_mode="Markdown")

@router.message(Command("help"))
async def cmd_help(message: Message):
    if await check_ban_status(message): return
    
    help_text = (
        "ℹ️ *Talabalar uchun Yo'riqnoma*\n\n"
        "🤖 Bu bot sun'iy intellekt (ChatGPT & Gemini) yordamida ishlaydi.\n\n"
        "*Qanday yordam so'rashingiz mumkin:*\n"
        "📝 *Referat yozish*: 'Menga *Hayvonlar fiziologiyasi* bo'yicha referat rejasini va matnini yozib ber'\n"
        "📄 *PDF o'qitish*: O'qituvchi yuborgan PDF darslikni botga tashlang va 'Asosiy joylarini konspekt qil' deb yozing\n"
        "🧪 *Lotin tili*: 'Lotincha *Systema digestorium* nimani anglatadi?'\n"
        "📸 *Anatomiya rasmlari*: Darslikdagi anatomiya yoki mikroskop rasmini yuboring\n"
        "🎯 *Test topshirish*: 'Menga Farmakologiya fani bo'yicha 5 ta test ber'\n\n"
        "Suhbat mantiqini tozalash uchun /reset yuboring."
    )
    await message.answer(help_text, reply_markup=get_academic_menu_keyboard(), parse_mode="Markdown")

@router.message(Command("reset"))
async def cmd_reset(message: Message):
    if await check_ban_status(message): return
    
    chat_id = str(message.chat.id)
    await reset_session_key(chat_id)
    
    reset_text = (
        "🔄 *Suhbat tarixi tozalandi!*\n\n"
        "Yangi mavzuda suhbat boshlashga tayyorman. Qaysi bo'lim bo'yicha ishlaymiz? 😊"
    )
    await message.answer(reset_text, reply_markup=get_academic_menu_keyboard(), parse_mode="Markdown")

# --- ACADEMIC SECTION BUTTON HANDLERS ---

@router.message(F.text == "📚 Referat & Kurs ishi")
async def section_referat(message: Message):
    if await check_ban_status(message): return
    await message.answer(
        "📚 *Referat, Kurs ishi yoki Insho Yozish Bo'limi*\n\n"
        "Menga fanning nomi va mavzusini yozib yuboring.\n"
        "*(Masalan: 'Hayvonlar mikrobiologiyasi fanidan Virusli kasalliklar bo'yicha referat yozib ber')*",
        reply_markup=get_academic_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.message(F.text == "📄 PDF Konspekt qilish")
async def section_pdf(message: Message):
    if await check_ban_status(message): return
    await message.answer(
        "📄 *PDF Ma'ruzalar va Darsliklarni Konspekt Qilish Bo'limi*\n\n"
        "O'qituvchingiz yuborgan PDF darslik yoki ma'ruza faylini botga yuboring.\n"
        "Bot PDF faylni 1 daqiqada o'qib olib, imtihon uchun eng muhim konspekt va javoblarni tuzib beradi!",
        reply_markup=get_academic_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.message(F.text == "🧪 Lotincha Atamalar")
async def section_latin(message: Message):
    if await check_ban_status(message): return
    await message.answer(
        "🧪 *Lotincha Tibbiy & Veterinariya Atamalari Bo'limi*\n\n"
        "Izohlamoqchi bo'lgan lotincha termin yoki atamangizni yozib yuboring.\n"
        "*(Masalan: 'Musculus biceps brachii' yoki 'Systema urogenitale' nimani anglatadi?)*",
        reply_markup=get_academic_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.message(F.text == "🔬 Anatomiya & Gistologiya")
async def section_anatomy(message: Message):
    if await check_ban_status(message): return
    await message.answer(
        "🔬 *Anatomiya, Gistologiya va Rentgen Tahlili Bo'limi*\n\n"
        "Darslikdagi suyaklar, organlar anatomiyasi yoki mikroskop ostidagi gistologik to'qima rasmini yuboring.\n"
        "Bot rasmdagi barcha struktura va belgilarni batafsil tushuntirib beradi!",
        reply_markup=get_academic_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.message(F.text == "🎯 Test & Imtihon")
async def section_quiz(message: Message):
    if await check_ban_status(message): return
    await message.answer(
        "🎯 *Imtihonlar va Kollokviumga Tayyorgarlik Bo'limi*\n\n"
        "Qaysi fandan va nechta test kerakligini yozing.\n"
        "*(Masalan: 'Farmakologiya fanidan 5 ta test yubor, bilmimni sinayman')*",
        reply_markup=get_academic_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.message(F.text == "🔄 Suhbatni tozalash")
async def section_reset(message: Message):
    await cmd_reset(message)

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

async def safe_reply(message: Message, text: str, reply_markup=None):
    """Sends reply, chunking messages longer than 4000 characters to avoid Telegram length limit errors."""
    if not text:
        return
    MAX_LEN = 4000
    chunks = [text[i:i + MAX_LEN] for i in range(0, len(text), MAX_LEN)]
    
    for idx, chunk in enumerate(chunks):
        # Attach reply_markup only to the final chunk
        current_markup = reply_markup if idx == len(chunks) - 1 else None
        try:
            await message.answer(chunk, parse_mode="Markdown", reply_markup=current_markup)
        except Exception:
            await message.answer(chunk, reply_markup=current_markup)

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
    await safe_reply(message, ai_reply, reply_markup=get_academic_menu_keyboard())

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
    await safe_reply(message, ai_reply, reply_markup=get_academic_menu_keyboard())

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
    await safe_reply(message, ai_reply, reply_markup=get_academic_menu_keyboard())

@router.message(F.text)
async def handle_text_message(message: Message, bot: Bot):
    if await check_ban_status(message): return
    
    # Ignore unhandled commands
    if message.text.startswith("/"):
        await message.answer("❓ Noma'lum buyruq. /help yuboring.", reply_markup=get_academic_menu_keyboard())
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
    await safe_reply(message, ai_reply, reply_markup=get_academic_menu_keyboard())
