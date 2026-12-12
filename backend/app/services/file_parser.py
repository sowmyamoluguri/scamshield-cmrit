import io
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pymupdf
from PIL import Image

from app.services.llm_analyzer import get_llm_provider


EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\w)(?:\+91[\s.-]?|0)?[6-9]\d{9}\b|\+\d{1,3}[\s.-]?\d{3,5}[\s.-]?\d{4,6}\b")
AMOUNT_RE = re.compile(r"(?:₹|Rs\.?|INR)\s*\d[\d,]*(?:\s*/-)?", re.IGNORECASE)
COMPANY_HINT_RE = re.compile(
    r"(?:OFFER\s+LETTER\s*[-–:]\s*|Company\s*:\s*|Organization\s*:\s*|Welcome\s+to\s+)([A-Za-z0-9 &.,'-]{2,60})",
    re.IGNORECASE,
)


@dataclass
class ExtractedDocument:
    filename: str
    extracted_text: str
    extraction_method: str
    warning: Optional[str] = None
    auto_filled: dict = field(default_factory=dict)


def extract_offer_fields(text: str) -> dict:
    """Auto-extract company name, recruiter email, phone, and monetary amounts from text."""
    emails = EMAIL_RE.findall(text or "")
    phones = PHONE_RE.findall(text or "")
    amounts = [m.strip() for m in AMOUNT_RE.findall(text or "")]

    company_name = None
    comp_match = COMPANY_HINT_RE.search(text or "")
    if comp_match:
        company_name = comp_match.group(1).strip(" -–:.\n\r\t")
    elif emails:
        domain = emails[0].split("@")[-1].lower()
        if domain not in {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com"}:
            company_name = domain.split(".")[0].capitalize()

    return {
        "company_name": company_name,
        "recruiter_email": emails[0] if emails else None,
        "recruiter_phone": phones[0].strip() if phones else None,
        "detected_amounts": list(dict.fromkeys(amounts))[:6],
    }


def extract_text_from_upload(filename: str, content: bytes) -> ExtractedDocument:
    """Extract text from uploaded PDF, text file, or screenshot image (with OCR/Vision fallback)."""
    ext = Path(filename or "").suffix.lower()

    if ext == ".pdf":
        doc = _extract_pdf(filename, content)
    elif ext in {".txt", ".md", ".eml"}:
        decoded = content.decode("utf-8", errors="ignore").strip()
        doc = ExtractedDocument(
            filename=filename,
            extracted_text=decoded,
            extraction_method="plain-text",
        )
    elif ext in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        doc = _extract_image(filename, content)
    else:
        raise ValueError(
            f"Unsupported file type '{ext}'. Upload a PDF, PNG/JPG/WEBP screenshot, or TXT offer file."
        )

    doc.auto_filled = extract_offer_fields(doc.extracted_text)
    return doc


def _extract_pdf(filename: str, content: bytes) -> ExtractedDocument:
    pages_text: list[str] = []
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        for page in doc:
            txt = page.get_text("text").strip()
            if txt:
                pages_text.append(txt)

    combined = "\n".join(pages_text).strip()
    if combined:
        return ExtractedDocument(
            filename=filename,
            extracted_text=combined,
            extraction_method="pymupdf-pdf-text",
        )

    return ExtractedDocument(
        filename=filename,
        extracted_text="",
        extraction_method="pymupdf-empty",
        warning=(
            "Uploaded PDF appears to be a scanned image with no selectable text. "
            "Paste the offer text into the description box if needed."
        ),
    )


def _extract_image(filename: str, content: bytes) -> ExtractedDocument:
    with Image.open(io.BytesIO(content)) as img:
        width, height = img.size
        img_format = img.format or "IMAGE"

        # 1) Try local Tesseract OCR if installed
        if shutil.which("tesseract"):
            try:
                import pytesseract  # type: ignore

                ocr_text = pytesseract.image_to_string(img).strip()
                if ocr_text:
                    return ExtractedDocument(
                        filename=filename,
                        extracted_text=ocr_text,
                        extraction_method="tesseract-ocr",
                    )
            except Exception:
                pass

    # 2) Fall back to LLM Vision / Mock OCR provider
    provider = get_llm_provider()
    try:
        vision_text = provider.extract_text_from_image(content, filename)
        if vision_text:
            return ExtractedDocument(
                filename=filename,
                extracted_text=vision_text,
                extraction_method=f"{provider.provider_name}-vision-ocr",
                warning=(
                    f"Text extracted from '{filename}' ({img_format}, {width}x{height}px) via "
                    f"{provider.provider_name}. Verify extracted details before submitting."
                ),
            )
    except Exception:
        pass

    return ExtractedDocument(
        filename=filename,
        extracted_text="",
        extraction_method="image-ocr-unavailable",
        warning=(
            f"Screenshot '{filename}' ({img_format}, {width}x{height}px) received, but OCR could not extract text."
        ),
    )
