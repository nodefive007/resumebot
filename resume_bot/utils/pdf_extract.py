import pdfplumber
import io

async def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """
    Извлекает текст из PDF-файла, используя pdfplumber.
    """
    text = ""
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
    return text.strip()
