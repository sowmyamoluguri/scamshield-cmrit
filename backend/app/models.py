from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    usn = Column(String(32), nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), default="student", nullable=False)  # student | officer
    account_status = Column(String(24), default="active", nullable=False, index=True)  # active | pending | rejected

    college_email = Column(String(255), nullable=True)
    college_name = Column(String(180), nullable=True)
    college_verified = Column(Boolean, default=True, nullable=False)
    college_verification_code = Column(String(16), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    checks = relationship("OpportunityCheck", back_populates="user")
    reviews = relationship(
        "CommunityReview",
        foreign_keys="CommunityReview.user_id",
        back_populates="user",
    )


class VerifiedStudentRoster(Base):
    """Official CMRIT student roster managed by the Placement Officer."""

    __tablename__ = "verified_student_roster"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    usn = Column(String(32), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    department = Column(String(64), nullable=True)
    added_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(180), nullable=False)
    normalized_name = Column(String(180), index=True, nullable=False)
    domain = Column(String(255), unique=True, index=True, nullable=True)
    website_url = Column(String(500), nullable=True)
    industry = Column(String(120), nullable=True)
    trust_status = Column(String(32), default="unverified", nullable=False)
    domain_age_days = Column(Integer, nullable=True)
    is_verified_entity = Column(Boolean, default=False, nullable=False)
    verified_by_college = Column(Boolean, default=False, nullable=False)
    verified_note = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    checks = relationship("OpportunityCheck", back_populates="company")
    reviews = relationship("CommunityReview", back_populates="company")


class OpportunityCheck(Base):
    __tablename__ = "opportunity_checks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True, index=True)

    company_name = Column(String(180), nullable=True)
    job_url = Column(String(1000), nullable=True)
    recruiter_email = Column(String(255), nullable=True)
    recruiter_phone = Column(String(64), nullable=True)
    job_text = Column(Text, nullable=False)
    extracted_file_text = Column(Text, nullable=True)
    uploaded_filename = Column(String(255), nullable=True)

    risk_score = Column(Float, nullable=False)
    risk_label = Column(String(32), nullable=False)  # Low Risk | Suspicious | High Risk
    ml_score = Column(Float, nullable=False)
    rule_score = Column(Float, nullable=False)
    ai_score = Column(Float, nullable=True)
    community_score = Column(Float, nullable=True)
    verification_score = Column(Float, nullable=False)

    red_flags_json = Column(JSON, default=list, nullable=False)
    verification_details_json = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="checks")
    company = relationship("Company", back_populates="checks")


class CommunityReview(Base):
    __tablename__ = "community_reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True, index=True)

    company_name = Column(String(180), nullable=False)
    normalized_company_name = Column(String(180), index=True, nullable=False)
    opportunity_title = Column(String(200), nullable=False)
    opportunity_url = Column(String(1000), nullable=True)

    verdict = Column(String(32), nullable=False)  # legit | suspicious | scam
    rating = Column(Integer, nullable=False)  # 1..5
    asked_for_fee = Column(Boolean, default=False, nullable=False)
    fee_amount_inr = Column(Integer, nullable=True)
    role_location = Column(String(120), nullable=True)
    comment = Column(Text, nullable=False)
    helpful_count = Column(Integer, default=0, nullable=False)

    status = Column(String(24), default="pending", nullable=False, index=True)  # pending | approved | rejected
    moderated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    moderated_at = Column(DateTime(timezone=True), nullable=True)
    moderation_reason = Column(String(500), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", foreign_keys=[user_id], back_populates="reviews")
    company = relationship("Company", back_populates="reviews")


class CampusAlert(Base):
    __tablename__ = "campus_alerts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(24), default="high", nullable=False)  # high | medium | info
    is_active = Column(Boolean, default=True, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    author = relationship("User", foreign_keys=[created_by])
