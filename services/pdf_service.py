import io
import logging
import pypdf

logger = logging.getLogger(__name__)

def extract_text_from_pdf_bytes(pdf_bytes: bytes, max_chars: int = 8000) -> str:
    """Extracts text content from PDF binary bytes up to max_chars."""
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        extracted_text = ""
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted_text += text + "\n"
            if len(extracted_text) >= max_chars:
                break
        
        extracted_text = extracted_text.strip()[:max_chars]
        return extracted_text if extracted_text else "[PDF ichida o'qiladigan matn topilmadi]"
    except Exception as e:
        logger.error(f"Error reading PDF bytes: {e}")
        return f"[PDF faylni o'qishda xatolik yuz berdi: {e}]"
