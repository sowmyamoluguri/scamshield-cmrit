import re
from typing import Any, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models import CommunityReview, Company
from app.schemas import CompanyVerificationResult, HighlightSpan, RedFlagItem, ScoreBreakdown
from app.services.llm_analyzer import LLMRedFlag, run_ai_analysis_with_fallback
from app.services.ml_classifier import get_scam_classifier
from app.services.rules_engine import SEVERITY_ORDER, RedFlagRulesEngine, get_rules_engine
from app.services.verification import extract_domain, get_verification_provider, root_domain


VERDICT_RISK_MAP = {
    "scam": 95.0,
    "suspicious": 60.0,
    "legit": 8.0,
}

STANDARD_DISCLAIMER = (
    "Risk level based on automated analysis and student reports. Results are advisory indicators "
    "only and do not constitute a definitive claim that an organization is fraudulent. Always "
    f"cross-verify offers with the {settings.college_short_name} Placement Cell before paying any fee "
    "or sharing sensitive documents."
)


def compute_community_signal(
    db: Session,
    company_name: Optional[str],
    job_url: Optional[str],
) -> tuple[Optional[float], dict[str, Any], Optional[Company]]:
    matched_company: Optional[Company] = None
    domain = root_domain(extract_domain(job_url))

    if domain:
        matched_company = db.query(Company).filter(Company.domain == domain).first()

    normalized = " ".join(company_name.lower().strip().split()) if company_name else None
    if not matched_company and normalized:
        matched_company = db.query(Company).filter(Company.normalized_name == normalized).first()

    query = db.query(CommunityReview).filter(CommunityReview.status == "approved")
    filters = []
    if matched_company:
        filters.append(CommunityReview.company_id == matched_company.id)
    if normalized:
        filters.append(CommunityReview.normalized_company_name == normalized)

    if not filters:
        return (
            None,
            {"review_count": 0, "scam_reports": 0, "suspicious_reports": 0, "legit_reports": 0},
            None,
        )

    reviews = query.filter(or_(*filters)).all()
    if not reviews:
        return (
            None,
            {
                "review_count": 0,
                "scam_reports": 0,
                "suspicious_reports": 0,
                "legit_reports": 0,
                "matched_company_id": matched_company.id if matched_company else None,
            },
            matched_company,
        )

    weighted_sum = 0.0
    total_weight = 0.0
    scam_count = 0
    suspicious_count = 0
    legit_count = 0
    fee_reports = 0

    for review in reviews:
        base_risk = VERDICT_RISK_MAP.get(review.verdict, 50.0)
        if review.asked_for_fee:
            base_risk = min(100.0, base_risk + 5.0)
            fee_reports += 1
        if review.verdict == "scam":
            scam_count += 1
        elif review.verdict == "suspicious":
            suspicious_count += 1
        elif review.verdict == "legit":
            legit_count += 1

        weight = 1.0 + 0.1 * min(review.helpful_count, 50)
        weighted_sum += base_risk * weight
        total_weight += weight

    community_score = round(weighted_sum / total_weight, 1) if total_weight > 0 else None
    summary = {
        "review_count": len(reviews),
        "scam_reports": scam_count,
        "suspicious_reports": suspicious_count,
        "legit_reports": legit_count,
        "fee_reports": fee_reports,
        "matched_company_id": matched_company.id if matched_company else None,
    }
    return community_score, summary, matched_company


def _add_ai_highlights(
    analyzed_text: str,
    existing_highlights: list[HighlightSpan],
    ai_red_flags: list[LLMRedFlag],
) -> list[HighlightSpan]:
    if not analyzed_text or not ai_red_flags:
        return existing_highlights

    combined = list(existing_highlights)
    for flag in ai_red_flags:
        phrase = flag.phrase.strip()
        if len(phrase) < 3:
            continue
        for match in re.finditer(re.escape(phrase), analyzed_text, flags=re.IGNORECASE):
            combined.append(
                HighlightSpan(
                    start=match.start(),
                    end=match.end(),
                    matched_text=analyzed_text[match.start() : match.end()],
                    rule_id="ai_detected_phrase",
                    severity="high",
                    title=f"AI Highlight: {flag.reason}",
                )
            )
    return RedFlagRulesEngine._merge_highlights(combined)


def _compute_blended_score(
    *,
    rule_score: float,
    ml_score: float,
    ai_score: Optional[float],
    verification_score: float,
    community_score: Optional[float],
) -> tuple[float, dict[str, float]]:
    raw_weights: dict[str, float] = {
        "rule": settings.weight_rules,
        "ml": settings.weight_ml,
        "verification": settings.weight_verification,
    }
    scores: dict[str, float] = {
        "rule": rule_score,
        "ml": ml_score,
        "verification": verification_score,
    }
    if ai_score is not None:
        raw_weights["ai"] = settings.weight_ai
        scores["ai"] = ai_score
    if community_score is not None:
        raw_weights["community"] = settings.weight_community
        scores["community"] = community_score

    total_w = sum(raw_weights.values()) or 1.0
    normalized_weights = {k: round(v / total_w, 3) for k, v in raw_weights.items()}
    blended = sum(scores[k] * (raw_weights[k] / total_w) for k in raw_weights)
    return blended, normalized_weights


def build_safety_tips(
    risk_label: str,
    red_flags: list[RedFlagItem],
    verification: CompanyVerificationResult,
) -> list[str]:
    tips: list[str] = []
    flag_ids = {f.rule_id for f in red_flags}

    if "registration_or_deposit_fee" in flag_ids:
        tips.append(
            "Never pay registration, training, laptop courier, or 'refundable' security deposits via UPI/QR. "
            "Genuine employers do not charge students upfront fees."
        )
    if "whatsapp_telegram_only" in flag_ids:
        tips.append(
            "Be cautious of recruiters operating solely on WhatsApp or Telegram. Request an official "
            "interview invite from a verified corporate email domain."
        )
    if verification.is_free_email_provider or "free_email_in_text" in flag_ids:
        tips.append(
            "Verify the sender on LinkedIn and check whether the opening exists on the company's "
            "official Careers page (rather than a @gmail.com or @yahoo.com address)."
        )
    if "sensitive_kyc_harvesting" in flag_ids:
        tips.append(
            "Do not share Aadhaar, PAN, bank passbook photos, or OTPs on informal forms before "
            f"checking with the {settings.college_short_name} Placement Cell."
        )
    if risk_label == "High Risk":
        tips.append(
            f"Multiple high-risk indicators detected. Escalate this offer to the {settings.college_short_name} "
            "Placement Cell; if money was transferred, report at cybercrime.gov.in or helpline 1930."
        )
    elif risk_label == "Suspicious":
        tips.append(
            f"Cross-check the company with the {settings.college_short_name} Placement Cell, Glassdoor, "
            "or LinkedIn before sharing personal documents."
        )
    else:
        tips.append(
            "Automated risk indicators are low, but always confirm interviews occur on official corporate "
            "domains and never pay onboarding charges."
        )

    return tips


def analyze_opportunity(
    db: Session,
    *,
    job_text: str,
    extracted_file_text: Optional[str] = None,
    company_name: Optional[str] = None,
    job_url: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    recruiter_phone: Optional[str] = None,
) -> dict[str, Any]:
    combined_parts = [part.strip() for part in [job_text, extracted_file_text] if part and part.strip()]
    analyzed_text = "\n\n".join(combined_parts)

    classifier = get_scam_classifier()
    ml_prob = classifier.predict_scam_probability(analyzed_text)
    ml_score = round(ml_prob * 100.0, 1)

    rules_engine = get_rules_engine()
    rule_score, red_flags, highlights = rules_engine.evaluate(
        analyzed_text,
        recruiter_email=recruiter_email,
        job_url=job_url,
        recruiter_phone=recruiter_phone,
    )

    # AI analysis with PII masked & silent fallback to rule + ML if LLM errors/times out
    ai_result, ai_provider_name, ai_fallback_used = run_ai_analysis_with_fallback(analyzed_text)
    ai_score = round(ai_result.risk_score, 1) if ai_result else None

    if ai_result and ai_result.red_flags:
        highlights = _add_ai_highlights(analyzed_text, highlights, ai_result.red_flags)

    verifier = get_verification_provider()
    verification = verifier.verify(
        company_name=company_name,
        job_url=job_url,
        recruiter_email=recruiter_email,
    )
    verification_score = verification.verification_risk_score

    community_score, community_summary, matched_company = compute_community_signal(
        db=db,
        company_name=company_name,
        job_url=job_url,
    )

    verified_by_college = bool(
        matched_company
        and matched_company.verified_by_college
        and not verification.is_lookalike_domain
        and not verification.is_free_email_provider
        and verification.trust_indicator != "High Risk"
    )
    verified_by_label = f"Verified by {settings.college_short_name}" if verified_by_college else None

    if verified_by_college:
        verification_score = min(verification_score, 8.0)
        verification.trust_indicator = "Verified"
        verification.notes.append(
            f"Listed in {settings.college_short_name} Placement Cell Verified Recruiters."
        )

    final_score, weights = _compute_blended_score(
        rule_score=rule_score,
        ml_score=ml_score,
        ai_score=ai_score,
        verification_score=verification_score,
        community_score=community_score,
    )

    flag_ids = {f.rule_id for f in red_flags}
    if "registration_or_deposit_fee" in flag_ids:
        final_score = max(final_score, 74.0)
    elif len(red_flags) >= 3:
        final_score = max(final_score, 66.0)
    if community_score is not None and community_score >= 85.0 and community_summary.get("review_count", 0) >= 2:
        final_score = max(final_score, 78.0)

    final_score = round(min(100.0, max(0.0, final_score)), 1)

    if final_score >= 65.0:
        risk_label = "High Risk"
    elif final_score >= 35.0:
        risk_label = "Suspicious"
    else:
        risk_label = "Low Risk"

    breakdown = ScoreBreakdown(
        ml_score=ml_score,
        rule_score=rule_score,
        ai_score=ai_score,
        community_score=community_score,
        verification_score=round(verification_score, 1),
        ml_model_name=classifier.model_name,
        ai_provider=ai_provider_name,
        ai_fallback_used=ai_fallback_used,
        weights_used=weights,
    )

    safety_tips = build_safety_tips(risk_label, red_flags, verification)

    return {
        "analyzed_text": analyzed_text,
        "risk_score": final_score,
        "risk_label": risk_label,
        "verified_by_college": verified_by_college,
        "verified_by_label": verified_by_label,
        "breakdown": breakdown,
        "red_flags": red_flags,
        "highlights": highlights,
        "ai_explanation": ai_result.plain_language_explanation if ai_result else None,
        "ai_red_flags": [f.model_dump() for f in ai_result.red_flags] if ai_result else [],
        "suggested_questions": (
            ai_result.suggested_questions_to_ask_the_recruiter if ai_result else []
        ),
        "verification": verification,
        "community_summary": community_summary,
        "matched_company": matched_company,
        "safety_tips": safety_tips,
        "disclaimer": STANDARD_DISCLAIMER,
    }
