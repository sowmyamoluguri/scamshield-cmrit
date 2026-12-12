from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.auth import (
    is_allowed_college_email,
    is_valid_college_usn,
    normalize_usn,
    require_officer,
)
from app.config import settings
from app.database import get_db
from app.models import CampusAlert, CommunityReview, Company, User, VerifiedStudentRoster
from app.routers.companies_router import build_company_summary
from app.routers.reviews_router import to_anonymous_review_response
from app.schemas import (
    CampusAlertCreate,
    CampusAlertResponse,
    CompanySummaryResponse,
    ModerationActionRequest,
    ReviewModerationHint,
    ReviewResponse,
    RosterStudentCreate,
    RosterStudentResponse,
    UserResponse,
    VerifiedRecruiterRequest,
)
from app.seed import normalize_company_name
from app.services.llm_analyzer import get_llm_provider
from app.services.verification import extract_domain, root_domain


router = APIRouter(tags=["campus-officer"])


@router.get("/api/alerts", response_model=list[CampusAlertResponse])
def list_active_campus_alerts(db: Session = Depends(get_db)):
    return (
        db.query(CampusAlert)
        .filter(CampusAlert.is_active.is_(True))
        .order_by(CampusAlert.created_at.desc())
        .all()
    )


@router.get("/api/officer/reviews", response_model=list[ReviewResponse])
def officer_list_reviews(
    review_status: Optional[str] = Query(default="pending", alias="status"),
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    query = db.query(CommunityReview).options(joinedload(CommunityReview.user))
    if review_status and review_status in {"pending", "approved", "rejected"}:
        query = query.filter(CommunityReview.status == review_status)
    reviews = query.order_by(CommunityReview.created_at.desc()).all()

    all_other_reviews = db.query(CommunityReview.id, CommunityReview.comment).all()
    llm = get_llm_provider()

    results: list[ReviewResponse] = []
    for r in reviews:
        hints = None
        if r.status == "pending":
            other_comments = [c for rid, c in all_other_reviews if rid != r.id]
            raw_hint = llm.generate_moderation_hint(r.comment, r.company_name, other_comments)
            hints = ReviewModerationHint(**raw_hint.model_dump())
        results.append(to_anonymous_review_response(r, moderation_hints=hints))
    return results


@router.post("/api/officer/reviews/{review_id}/moderate", response_model=ReviewResponse)
def officer_moderate_review(
    review_id: int,
    payload: ModerationActionRequest,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    review = (
        db.query(CommunityReview)
        .options(joinedload(CommunityReview.user))
        .filter(CommunityReview.id == review_id)
        .first()
    )
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")

    review.status = "approved" if payload.action == "approve" else "rejected"
    review.moderated_by = officer.id
    review.moderated_at = datetime.now(timezone.utc)
    review.moderation_reason = payload.reason.strip() if payload.reason else None
    db.flush()

    if review.company_id:
        company = db.query(Company).filter(Company.id == review.company_id).first()
        if company and not company.verified_by_college and not company.is_verified_entity:
            approved_scam_count = (
                db.query(CommunityReview)
                .filter(
                    CommunityReview.company_id == company.id,
                    CommunityReview.status == "approved",
                    CommunityReview.verdict == "scam",
                )
                .count()
            )
            company.trust_status = "flagged" if approved_scam_count >= 1 else "unverified"

    db.commit()
    db.refresh(review)
    return to_anonymous_review_response(review)


@router.get("/api/officer/verified-recruiters", response_model=list[CompanySummaryResponse])
def officer_list_companies(
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    companies = (
        db.query(Company)
        .options(joinedload(Company.reviews))
        .order_by(Company.verified_by_college.desc(), Company.name.asc())
        .all()
    )
    return [build_company_summary(c, c.reviews) for c in companies]


@router.post("/api/officer/verified-recruiters", response_model=CompanySummaryResponse, status_code=status.HTTP_201_CREATED)
def officer_add_verified_recruiter(
    payload: VerifiedRecruiterRequest,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    clean_name = payload.company_name.strip()
    normalized = normalize_company_name(clean_name)
    domain = root_domain(extract_domain(payload.domain or payload.website_url))

    company = db.query(Company).filter(Company.normalized_name == normalized).first()
    if not company and domain:
        company = db.query(Company).filter(Company.domain == domain).first()

    if company:
        company.verified_by_college = True
        company.is_verified_entity = True
        company.trust_status = "verified"
        if domain and not company.domain:
            company.domain = domain
        if payload.website_url:
            company.website_url = payload.website_url.strip()
        if payload.industry:
            company.industry = payload.industry.strip()
        company.verified_note = (
            payload.verified_note.strip()
            if payload.verified_note
            else f"Approved by {settings.college_short_name} Placement Cell"
        )
    else:
        company = Company(
            name=clean_name,
            normalized_name=normalized,
            domain=domain,
            website_url=payload.website_url.strip() if payload.website_url else None,
            industry=payload.industry.strip() if payload.industry else "Campus Recruiter",
            trust_status="verified",
            is_verified_entity=True,
            verified_by_college=True,
            verified_note=(
                payload.verified_note.strip()
                if payload.verified_note
                else f"Approved by {settings.college_short_name} Placement Cell"
            ),
        )
        db.add(company)

    db.commit()
    db.refresh(company)
    return build_company_summary(company, company.reviews)


@router.patch("/api/officer/verified-recruiters/{company_id}/toggle", response_model=CompanySummaryResponse)
def officer_toggle_verified_recruiter(
    company_id: int,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    company = (
        db.query(Company)
        .options(joinedload(Company.reviews))
        .filter(Company.id == company_id)
        .first()
    )
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found.")

    company.verified_by_college = not company.verified_by_college
    if company.verified_by_college:
        company.is_verified_entity = True
        company.trust_status = "verified"
        if not company.verified_note:
            company.verified_note = f"Approved by {settings.college_short_name} Placement Cell"
    else:
        company.is_verified_entity = False
        approved_scams = sum(
            1 for r in company.reviews if r.status == "approved" and r.verdict == "scam"
        )
        company.trust_status = "flagged" if approved_scams >= 1 else "caution"

    db.commit()
    db.refresh(company)
    return build_company_summary(company, company.reviews)


@router.get("/api/officer/alerts", response_model=list[CampusAlertResponse])
def officer_list_all_alerts(
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    return db.query(CampusAlert).order_by(CampusAlert.created_at.desc()).all()


@router.post("/api/officer/alerts", response_model=CampusAlertResponse, status_code=status.HTTP_201_CREATED)
def officer_create_alert(
    payload: CampusAlertCreate,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    alert = CampusAlert(
        title=payload.title.strip(),
        message=payload.message.strip(),
        severity=payload.severity,
        is_active=True,
        created_by=officer.id,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return CampusAlertResponse.model_validate(alert)


@router.patch("/api/officer/alerts/{alert_id}/toggle", response_model=CampusAlertResponse)
def officer_toggle_alert(
    alert_id: int,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    alert = db.query(CampusAlert).filter(CampusAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus alert not found.")
    alert.is_active = not alert.is_active
    db.commit()
    db.refresh(alert)
    return CampusAlertResponse.model_validate(alert)


@router.delete("/api/officer/alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def officer_delete_alert(
    alert_id: int,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    alert = db.query(CampusAlert).filter(CampusAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campus alert not found.")
    db.delete(alert)
    db.commit()
    return None


# Placement Officer: Verified CMRIT Student Verification & Roster
@router.get("/api/officer/students", response_model=list[UserResponse])
def officer_list_students(
    account_status: Optional[str] = Query(default="pending", alias="status"),
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    query = db.query(User).filter(User.role == "student")
    if account_status and account_status in {"pending", "active", "rejected"}:
        query = query.filter(User.account_status == account_status)
    return query.order_by(User.created_at.desc()).all()


@router.post("/api/officer/students/{user_id}/verify", response_model=UserResponse)
def officer_verify_student(
    user_id: int,
    payload: ModerationActionRequest,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    student = db.query(User).filter(User.id == user_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student account not found.")

    if payload.action == "approve":
        student.account_status = "active"
        student.college_verified = True
        if student.usn:
            exists_roster = (
                db.query(VerifiedStudentRoster)
                .filter(
                    (VerifiedStudentRoster.email == student.email)
                    | (VerifiedStudentRoster.usn == student.usn)
                )
                .first()
            )
            if not exists_roster:
                db.add(
                    VerifiedStudentRoster(
                        email=student.email,
                        usn=student.usn,
                        full_name=student.full_name,
                        added_by=officer.id,
                    )
                )
    else:
        student.account_status = "rejected"
        student.college_verified = False

    db.commit()
    db.refresh(student)
    return UserResponse.model_validate(student)


@router.get("/api/officer/roster", response_model=list[RosterStudentResponse])
def officer_list_roster(
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    return db.query(VerifiedStudentRoster).order_by(VerifiedStudentRoster.usn.asc()).all()


@router.post("/api/officer/roster", response_model=RosterStudentResponse, status_code=status.HTTP_201_CREATED)
def officer_add_roster_student(
    payload: RosterStudentCreate,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    clean_email = payload.email.strip().lower()
    if not is_allowed_college_email(clean_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Roster email must end with @{settings.allowed_email_domain}.",
        )
    clean_usn = normalize_usn(payload.usn)
    if not is_valid_college_usn(clean_usn):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid CMRIT Roll No. / USN format (expected e.g. 24R01A67A2 or 1CR22CS001).",
        )

    existing = (
        db.query(VerifiedStudentRoster)
        .filter((VerifiedStudentRoster.email == clean_email) | (VerifiedStudentRoster.usn == clean_usn))
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This student email or USN is already in the verified roster.",
        )

    entry = VerifiedStudentRoster(
        email=clean_email,
        usn=clean_usn,
        full_name=payload.full_name.strip(),
        department=payload.department.strip() if payload.department else None,
        added_by=officer.id,
    )
    db.add(entry)

    # Auto-activate any pending user matching this email & USN
    pending_user = (
        db.query(User)
        .filter(User.email == clean_email, User.usn == clean_usn, User.account_status == "pending")
        .first()
    )
    if pending_user:
        pending_user.account_status = "active"
        pending_user.college_verified = True

    db.commit()
    db.refresh(entry)
    return RosterStudentResponse.model_validate(entry)


@router.delete("/api/officer/roster/{roster_id}", status_code=status.HTTP_204_NO_CONTENT)
def officer_delete_roster_student(
    roster_id: int,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    entry = db.query(VerifiedStudentRoster).filter(VerifiedStudentRoster.id == roster_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roster entry not found.")
    db.delete(entry)
    db.commit()
    return None
