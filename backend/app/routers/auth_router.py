from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    is_allowed_college_email,
    is_valid_college_usn,
    normalize_usn,
    verify_password,
)
from app.config import settings
from app.database import get_db
from app.models import User, VerifiedStudentRoster
from app.schemas import AuthResponse, LoginRequest, SignupRequest, UserResponse


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    if not is_allowed_college_email(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Only @{settings.allowed_email_domain} college email addresses are allowed to sign up. "
                "Personal emails (like Gmail or Yahoo) are blocked."
            ),
        )

    clean_usn = normalize_usn(payload.usn)
    if not is_valid_college_usn(clean_usn):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid {settings.college_short_name} Roll No. / USN format. "
                "Expected format like 24R01A67A2 (JNTUH) or 1CR22CS001 (VTU)."
            ),
        )

    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this college email already exists. Please sign in.",
        )

    existing_usn = db.query(User).filter(User.usn == clean_usn).first()
    if existing_usn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"USN {clean_usn} is already registered to another account.",
        )

    # Verify against official CMRIT Placement Cell Verified Student Roster
    roster_match = (
        db.query(VerifiedStudentRoster)
        .filter(
            VerifiedStudentRoster.email == normalized_email,
            VerifiedStudentRoster.usn == clean_usn,
        )
        .first()
    )

    if roster_match:
        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip(),
            usn=clean_usn,
            password_hash=hash_password(payload.password),
            role="student",
            account_status="active",
            college_email=normalized_email,
            college_name=settings.college_short_name,
            college_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(user.id, user.email, user.role)
        return AuthResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
            requires_officer_approval=False,
            message=f"Verified against {settings.college_short_name} student roster. Welcome!",
        )

    # Not on official roster yet -> hold as pending Placement Officer verification
    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        usn=clean_usn,
        password_hash=hash_password(payload.password),
        role="student",
        account_status="pending",
        college_email=normalized_email,
        college_name=settings.college_short_name,
        college_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return AuthResponse(
        access_token=None,
        user=UserResponse.model_validate(user),
        requires_officer_approval=True,
        message=(
            f"Your email & USN ({clean_usn}) are not on the pre-verified {settings.college_short_name} "
            "student roster yet. Your signup has been sent to the Placement Officer for verification before you can sign in."
        ),
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    if not is_allowed_college_email(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only @{settings.allowed_email_domain} college email addresses are permitted.",
        )

    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid college email or password.",
        )

    if user.account_status == "pending":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Your {settings.college_short_name} student account ({user.usn or user.email}) is pending "
                "Placement Officer verification. Only verified CMRIT students can sign in."
            ),
        )
    if user.account_status == "rejected":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your verification request was declined by the {settings.college_short_name} Placement Cell.",
        )

    token = create_access_token(user.id, user.email, user.role)
    return AuthResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
