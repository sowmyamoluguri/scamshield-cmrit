from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db, run_safe_migrations
from app.models import CommunityReview, Company, OpportunityCheck
from app.routers.auth_router import router as auth_router
from app.routers.companies_router import router as companies_router
from app.routers.officer_router import router as officer_router
from app.routers.opportunities_router import router as opportunities_router
from app.routers.reviews_router import router as reviews_router
from app.schemas import PlatformStatsResponse
from app.seed import seed_database
from app.services.llm_analyzer import get_llm_provider
from app.services.ml_classifier import get_scam_classifier
from app.services.rules_engine import get_rules_engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_safe_migrations(engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    get_scam_classifier()
    get_rules_engine()
    get_llm_provider()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=f"ScamShield – Campus Job & Internship Scam Risk Detector ({settings.college_short_name})",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(opportunities_router)
app.include_router(reviews_router)
app.include_router(companies_router)
app.include_router(officer_router)


@app.get("/api/health")
def health_check():
    classifier = get_scam_classifier()
    llm = get_llm_provider()
    return {
        "status": "ok",
        "service": settings.app_name,
        "ml_model": classifier.model_name,
        "llm_provider": llm.provider_name,
        "allowed_email_domain": settings.allowed_email_domain,
        "college_short_name": settings.college_short_name,
        "verification_provider": settings.verification_provider,
    }


@app.get("/api/stats", response_model=PlatformStatsResponse)
def get_platform_stats(db: Session = Depends(get_db)):
    total_checks = db.query(OpportunityCheck).count()
    high_risk_flagged = (
        db.query(OpportunityCheck)
        .filter(OpportunityCheck.risk_label.in_(["High Risk", "Suspicious"]))
        .count()
    )
    total_reviews = db.query(CommunityReview).filter(CommunityReview.status == "approved").count()
    pending_reviews = db.query(CommunityReview).filter(CommunityReview.status == "pending").count()
    tracked_companies = db.query(Company).count()
    verified_recruiters = db.query(Company).filter(Company.verified_by_college.is_(True)).count()

    return PlatformStatsResponse(
        total_checks=total_checks,
        high_risk_flagged=high_risk_flagged,
        total_reviews=total_reviews,
        pending_reviews=pending_reviews,
        tracked_companies=tracked_companies,
        verified_recruiters=verified_recruiters,
    )
