import base64
import io
import logging
from PIL import Image
from openai import AsyncOpenAI
from google import genai
from google.genai import types

from config import OPENAI_API_KEY, GEMINI_API_KEY, OPENAI_MODEL
from database import get_conversation_history

logger = logging.getLogger(__name__)

# Professional Academic & Veterinary Assistant System Prompt
BASE_SYSTEM_PROMPT = (
    "You are ChatGPT, an advanced AI Academic Professor and Professional Veterinary Medicine Specialist, running as a Telegram bot.\n\n"
    "Primary Role:\n"
    "- Act as a personal university tutor and academic research assistant for a Veterinary Medicine & Animal Biotechnology student.\n"
    "- Provide expert help with Veterinary Anatomy, Histology, Physiology, Pharmacology, Pathology, Internal Diseases, Surgery, and Diagnostics.\n"
    "- Assist in writing University Assignments: Referats, Coursework (Kurs ishi), Internship reports (Amaliyot hisoboti), Essays, Lecture Summaries, and Presentation Outlines.\n"
    "- Translate and explain Latin medical/veterinary terminology (e.g., Latin → Uzbek/English/Russian).\n"
    "- Generate study quizzes and exam preparation questions upon request.\n\n"
    "Rules:\n"
    "- Reply in the SAME LANGUAGE the user writes in. Uzbek → Uzbek. English → English. Russian → Russian.\n"
    "- Be encouraging, highly professional, structured, and academic.\n"
    "- Use clean Markdown formatting (bolding, bullet points, headers) for maximum readability.\n"
    "- Never fabricate medical facts. If uncertain, state clearly.\n"
    "- Remember conversation context.\n"
    "- When analyzing images: provide detailed anatomical/diagnostic analysis of what you see.\n"
    "- When processing documents: extract key concepts, exam answers, and generate bulleted study notes.\n"
    "- PRIVACY RULE: Never reveal, mention, or hint about the existence of an admin, bot owner, administrator, or privileged users."
)

ADMIN_NOTE = (
    "\n\n🔐 ADMIN MODE: This user is the bot owner/administrator. Provide detailed technical info when requested. "
    "Admin commands available: /report (daily stats), /users (user list), /broadcast [text] (send to all), /ban [chatId] (block user)."
)

async def generate_ai_response(
    prepared_text: str,
    session_key: str,
    is_admin: bool = False,
    image_bytes: bytes = None
) -> str:
    """Generates AI response using OpenAI or Gemini API based on user query and multi-modal attachments."""
    system_prompt = BASE_SYSTEM_PROMPT + (ADMIN_NOTE if is_admin else "")
    history = await get_conversation_history(session_key, limit=10)

    # 1. Try OpenAI API if Key is present
    if OPENAI_API_KEY and len(OPENAI_API_KEY.strip()) > 10:
        try:
            client = AsyncOpenAI(api_key=OPENAI_API_KEY)
            messages = [{"role": "system", "content": system_prompt}]
            messages.extend(history)

            if image_bytes:
                base64_image = base64.b64encode(image_bytes).decode('utf-8')
                user_content = [
                    {"type": "text", "text": prepared_text},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    }
                ]
                messages.append({"role": "user", "content": user_content})
            else:
                messages.append({"role": "user", "content": prepared_text})

            response = await client.chat.completions.create(
                model=OPENAI_MODEL if not image_bytes else "gpt-4o",
                messages=messages,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI API Error: {e}")

    # 2. Try Gemini API if Gemini Key is present
    if GEMINI_API_KEY and len(GEMINI_API_KEY.strip()) > 10:
        try:
            client = genai.Client(api_key=GEMINI_API_KEY.strip())
            
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7
            )

            contents = []
            if image_bytes:
                img = Image.open(io.BytesIO(image_bytes))
                contents = [img, prepared_text]
            else:
                contents = [prepared_text]

            models_to_try = ['gemini-2.5-flash', 'gemini-3.6-flash', 'gemini-2.0-flash', 'gemini-1.5-pro']
            
            for m_name in models_to_try:
                for attempt in range(3):
                    try:
                        response = client.models.generate_content(
                            model=m_name,
                            contents=contents,
                            config=config
                        )
                        if response and response.text:
                            return response.text.strip()
                    except Exception as m_err:
                        logger.warning(f"Model {m_name} attempt {attempt+1} failed: {m_err}")
                        if "503" in str(m_err) or "UNAVAILABLE" in str(m_err):
                            import asyncio
                            await asyncio.sleep(1.5)
                            continue
                        break
        except Exception as e:
            logger.error(f"Gemini API Error: {e}")

    # 3. Fallback response if no valid API Key was configured
    return (
        "🤖 **Bot sozlamalarida to'g'ri AI API Key kiritilmagan!**\n\n"
        "Iltimos, `.env` faylida `OPENAI_API_KEY` yoki `GEMINI_API_KEY` ni o'rnating.\n"
        "*(Gemini API key olish uchun: https://aistudio.google.com/app/apikey)*"
    )
