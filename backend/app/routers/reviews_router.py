from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import CommunityReview, Company, User
from app.schemas import ReviewCreateRequest, ReviewModerationHint, ReviewResponse
from app.seed import normalize_company_name
from app.services.verification import extract_domain, root_domain


router = APIRouter(prefix="/api/reviews", tags=["reviews"])


def to_anonymous_review_response(
    review: CommunityReview,
    moderation_hints: Optional[ReviewModerationHint] = None,
) -> ReviewResponse:
    """Serialize review anonymously so student identities remain protected."""
    is_verified = bool(review.user and review.user.college_verified)
    return ReviewResponse(
        id=review.id,
        company_id=review.company_id,
        company_name=review.company_name,
        opportunity_title=review.opportunity_title,
        opportunity_url=review.opportunity_url,
        verdict=review.verdict,
        rating=review.rating,
        asked_for_fee=review.asked_for_fee,
        fee_amount_inr=review.fee_amount_inr,
        role_location=review.role_location,
        comment=review.comment,
        helpful_count=review.helpful_count,
        status=review.status,
        moderation_reason=review.moderation_reason,
        moderation_hints=moderation_hints,
        author_name=f"Anonymous {settings.college_short_name} Student",
        author_college_verified=is_verified,
        created_at=review.created_at,
    )


@router.get("", response_model=list[ReviewResponse])
def list_approved_reviews(
    q: Optional[str] = Query(default=None, max_length=120),
    verdict: Optional[str] = Query(default=None),
    company_id: Optional[int] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = (
        db.query(CommunityReview)
        .options(joinedload(CommunityReview.user))
        .filter(CommunityReview.status == "approved")
    )

    if verdict and verdict in {"legit", "suspicious", "scam"}:
        query = query.filter(CommunityReview.verdict == verdict)
    if company_id:
        query = query.filter(CommunityReview.company_id == company_id)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                CommunityReview.company_name.ilike(term),
                CommunityReview.opportunity_title.ilike(term),
                CommunityReview.comment.ilike(term),
            )
        )

    reviews = query.order_by(CommunityReview.created_at.desc()).limit(limit).all()
    return [to_anonymous_review_response(r) for r in reviews]


@router.get("/mine", response_model=list[ReviewResponse])
def list_my_submitted_reviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reviews = (
        db.query(CommunityReview)
        .options(joinedload(CommunityReview.user))
        .filter(CommunityReview.user_id == current_user.id)
        .order_by(CommunityReview.created_at.desc())
        .all()
    )
    return [to_anonymous_review_response(r) for r in reviews]


@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    clean_company = payload.company_name.strip()
    normalized = normalize_company_name(clean_company)
    domain = root_domain(extract_domain(payload.opportunity_url))

    company = db.query(Company).filter(Company.normalized_name == normalized).first()
    if not company and domain:
        company = db.query(Company).filter(Company.domain == domain).first()

    if not company:
        company = Company(
            name=clean_company,
            normalized_name=normalized,
            domain=domain,
            website_url=payload.opportunity_url.strip() if payload.opportunity_url else None,
            trust_status="unverified",
            is_verified_entity=False,
            verified_by_college=False,
        )
        db.add(company)
        db.flush()

    review = CommunityReview(
        user_id=current_user.id,
        company_id=company.id,
        company_name=clean_company,
        normalized_company_name=normalized,
        opportunity_title=payload.opportunity_title.strip(),
        opportunity_url=payload.opportunity_url.strip() if payload.opportunity_url else None,
        verdict=payload.verdict,
        rating=payload.rating,
        asked_for_fee=payload.asked_for_fee,
        fee_amount_inr=payload.fee_amount_inr if payload.asked_for_fee else None,
        role_location=payload.role_location.strip() if payload.role_location else None,
        comment=payload.comment.strip(),
        helpful_count=0,
        status="pending",
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    review.user = current_user
    return to_anonymous_review_response(review)


@router.post("/{review_id}/helpful", response_model=ReviewResponse)
def mark_review_helpful(review_id: int, db: Session = Depends(get_db)):
    review = (
        db.query(CommunityReview)
        .options(joinedload(CommunityReview.user))
        .filter(CommunityReview.id == review_id, CommunityReview.status == "approved")
        .first()
    )
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approved review not found.")

    review.helpful_count += 1
    db.commit()
    db.refresh(review)
    return to_anonymous_review_response(review)
