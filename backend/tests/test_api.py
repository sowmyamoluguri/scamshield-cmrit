import io
import os
import tempfile

import pymupdf
import pytest
from fastapi.testclient import TestClient
from PIL import Image


_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["ENVIRONMENT"] = "test"
os.environ["ALLOWED_EMAIL_DOMAIN"] = "cmrit.ac.in"
os.environ["LLM_PROVIDER"] = "mock"

from app.main import app  # noqa: E402
from app.services.llm_analyzer import (  # noqa: E402
    BaseLLMProvider,
    LLMAnalysisSchema,
    ModerationHintSchema,
    run_ai_analysis_with_fallback,
)
from app.services.ml_classifier import SklearnScamClassifier  # noqa: E402
from app.services.pii_masker import mask_pii  # noqa: E402
from app.services.rules_engine import RedFlagRulesEngine  # noqa: E402
from app.services.verification import MockVerificationProvider  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_stats(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["allowed_email_domain"] == "cmrit.ac.in"
    assert data["llm_provider"] == "mock-llm-v1"

    stats = client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json()["total_reviews"] >= 4
    assert stats.json()["pending_reviews"] >= 2
    assert stats.json()["verified_recruiters"] >= 3


def test_pii_masking_and_ai_json_validation_and_fallback():
    raw = "Send resume to hr.person@gmail.com or WhatsApp +91 9876543210 immediately."
    masked = mask_pii(raw)
    assert "hr.person@gmail.com" not in masked
    assert "9876543210" not in masked
    assert "[MASKED_EMAIL]" in masked
    assert "[MASKED_PHONE]" in masked

    # Mock provider returns valid strict JSON schema
    res, provider_name, fallback = run_ai_analysis_with_fallback(
        "Pay Rs 499 registration fee via UPI, no interview."
    )
    assert fallback is False
    assert provider_name == "mock-llm-v1"
    assert res is not None
    assert res.risk_level in {"Low Risk", "Suspicious", "High Risk"}
    assert 0 <= res.risk_score <= 100
    assert len(res.suggested_questions_to_ask_the_recruiter) >= 1

    # Broken/timeout provider triggers silent fallback without raising
    class BrokenLLMProvider(BaseLLMProvider):
        provider_name = "broken-llm"

        def analyze_offer(self, masked_text: str) -> LLMAnalysisSchema:
            return LLMAnalysisSchema.model_validate_json("{not valid json")

        def extract_text_from_image(self, image_bytes: bytes, filename: str) -> str:
            raise TimeoutError("simulated timeout")

        def generate_moderation_hint(self, comment, company_name, existing_comments) -> ModerationHintSchema:
            raise RuntimeError("boom")

    fb_res, fb_name, fb_used = run_ai_analysis_with_fallback("Test offer", provider=BrokenLLMProvider())
    assert fb_used is True
    assert fb_res is None
    assert fb_name == "broken-llm"


def test_rules_engine_highlights_and_verification_and_ml():
    engine = RedFlagRulesEngine()
    text = (
        "CONGRADULATIONS! Direct joining without interview. Pay Rs 999 registration fee via UPI "
        "within 2 hours! Contact only on WhatsApp at wa.me/919999999999."
    )
    score, flags, highlights = engine.evaluate(text, recruiter_email="hr.offer@gmail.com")
    flag_ids = {f.rule_id for f in flags}

    assert score >= 75
    assert "registration_or_deposit_fee" in flag_ids
    assert "whatsapp_telegram_only" in flag_ids
    assert "no_interview_instant_offer" in flag_ids
    assert "urgency_pressure" in flag_ids
    for h in highlights:
        assert text[h.start : h.end] == h.matched_text

    verifier = MockVerificationProvider()
    assert verifier.verify(company_name="Zoho", job_url="https://www.zoho.com/careers", recruiter_email="careers@zoho.com").trust_indicator == "Verified"
    assert verifier.verify(company_name="TCS", job_url="https://tcs-careers-india.xyz/apply", recruiter_email="hr@gmail.com").trust_indicator == "High Risk"

    clf = SklearnScamClassifier()
    assert clf.predict_scam_probability("Pay Rs 1500 registration fee via UPI, no interview") > 0.7
    assert clf.predict_scam_probability("Software Intern at Zoho, 3 technical interviews on official portal") < 0.35


def test_offer_image_upload_ocr_extract_and_autofill(client: TestClient):
    img = Image.new("RGB", (320, 120), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    ext_res = client.post(
        "/api/opportunities/extract",
        files={"file": ("offer_scam_screenshot.png", buf, "image/png")},
    )
    assert ext_res.status_code == 200
    ext_data = ext_res.json()
    assert "BharatInternSkill" in ext_data["extracted_text"]
    assert ext_data["auto_filled"]["recruiter_email"] == "hr.bharatintern@gmail.com"
    assert len(ext_data["auto_filled"]["detected_amounts"]) >= 1

    # Direct image check auto-fills and scores High Risk
    buf.seek(0)
    check_res = client.post(
        "/api/opportunities/check",
        data={"job_text": ""},
        files={"file": ("offer_scam_screenshot.png", buf, "image/png")},
    )
    assert check_res.status_code == 200
    checked = check_res.json()
    assert checked["risk_label"] == "High Risk"
    assert checked["breakdown"]["ai_score"] is not None
    assert checked["ai_explanation"] is not None
    assert len(checked["suggested_questions"]) >= 1


def test_college_domain_role_access_moderation_hints_and_alerts(client: TestClient):
    # 1. Non-college signup blocked
    bad_signup = client.post(
        "/api/auth/signup",
        json={
            "email": "outsider@gmail.com",
            "full_name": "Outsider",
            "usn": "1CR22CS099",
            "password": "Password123!",
        },
    )
    assert bad_signup.status_code == 400
    assert "cmrit.ac.in" in bad_signup.json()["detail"]

    # 2. Invalid USN blocked
    bad_usn = client.post(
        "/api/auth/signup",
        json={
            "email": "fake@cmrit.ac.in",
            "full_name": "Fake USN",
            "usn": "NOT-A-USN",
            "password": "Password123!",
        },
    )
    assert bad_usn.status_code == 400

    # 3. Unrostered @cmrit.ac.in signup (including JNTUH CMRIT Hyderabad Roll No 24R01A67A2) is held as PENDING
    unrostered = client.post(
        "/api/auth/signup",
        json={
            "email": "stranger.unverified@cmrit.ac.in",
            "full_name": "Unverified Stranger",
            "usn": "24R01A67A2",
            "password": "Password123!",
        },
    )
    assert unrostered.status_code == 201
    assert unrostered.json()["access_token"] is None
    assert unrostered.json()["requires_officer_approval"] is True
    assert unrostered.json()["user"]["account_status"] == "pending"

    blocked_login = client.post(
        "/api/auth/login",
        json={"email": "stranger.unverified@cmrit.ac.in", "password": "Password123!"},
    )
    assert blocked_login.status_code == 403

    # 4. Rostered CMRIT student (pre-verified by Placement Cell) signs up & logs in immediately
    good_signup = client.post(
        "/api/auth/signup",
        json={
            "email": "rahul.1cr22cs001@cmrit.ac.in",
            "full_name": "Rahul Sharma",
            "usn": "1CR22CS001",
            "password": "Password123!",
        },
    )
    assert good_signup.status_code == 201
    assert good_signup.json()["access_token"] is not None
    assert good_signup.json()["requires_officer_approval"] is False
    student_headers = {"Authorization": f"Bearer {good_signup.json()['access_token']}"}

    # Student blocked from officer endpoints
    assert client.get("/api/officer/reviews", headers=student_headers).status_code == 403
    assert client.get("/api/officer/students", headers=student_headers).status_code == 403

    # Check genuine Verified by CMRIT company
    zoho = client.post(
        "/api/opportunities/check-json",
        json={
            "company_name": "Zoho Corporation",
            "job_url": "https://www.zoho.com/careers",
            "recruiter_email": "careers@zoho.com",
            "job_text": "Software Developer Intern. 3 technical rounds. No fees charged.",
        },
        headers=student_headers,
    )
    assert zoho.status_code == 200
    assert zoho.json()["risk_label"] == "Low Risk"
    assert zoho.json()["verified_by_college"] is True
    assert zoho.json()["verified_by_label"] == "Verified by CMRIT"

    # Student submits pending review
    rev = client.post(
        "/api/reviews",
        json={
            "company_name": "QuickHire India",
            "opportunity_title": "Remote Intern",
            "opportunity_url": "https://quickhire-india.xyz/offer",
            "verdict": "scam",
            "rating": 1,
            "asked_for_fee": True,
            "fee_amount_inr": 1299,
            "comment": "Demanded Rs 1299 via PhonePe right after sending fake offer PDF.",
        },
        headers=student_headers,
    )
    assert rev.status_code == 201
    rid = rev.json()["id"]
    assert rev.json()["status"] == "pending"

    # Officer logs in, sees AI moderation hints, and can verify pending student
    officer_login = client.post(
        "/api/auth/login",
        json={"email": "officer@cmrit.ac.in", "password": "Demo@2026"},
    )
    assert officer_login.status_code == 200
    off_headers = {"Authorization": f"Bearer {officer_login.json()['access_token']}"}

    pending_stu_list = client.get("/api/officer/students?status=pending", headers=off_headers).json()
    stranger_id = next(u["id"] for u in pending_stu_list if u["email"] == "stranger.unverified@cmrit.ac.in")
    verify_res = client.post(
        f"/api/officer/students/{stranger_id}/verify",
        json={"action": "approve"},
        headers=off_headers,
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["account_status"] == "active"

    # Now approved student can log in
    now_allowed = client.post(
        "/api/auth/login",
        json={"email": "stranger.unverified@cmrit.ac.in", "password": "Password123!"},
    )
    assert now_allowed.status_code == 200

    queue = client.get("/api/officer/reviews?status=pending", headers=off_headers)
    assert queue.status_code == 200
    target = next(r for r in queue.json() if r["id"] == rid)
    assert target["moderation_hints"] is not None
    assert "QuickHire India" in target["moderation_hints"]["ai_summary"]

    # Approve review with reason
    mod = client.post(
        f"/api/officer/reviews/{rid}/moderate",
        json={"action": "approve", "reason": "Verified UPI demand screenshot."},
        headers=off_headers,
    )
    assert mod.status_code == 200
    assert mod.json()["status"] == "approved"
    assert mod.json()["moderation_reason"] == "Verified UPI demand screenshot."

    # Approved review now updates community score
    recheck = client.post(
        "/api/opportunities/check-json",
        json={"company_name": "QuickHire India", "job_text": "Remote internship offer at QuickHire India."},
    )
    assert recheck.json()["breakdown"]["community_score"] >= 90
