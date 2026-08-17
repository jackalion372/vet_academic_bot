# 🤖 Telegram GPT Bot (n8n to Pure Python)

Ushbu bot sizning **n8n workflow**ingiz mantiqini 1-ga-1 **100% Sof Python** (`aiogram 3` + `SQLite` + `OpenAI/Gemini API`) formatiga ko'chirilgan versiyasidir.

---

## ⚡️ n8n'dan Ko'chirilgan Funksiyalar

- 💬 **Multi-Modal AI Chat**: Suhbat tarixini eslab qoladi (oxirgi 20 ta xabar).
- 🎤 **Ovozli xabarlar (Voice)**: Audio faylni matnga aylantiradi (Speech-to-Text).
- 🖼 **Rasmlar (Vision AI)**: Rasmlarni tahlil qiladi va izohlaydi.
- 📄 **PDF Hujjatlar**: PDF kontentini o'qib, hujjat bo'yicha savollarga javob beradi.
- 🔄 **`/reset` Buyrug'i**: Suhbat tarixini tozalash.
- 🔐 **Admin Buyruqlari (`ADMIN_CHAT_ID: 7839115738`)**:
  - `/report` — Kunlik hisobot (Foydalanuvchilar va xabarlar soni).
  - `/users` — Barcha noyob foydalanuvchilar ro'yxati.
  - `/broadcast <matn>` — Barchaga e'lon yuborish (Rassilka).
  - `/ban <chat_id>` — Foydalanuvchini bloklash.

---

## 🛠 Ishga Tushirish Qo'llanmasi

### 1. Kutubxonalarni o'rnatish
```bash
pip install -r requirements.txt
```

### 2. Sozlamalar (`.env`)
`.env.example` faylidan nusxa olib `.env` yarating va tokenlaringizni kiritng:
```env
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
ADMIN_CHAT_ID=7839115738
OPENAI_API_KEY=YOUR_OPENAI_API_KEY
# yoki GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

### 3. Loyihani ishga tushirish
```bash
python main.py
```
