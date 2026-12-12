from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import CommunityReview, Company
from app.routers.reviews_router import to_anonymous_review_response
from app.schemas import CompanySummaryResponse, ReviewResponse


router = APIRouter(prefix="/api/companies", tags=["companies"])


def build_company_summary(company: Company, all_reviews: list[CommunityReview]) -> CompanySummaryResponse:
    approved_reviews = [r for r in all_reviews if r.status == "approved"]
    scam_count = sum(1 for r in approved_reviews if r.verdict == "scam")
    legit_count = sum(1 for r in approved_reviews if r.verdict == "legit")
    avg_rating = (
        round(sum(r.rating for r in approved_reviews) / len(approved_reviews), 1)
        if approved_reviews
        else None
    )

    verdict_scores = {"scam": 95.0, "suspicious": 60.0, "legit": 8.0}
    community_risk = (
        round(sum(verdict_scores.get(r.verdict, 50.0) for r in approved_reviews) / len(approved_reviews), 1)
        if approved_reviews
        else None
    )

    return CompanySummaryResponse(
        id=company.id,
        name=company.name,
        domain=company.domain,
        website_url=company.website_url,
        industry=company.industry,
        trust_status=company.trust_status,
        domain_age_days=company.domain_age_days,
        is_verified_entity=company.is_verified_entity,
        verified_by_college=company.verified_by_college,
        verified_note=company.verified_note,
        review_count=len(approved_reviews),
        scam_reports_count=scam_count,
        legit_reports_count=legit_count,
        community_risk_score=community_risk,
        average_rating=avg_rating,
    )


@router.get("", response_model=list[CompanySummaryResponse])
def list_companies(
    q: Optional[str] = Query(default=None, max_length=120),
    trust_status: Optional[str] = Query(default=None),
    verified_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    query = db.query(Company).options(joinedload(Company.reviews))
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(or_(Company.name.ilike(term), Company.domain.ilike(term)))
    if trust_status and trust_status in {"verified", "caution", "unverified", "flagged"}:
        query = query.filter(Company.trust_status == trust_status)
    if verified_only:
        query = query.filter(Company.verified_by_college.is_(True))

    companies = query.order_by(Company.verified_by_college.desc(), Company.name.asc()).all()
    return [build_company_summary(c, c.reviews) for c in companies]


@router.get("/{company_id}")
def get_company_detail(company_id: int, db: Session = Depends(get_db)):
    company = (
        db.query(Company)
        .options(joinedload(Company.reviews).joinedload(CommunityReview.user))
        .filter(Company.id == company_id)
        .first()
    )
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found.")

    summary = build_company_summary(company, company.reviews)
    approved_reviews: list[ReviewResponse] = [
        to_anonymous_review_response(r)
        for r in sorted(
            [rev for rev in company.reviews if rev.status == "approved"],
            key=lambda x: x.created_at,
            reverse=True,
        )
    ]
    return {"company": summary, "reviews": approved_reviews}
