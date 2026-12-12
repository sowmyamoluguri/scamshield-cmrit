import re


EMAIL_PATTERN = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+91[\s.-]?|0)?[6-9]\d{9}\b|\+\d{1,3}[\s.-]?\d{3,5}[\s.-]?\d{4,6}\b"
)


def mask_pii(text: str) -> str:
    """Mask personal emails and phone numbers before sending text to external LLM providers."""
    if not text:
        return ""
    masked = EMAIL_PATTERN.sub("[MASKED_EMAIL]", text)
    masked = PHONE_PATTERN.sub("[MASKED_PHONE]", masked)
    return masked
