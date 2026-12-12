from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class SignupRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    usn: str = Field(..., min_length=6, max_length=32)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    usn: Optional[str] = None
    role: str
    account_status: str = "active"
    college_email: Optional[str] = None
    college_name: Optional[str] = None
    college_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: Optional[str] = None
    token_type: str = "bearer"
    user: UserResponse
    requires_officer_approval: bool = False
    message: Optional[str] = None


class RosterStudentCreate(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    usn: str = Field(..., min_length=6, max_length=32)
    full_name: str = Field(..., min_length=2, max_length=120)
    department: Optional[str] = Field(default=None, max_length=64)


class RosterStudentResponse(BaseModel):
    id: int
    email: str
    usn: str
    full_name: str
    department: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class HighlightSpan(BaseModel):
    start: int
    end: int
    matched_text: str
    rule_id: str
    severity: str
    title: str


class RedFlagItem(BaseModel):
    rule_id: str
    title: str
    category: str
    severity: Literal["critical", "high", "medium", "low"]
    weight: int
    description: str
    matched_phrases: list[str] = Field(default_factory=list)


class AIRedFlagItem(BaseModel):
    phrase: str
    reason: str


class CompanyVerificationResult(BaseModel):
    provider_name: str
    domain: Optional[str] = None
    website_present: bool
    website_reachable: bool
    domain_age_days: Optional[int] = None
    email_domain_matches_website: Optional[bool] = None
    is_free_email_provider: bool = False
    is_lookalike_domain: bool = False
    trust_indicator: Literal["Verified", "Caution", "Unverified", "High Risk"]
    verification_risk_score: float
    summary: str
    notes: list[str] = Field(default_factory=list)


class ScoreBreakdown(BaseModel):
    ml_score: float
    rule_score: float
    ai_score: Optional[float] = None
    community_score: Optional[float] = None
    verification_score: float
    ml_model_name: str
    ai_provider: str = "mock-llm-v1"
    ai_fallback_used: bool = False
    weights_used: dict[str, float]


class ExtractOfferResponse(BaseModel):
    filename: str
    extracted_text: str
    extraction_method: str
    warning: Optional[str] = None
    auto_filled: dict[str, Any] = Field(default_factory=dict)


class OpportunityCheckResponse(BaseModel):
    id: int
    company_name: Optional[str] = None
    job_url: Optional[str] = None
    recruiter_email: Optional[str] = None
    recruiter_phone: Optional[str] = None
    uploaded_filename: Optional[str] = None
    analyzed_text: str
    risk_score: float
    risk_label: Literal["Low Risk", "Suspicious", "High Risk"]
    verified_by_college: bool = False
    verified_by_label: Optional[str] = None
    breakdown: ScoreBreakdown
    red_flags: list[RedFlagItem]
    highlights: list[HighlightSpan]
    ai_explanation: Optional[str] = None
    ai_red_flags: list[AIRedFlagItem] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)
    verification: CompanyVerificationResult
    community_summary: dict[str, Any]
    safety_tips: list[str]
    disclaimer: str
    created_at: datetime


class ReviewCreateRequest(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=180)
    opportunity_title: str = Field(..., min_length=2, max_length=200)
    opportunity_url: Optional[str] = Field(default=None, max_length=1000)
    verdict: Literal["legit", "suspicious", "scam"]
    rating: int = Field(..., ge=1, le=5)
    asked_for_fee: bool = False
    fee_amount_inr: Optional[int] = Field(default=None, ge=0, le=500000)
    role_location: Optional[str] = Field(default=None, max_length=120)
    comment: str = Field(..., min_length=10, max_length=2000)


class ReviewModerationHint(BaseModel):
    ai_summary: str
    spam_or_abuse_flag: bool = False
    spam_or_abuse_reason: Optional[str] = None
    duplicate_flag: bool = False
    duplicate_reason: Optional[str] = None


class ReviewResponse(BaseModel):
    id: int
    company_id: Optional[int] = None
    company_name: str
    opportunity_title: str
    opportunity_url: Optional[str] = None
    verdict: str
    rating: int
    asked_for_fee: bool
    fee_amount_inr: Optional[int] = None
    role_location: Optional[str] = None
    comment: str
    helpful_count: int
    status: str
    moderation_reason: Optional[str] = None
    moderation_hints: Optional[ReviewModerationHint] = None
    author_name: str
    author_college_verified: bool
    created_at: datetime


class ModerationActionRequest(BaseModel):
    action: Literal["approve", "reject"]
    reason: Optional[str] = Field(default=None, max_length=500)


class VerifiedRecruiterRequest(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=180)
    domain: Optional[str] = Field(default=None, max_length=255)
    website_url: Optional[str] = Field(default=None, max_length=500)
    industry: Optional[str] = Field(default=None, max_length=120)
    verified_note: Optional[str] = Field(default=None, max_length=255)


class CampusAlertCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=200)
    message: str = Field(..., min_length=10, max_length=2000)
    severity: Literal["high", "medium", "info"] = "high"


class CampusAlertResponse(BaseModel):
    id: int
    title: str
    message: str
    severity: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CompanySummaryResponse(BaseModel):
    id: int
    name: str
    domain: Optional[str] = None
    website_url: Optional[str] = None
    industry: Optional[str] = None
    trust_status: str
    domain_age_days: Optional[int] = None
    is_verified_entity: bool
    verified_by_college: bool = False
    verified_note: Optional[str] = None
    review_count: int
    scam_reports_count: int
    legit_reports_count: int
    community_risk_score: Optional[float] = None
    average_rating: Optional[float] = None


class PlatformStatsResponse(BaseModel):
    total_checks: int
    high_risk_flagged: int
    total_reviews: int
    pending_reviews: int
    tracked_companies: int
    verified_recruiters: int
