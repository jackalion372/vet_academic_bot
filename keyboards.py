from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_academic_menu_keyboard():
    """Returns the persistent Reply Keyboard for Academic & Vet Student Sections."""
    keyboard = [
        [KeyboardButton(text="📚 Referat & Kurs ishi"), KeyboardButton(text="📄 PDF Konspekt qilish")],
        [KeyboardButton(text="🧪 Lotincha Atamalar"), KeyboardButton(text="🔬 Anatomiya & Gistologiya")],
        [KeyboardButton(text="🎯 Test & Imtihon"), KeyboardButton(text="🔄 Suhbatni tozalash")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)
