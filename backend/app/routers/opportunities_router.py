from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_optional_user
from app.config import settings
from app.database import get_db
from app.models import OpportunityCheck, User
from app.schemas import (
    AIRedFlagItem,
    CompanyVerificationResult,
    ExtractOfferResponse,
    HighlightSpan,
    OpportunityCheckResponse,
    RedFlagItem,
    ScoreBreakdown,
)
from app.services.analyzer import STANDARD_DISCLAIMER, analyze_opportunity
from app.services.file_parser import extract_text_from_upload


router = APIRouter(prefix="/api/opportunities", tags=["opportunities"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


class OpportunityJsonCheckRequest(BaseModel):
    job_text: str
    company_name: Optional[str] = None
    job_url: Optional[str] = None
    recruiter_email: Optional[str] = None
    recruiter_phone: Optional[str] = None


def _persist_and_build_response(
    db: Session,
    user: Optional[User],
    *,
    job_text: str,
    extracted_file_text: Optional[str],
    uploaded_filename: Optional[str],
    company_name: Optional[str],
    job_url: Optional[str],
    recruiter_email: Optional[str],
    recruiter_phone: Optional[str],
    extraction_warning: Optional[str] = None,
) -> OpportunityCheckResponse:
    analysis = analyze_opportunity(
        db=db,
        job_text=job_text,
        extracted_file_text=extracted_file_text,
        company_name=company_name,
        job_url=job_url,
        recruiter_email=recruiter_email,
        recruiter_phone=recruiter_phone,
    )

    verification: CompanyVerificationResult = analysis["verification"]
    if extraction_warning:
        verification.notes.append(extraction_warning)

    breakdown: ScoreBreakdown = analysis["breakdown"]
    matched_company = analysis["matched_company"]

    record = OpportunityCheck(
        user_id=user.id if user else None,
        company_id=matched_company.id if matched_company else None,
        company_name=company_name.strip() if company_name else None,
        job_url=job_url.strip() if job_url else None,
        recruiter_email=recruiter_email.strip() if recruiter_email else None,
        recruiter_phone=recruiter_phone.strip() if recruiter_phone else None,
        job_text=job_text,
        extracted_file_text=extracted_file_text,
        uploaded_filename=uploaded_filename,
        risk_score=analysis["risk_score"],
        risk_label=analysis["risk_label"],
        ml_score=breakdown.ml_score,
        rule_score=breakdown.rule_score,
        ai_score=breakdown.ai_score,
        community_score=breakdown.community_score,
        verification_score=breakdown.verification_score,
        red_flags_json=[flag.model_dump() for flag in analysis["red_flags"]],
        verification_details_json={
            "verification": verification.model_dump(),
            "highlights": [h.model_dump() for h in analysis["highlights"]],
            "breakdown": breakdown.model_dump(),
            "ai_explanation": analysis["ai_explanation"],
            "ai_red_flags": analysis["ai_red_flags"],
            "suggested_questions": analysis["suggested_questions"],
            "community_summary": analysis["community_summary"],
            "safety_tips": analysis["safety_tips"],
            "analyzed_text": analysis["analyzed_text"],
            "verified_by_college": analysis["verified_by_college"],
            "verified_by_label": analysis["verified_by_label"],
            "disclaimer": analysis["disclaimer"],
        },
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return OpportunityCheckResponse(
        id=record.id,
        company_name=record.company_name,
        job_url=record.job_url,
        recruiter_email=record.recruiter_email,
        recruiter_phone=record.recruiter_phone,
        uploaded_filename=record.uploaded_filename,
        analyzed_text=analysis["analyzed_text"],
        risk_score=record.risk_score,
        risk_label=record.risk_label,  # type: ignore[arg-type]
        verified_by_college=analysis["verified_by_college"],
        verified_by_label=analysis["verified_by_label"],
        breakdown=breakdown,
        red_flags=analysis["red_flags"],
        highlights=analysis["highlights"],
        ai_explanation=analysis["ai_explanation"],
        ai_red_flags=[AIRedFlagItem(**f) for f in analysis["ai_red_flags"]],
        suggested_questions=analysis["suggested_questions"],
        verification=verification,
        community_summary=analysis["community_summary"],
        safety_tips=analysis["safety_tips"],
        disclaimer=analysis["disclaimer"],
        created_at=record.created_at,
    )


@router.post("/extract", response_model=ExtractOfferResponse)
async def extract_offer_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file uploaded.")
    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds 10 MB limit.",
        )
    try:
        extracted = extract_text_from_upload(file.filename, raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return ExtractOfferResponse(
        filename=extracted.filename,
        extracted_text=extracted.extracted_text,
        extraction_method=extracted.extraction_method,
        warning=extracted.warning,
        auto_filled=extracted.auto_filled,
    )


@router.post("/check", response_model=OpportunityCheckResponse)
async def check_opportunity(
    job_text: str = Form(default=""),
    company_name: Optional[str] = Form(default=None),
    job_url: Optional[str] = Form(default=None),
    recruiter_email: Optional[str] = Form(default=None),
    recruiter_phone: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    extracted_file_text: Optional[str] = None
    uploaded_filename: Optional[str] = None
    extraction_warning: Optional[str] = None

    if file is not None and file.filename:
        raw_bytes = await file.read()
        if len(raw_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Uploaded file exceeds 10 MB limit.",
            )
        try:
            extracted = extract_text_from_upload(file.filename, raw_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        uploaded_filename = extracted.filename
        extracted_file_text = extracted.extracted_text or None
        extraction_warning = extracted.warning

        # Auto-fill missing structured fields from uploaded offer-letter text
        auto = extracted.auto_filled or {}
        if not (company_name and company_name.strip()) and auto.get("company_name"):
            company_name = auto["company_name"]
        if not (recruiter_email and recruiter_email.strip()) and auto.get("recruiter_email"):
            recruiter_email = auto["recruiter_email"]
        if not (recruiter_phone and recruiter_phone.strip()) and auto.get("recruiter_phone"):
            recruiter_phone = auto["recruiter_phone"]

    if not job_text.strip() and not (extracted_file_text and extracted_file_text.strip()):
        if not (job_url or recruiter_email or company_name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please paste job/offer text, upload a readable offer PDF/image, or enter company/URL/email details.",
            )

    return _persist_and_build_response(
        db,
        current_user,
        job_text=job_text,
        extracted_file_text=extracted_file_text,
        uploaded_filename=uploaded_filename,
        company_name=company_name,
        job_url=job_url,
        recruiter_email=recruiter_email,
        recruiter_phone=recruiter_phone,
        extraction_warning=extraction_warning,
    )


@router.post("/check-json", response_model=OpportunityCheckResponse)
def check_opportunity_json(
    payload: OpportunityJsonCheckRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    if not payload.job_text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="job_text cannot be empty.")

    return _persist_and_build_response(
        db,
        current_user,
        job_text=payload.job_text,
        extracted_file_text=None,
        uploaded_filename=None,
        company_name=payload.company_name,
        job_url=payload.job_url,
        recruiter_email=payload.recruiter_email,
        recruiter_phone=payload.recruiter_phone,
    )


@router.get("/history", response_model=list[OpportunityCheckResponse])
def get_my_check_history(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(OpportunityCheck)
        .filter(OpportunityCheck.user_id == current_user.id)
        .order_by(OpportunityCheck.created_at.desc())
        .limit(min(limit, 50))
        .all()
    )
    results: list[OpportunityCheckResponse] = []
    for row in rows:
        details = row.verification_details_json or {}
        if not details.get("breakdown"):
            label = row.risk_label
            if label == "Likely Scam":
                label = "High Risk"
            elif label == "Safe":
                label = "Low Risk"
            results.append(
                OpportunityCheckResponse(
                    id=row.id,
                    company_name=row.company_name,
                    job_url=row.job_url,
                    recruiter_email=row.recruiter_email,
                    recruiter_phone=row.recruiter_phone,
                    uploaded_filename=row.uploaded_filename,
                    analyzed_text=row.job_text,
                    risk_score=row.risk_score,
                    risk_label=label,  # type: ignore[arg-type]
                    verified_by_college=False,
                    verified_by_label=None,
                    breakdown=ScoreBreakdown(
                        ml_score=row.ml_score,
                        rule_score=row.rule_score,
                        ai_score=row.ai_score,
                        community_score=row.community_score,
                        verification_score=row.verification_score,
                        ml_model_name="tfidf-logreg-rf-ensemble-v1",
                        weights_used={"rule": 0.35, "ml": 0.30, "verification": 0.20, "community": 0.15},
                    ),
                    red_flags=[],
                    highlights=[],
                    ai_explanation=None,
                    ai_red_flags=[],
                    suggested_questions=[],
                    verification=CompanyVerificationResult(
                        provider_name="mock-whois-v1",
                        website_present=bool(row.job_url),
                        website_reachable=False,
                        trust_indicator="High Risk" if row.risk_score >= 65 else "Caution",
                        verification_risk_score=row.verification_score,
                        summary="Historical scan record.",
                    ),
                    community_summary={},
                    safety_tips=[f"Verify offers with the {settings.college_short_name} Placement Cell."],
                    disclaimer=STANDARD_DISCLAIMER,
                    created_at=row.created_at,
                )
            )
            continue

        results.append(
            OpportunityCheckResponse(
                id=row.id,
                company_name=row.company_name,
                job_url=row.job_url,
                recruiter_email=row.recruiter_email,
                recruiter_phone=row.recruiter_phone,
                uploaded_filename=row.uploaded_filename,
                analyzed_text=details.get("analyzed_text", row.job_text),
                risk_score=row.risk_score,
                risk_label=row.risk_label,  # type: ignore[arg-type]
                verified_by_college=bool(details.get("verified_by_college", False)),
                verified_by_label=details.get("verified_by_label"),
                breakdown=ScoreBreakdown(**details["breakdown"]),
                red_flags=[RedFlagItem(**f) for f in (row.red_flags_json or [])],
                highlights=[HighlightSpan(**h) for h in details.get("highlights", [])],
                ai_explanation=details.get("ai_explanation"),
                ai_red_flags=[AIRedFlagItem(**f) for f in details.get("ai_red_flags", [])],
                suggested_questions=details.get("suggested_questions", []),
                verification=CompanyVerificationResult(**details["verification"]),
                community_summary=details.get("community_summary", {}),
                safety_tips=details.get("safety_tips", []),
                disclaimer=details.get("disclaimer", STANDARD_DISCLAIMER),
                created_at=row.created_at,
            )
        )
    return results
