import io
import logging
from openai import AsyncOpenAI
from config import OPENAI_API_KEY

logger = logging.getLogger(__name__)

async def transcribe_voice_bytes(voice_bytes: bytes, filename: str = "voice.ogg") -> str:
    """Transcribes Telegram voice ogg audio into text via Whisper API."""
    if not OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY missing for voice transcription.")
        return "[Ovozli xabar keldi, ammo OpenAI API key sozlanmagan boti uchun]"
    
    try:
        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        audio_file = io.BytesIO(voice_bytes)
        audio_file.name = filename
        
        transcript = await client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file
        )
        return transcript.text.strip() if transcript.text else "[Ovozli xabar transkripsiyasi bo'sh]"
    except Exception as e:
        logger.error(f"Error transcribing audio: {e}")
        return f"[Ovozli xabarni matnga o'girishda xatolik: {e}]"
