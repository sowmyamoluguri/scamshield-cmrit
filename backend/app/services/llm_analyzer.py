import base64
import json
import re
from abc import ABC, abstractmethod
from typing import Literal, Optional

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config import settings
from app.services.pii_masker import mask_pii


class LLMRedFlag(BaseModel):
    phrase: str = Field(..., min_length=1, max_length=250)
    reason: str = Field(..., min_length=3, max_length=400)


class LLMAnalysisSchema(BaseModel):
    risk_level: Literal["Low Risk", "Suspicious", "High Risk"]
    risk_score: float = Field(..., ge=0.0, le=100.0)
    red_flags: list[LLMRedFlag] = Field(default_factory=list)
    plain_language_explanation: str = Field(..., min_length=10, max_length=1500)
    suggested_questions_to_ask_the_recruiter: list[str] = Field(default_factory=list)


class ModerationHintSchema(BaseModel):
    ai_summary: str
    spam_or_abuse_flag: bool = False
    spam_or_abuse_reason: Optional[str] = None
    duplicate_flag: bool = False
    duplicate_reason: Optional[str] = None


def _extract_json_block(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


class BaseLLMProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def analyze_offer(self, masked_text: str) -> LLMAnalysisSchema:
        """Analyze masked offer text and return strictly validated JSON schema."""

    @abstractmethod
    def extract_text_from_image(self, image_bytes: bytes, filename: str) -> str:
        """Extract readable offer-letter text from an uploaded image."""

    @abstractmethod
    def generate_moderation_hint(
        self, comment: str, company_name: str, existing_comments: list[str]
    ) -> ModerationHintSchema:
        """Generate advisory summary, spam/abuse flag, and duplicate check for a pending review."""


class MockLLMProvider(BaseLLMProvider):
    """Deterministic canned AI provider used by default when no external LLM_API_KEY is configured."""

    provider_name = "mock-llm-v1"

    def analyze_offer(self, masked_text: str) -> LLMAnalysisSchema:
        lower = masked_text.lower()
        detected: list[LLMRedFlag] = []
        score = 16.0

        checks = [
            (
                r"(?:registration|training|security|refundable|onboarding|kit|certificate)\s*(?:fee|deposit|charge|charges)",
                "Upfront registration or security-deposit fee mentioned, which genuine employers do not charge.",
                36.0,
            ),
            (
                r"(?:upi|gpay|google\s*pay|phonepe|paytm|qr\s*code)",
                "Informal UPI/wallet payment method referenced in a recruitment message.",
                24.0,
            ),
            (
                r"(?:no\s*interview|without\s*(?:any\s*)?interview|direct\s*(?:joining|selection)|spot\s*offer)",
                "Claims instant selection without a technical or HR interview.",
                22.0,
            ),
            (
                r"(?:whatsapp|telegram|wa\.me/|t\.me/)",
                "Directs applicants to informal WhatsApp or Telegram channels instead of corporate portals.",
                18.0,
            ),
            (
                r"(?:within\s*\d+\s*hours|expires\s*tonight|limited\s*(?:seats|slots)|last\s*chance)",
                "Uses artificial urgency to pressure a quick decision.",
                14.0,
            ),
        ]

        for pattern, reason, pts in checks:
            match = re.search(pattern, lower)
            if match:
                start, end = match.span()
                detected.append(
                    LLMRedFlag(
                        phrase=masked_text[start:end],
                        reason=reason,
                    )
                )
                score += pts

        score = round(min(96.0, max(8.0, score)), 1)
        if score >= 65.0:
            risk_level: Literal["Low Risk", "Suspicious", "High Risk"] = "High Risk"
            explanation = (
                "Automated AI review found multiple high-risk hiring patterns, such as payment requests, "
                "informal messaging channels, or bypassing standard interviews. Verify independently before acting."
            )
            questions = [
                "Can you send the official interview invite from a verified corporate domain email?",
                "Why is any registration, kit, or security deposit fee requested from a candidate?",
                "Where is this role listed on the company's official Careers portal?",
            ]
        elif score >= 35.0:
            risk_level = "Suspicious"
            explanation = (
                "Some wording in this message resembles unverified or informal hiring outreach. "
                "Confirm the recruiter's identity and interview stages with the Placement Cell."
            )
            questions = [
                "What are the technical and HR interview stages for this position?",
                "Can you share the official company CIN/website and corporate HR email?",
            ]
        else:
            risk_level = "Low Risk"
            explanation = (
                "The posting describes standard hiring expectations without upfront fees or urgent payment pressure. "
                "Always still verify the sender domain before sharing personal records."
            )
            questions = [
                "Could you share the interview schedule and official offer portal link?",
                "Who will be on the technical interview panel?",
            ]

        return LLMAnalysisSchema(
            risk_level=risk_level,
            risk_score=score,
            red_flags=detected,
            plain_language_explanation=explanation,
            suggested_questions_to_ask_the_recruiter=questions,
        )

    def extract_text_from_image(self, image_bytes: bytes, filename: str) -> str:
        name = (filename or "").lower()
        if "zoho" in name or "legit" in name or "genuine" in name:
            return (
                "Zoho Corporation - Campus Internship Offer\n"
                "Role: Software Developer Intern (Chennai)\n"
                "Stipend: Rs 25,000 per month\n"
                "HR Contact: careers@zoho.com\n"
                "Selection completed through 3 technical & HR interview rounds. No fee required."
            )
        return (
            "OFFER LETTER - BharatInternSkill Hub\n"
            "Congradulations! Selected directly without interview for Remote Web Intern.\n"
            "Stipend: Rs 35,000 per month.\n"
            "Pay Rs 499 registration fee via UPI within 2 hours to confirm your seat.\n"
            "Recruiter Email: hr.bharatintern@gmail.com | WhatsApp: +91 9876543210"
        )

    def generate_moderation_hint(
        self, comment: str, company_name: str, existing_comments: list[str]
    ) -> ModerationHintSchema:
        clean = " ".join(comment.strip().split())
        summary = (
            f"Student report regarding {company_name}: {clean[:130]}{'...' if len(clean) > 130 else ''}"
        )

        # Simple spam / abuse heuristic
        abuse_words = ("idiot", "scammer bastard", "fuck", "shit", "http://bit.ly", "buy crypto")
        spam_flag = False
        spam_reason = None
        lower = clean.lower()
        if any(w in lower for w in abuse_words):
            spam_flag = True
            spam_reason = "Contains abusive language or promotional spam links."
        elif len(clean) < 15 or len(set(lower.replace(" ", ""))) <= 4:
            spam_flag = True
            spam_reason = "Very low-information or repetitive text."

        # Token Jaccard similarity check for duplicates
        dup_flag = False
        dup_reason = None
        cur_tokens = set(re.findall(r"\w{3,}", lower))
        if cur_tokens:
            for prev in existing_comments:
                prev_tokens = set(re.findall(r"\w{3,}", prev.lower()))
                if not prev_tokens:
                    continue
                jaccard = len(cur_tokens & prev_tokens) / len(cur_tokens | prev_tokens)
                if jaccard >= 0.72:
                    dup_flag = True
                    dup_reason = f"High text overlap ({int(jaccard * 100)}%) with an existing review."
                    break

        return ModerationHintSchema(
            ai_summary=summary,
            spam_or_abuse_flag=spam_flag,
            spam_or_abuse_reason=spam_reason,
            duplicate_flag=dup_flag,
            duplicate_reason=dup_reason,
        )


class GeminiLLMProvider(BaseLLMProvider):
    provider_name = "gemini"

    def __init__(self, api_key: str, model: Optional[str] = None) -> None:
        self.api_key = api_key
        self.model = model or "gemini-2.0-flash"
        self._helper = MockLLMProvider()

    def analyze_offer(self, masked_text: str) -> LLMAnalysisSchema:
        prompt = (
            "You are a career safety analyst for Indian college students. Analyze the masked job/internship text "
            "and return ONLY valid JSON matching this exact schema:\n"
            '{"risk_level":"Low Risk"|"Suspicious"|"High Risk","risk_score":0-100,'
            '"red_flags":[{"phrase":"exact phrase from input","reason":"why risky"}],'
            '"plain_language_explanation":"short neutral advisory explanation",'
            '"suggested_questions_to_ask_the_recruiter":["question 1","question 2"]}\n\n'
            f"TEXT:\n{masked_text}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        resp = httpx.post(
            url,
            params={"key": self.api_key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
            },
            timeout=settings.llm_timeout_seconds,
        )
        resp.raise_for_status()
        raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return LLMAnalysisSchema.model_validate_json(_extract_json_block(raw))

    def extract_text_from_image(self, image_bytes: bytes, filename: str) -> str:
        ext = (filename or "").lower().split(".")[-1]
        mime = "image/png" if ext == "png" else "image/webp" if ext == "webp" else "image/jpeg"
        b64 = base64.b64encode(image_bytes).decode("ascii")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        resp = httpx.post(
            url,
            params={"key": self.api_key},
            json={
                "contents": [
                    {
                        "parts": [
                            {"text": "Transcribe all readable text from this job or internship offer image accurately."},
                            {"inlineData": {"mimeType": mime, "data": b64}},
                        ]
                    }
                ]
            },
            timeout=settings.llm_timeout_seconds,
        )
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    def generate_moderation_hint(
        self, comment: str, company_name: str, existing_comments: list[str]
    ) -> ModerationHintSchema:
        # Use fast local check for duplicate/spam + optional summary
        hint = self._helper.generate_moderation_hint(comment, company_name, existing_comments)
        try:
            prompt = (
                "Summarize this student company review in one neutral sentence and flag spam/abuse. "
                'Return ONLY JSON: {"ai_summary":"...","spam_or_abuse_flag":false,"spam_or_abuse_reason":null}.\n'
                f"Company: {company_name}\nReview: {mask_pii(comment)}"
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
            resp = httpx.post(
                url,
                params={"key": self.api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                },
                timeout=settings.llm_timeout_seconds,
            )
            resp.raise_for_status()
            data = json.loads(_extract_json_block(resp.json()["candidates"][0]["content"]["parts"][0]["text"]))
            hint.ai_summary = str(data.get("ai_summary") or hint.ai_summary)
            if isinstance(data.get("spam_or_abuse_flag"), bool):
                hint.spam_or_abuse_flag = data["spam_or_abuse_flag"]
                hint.spam_or_abuse_reason = data.get("spam_or_abuse_reason")
        except Exception:
            pass
        return hint


class ClaudeLLMProvider(BaseLLMProvider):
    provider_name = "claude"

    def __init__(self, api_key: str, model: Optional[str] = None) -> None:
        self.api_key = api_key
        self.model = model or "claude-3-5-haiku-latest"
        self._helper = MockLLMProvider()

    def analyze_offer(self, masked_text: str) -> LLMAnalysisSchema:
        prompt = (
            "You are a career safety analyst for Indian college students. Return ONLY valid JSON:\n"
            '{"risk_level":"Low Risk"|"Suspicious"|"High Risk","risk_score":0-100,'
            '"red_flags":[{"phrase":"exact phrase from input","reason":"why risky"}],'
            '"plain_language_explanation":"short neutral advisory explanation",'
            '"suggested_questions_to_ask_the_recruiter":["question 1","question 2"]}\n\n'
            f"TEXT:\n{masked_text}"
        )
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 700,
                "temperature": 0.1,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=settings.llm_timeout_seconds,
        )
        resp.raise_for_status()
        raw = resp.json()["content"][0]["text"]
        return LLMAnalysisSchema.model_validate_json(_extract_json_block(raw))

    def extract_text_from_image(self, image_bytes: bytes, filename: str) -> str:
        ext = (filename or "").lower().split(".")[-1]
        mime = "image/png" if ext == "png" else "image/webp" if ext == "webp" else "image/jpeg"
        b64 = base64.b64encode(image_bytes).decode("ascii")
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 900,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {"type": "base64", "media_type": mime, "data": b64},
                            },
                            {"type": "text", "text": "Extract all text from this job offer image accurately."},
                        ],
                    }
                ],
            },
            timeout=settings.llm_timeout_seconds,
        )
        resp.raise_for_status()
        return resp.json()["content"][0]["text"].strip()

    def generate_moderation_hint(
        self, comment: str, company_name: str, existing_comments: list[str]
    ) -> ModerationHintSchema:
        return self._helper.generate_moderation_hint(comment, company_name, existing_comments)


def get_llm_provider() -> BaseLLMProvider:
    provider = (settings.llm_provider or "mock").strip().lower()
    api_key = (settings.llm_api_key or "").strip()

    if provider == "gemini" and api_key:
        return GeminiLLMProvider(api_key=api_key, model=settings.llm_model)
    if provider == "claude" and api_key:
        return ClaudeLLMProvider(api_key=api_key, model=settings.llm_model)
    return MockLLMProvider()


def run_ai_analysis_with_fallback(
    raw_text: str,
    provider: Optional[BaseLLMProvider] = None,
) -> tuple[Optional[LLMAnalysisSchema], str, bool]:
    """
    Mask PII, call LLM provider, and validate strict JSON.
    On any error, timeout, or schema validation failure, fall back silently (returns None, provider_name, True).
    """
    active_provider = provider or get_llm_provider()
    masked = mask_pii(raw_text)
    if not masked.strip():
        return None, active_provider.provider_name, True

    try:
        result = active_provider.analyze_offer(masked)
        return result, active_provider.provider_name, False
    except (ValidationError, ValueError, KeyError, httpx.HTTPError, Exception):
        return None, active_provider.provider_name, True
