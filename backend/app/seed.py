from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import settings
from app.models import (
    CampusAlert,
    CommunityReview,
    Company,
    OpportunityCheck,
    User,
    VerifiedStudentRoster,
)


def normalize_company_name(name: str) -> str:
    return " ".join(name.lower().strip().split())


def seed_database(db: Session) -> None:
    domain = settings.allowed_email_domain.strip().lower().lstrip("@") or "cmrit.ac.in"
    college = settings.college_short_name or "CMRIT"

    # Seed Verified CMRIT Student Roster if empty (safe even on existing DBs)
    if db.query(VerifiedStudentRoster).count() == 0:
        roster_entries = [
            VerifiedStudentRoster(
                email=f"student@{domain}",
                usn="1CR22CS000",
                full_name="Aarav Nair",
                department="CSE",
            ),
            VerifiedStudentRoster(
                email=f"ananya.cs@{domain}",
                usn="1CR22CS012",
                full_name="Ananya Rao",
                department="CSE",
            ),
            VerifiedStudentRoster(
                email=f"rahul.1cr22cs001@{domain}",
                usn="1CR22CS001",
                full_name="Rahul Sharma",
                department="CSE",
            ),
            VerifiedStudentRoster(
                email=f"sneha.1cr22is015@{domain}",
                usn="1CR22IS015",
                full_name="Sneha Reddy",
                department="ISE",
            ),
            VerifiedStudentRoster(
                email=f"test.demo@{domain}",
                usn="1CR23CS042",
                full_name="Demo CMRIT Student",
                department="CSE",
            ),
        ]
        db.add_all(roster_entries)
        db.commit()

    if db.query(User).count() > 0:
        return

    demo_student = User(
        email=f"student@{domain}",
        full_name="Aarav Nair",
        usn="1CR22CS000",
        password_hash=hash_password("Demo@2026"),
        role="student",
        account_status="active",
        college_email=f"student@{domain}",
        college_name=college,
        college_verified=True,
    )
    demo_student_2 = User(
        email=f"ananya.cs@{domain}",
        full_name="Ananya Rao",
        usn="1CR22CS012",
        password_hash=hash_password("Demo@2026"),
        role="student",
        account_status="active",
        college_email=f"ananya.cs@{domain}",
        college_name=college,
        college_verified=True,
    )
    pending_student = User(
        email=f"unverified.applicant@{domain}",
        full_name="Kiran Kumar",
        usn="1CR22EC088",
        password_hash=hash_password("Demo@2026"),
        role="student",
        account_status="pending",
        college_email=f"unverified.applicant@{domain}",
        college_name=college,
        college_verified=False,
    )
    demo_officer = User(
        email=f"officer@{domain}",
        full_name="Prof. Rajesh Kulkarni (Placement Officer)",
        usn="CMRIT-PO1",
        password_hash=hash_password("Demo@2026"),
        role="officer",
        account_status="active",
        college_email=f"officer@{domain}",
        college_name=college,
        college_verified=True,
    )
    db.add_all([demo_student, demo_student_2, pending_student, demo_officer])
    db.flush()

    companies = [
        Company(
            name="Zoho Corporation",
            normalized_name="zoho corporation",
            domain="zoho.com",
            website_url="https://www.zoho.com/careers",
            industry="SaaS & Enterprise Software",
            trust_status="verified",
            domain_age_days=9800,
            is_verified_entity=True,
            verified_by_college=True,
            verified_note=f"Campus Hiring Partner ({college} Placement Cell)",
        ),
        Company(
            name="Razorpay",
            normalized_name="razorpay",
            domain="razorpay.com",
            website_url="https://razorpay.com/jobs",
            industry="FinTech",
            trust_status="verified",
            domain_age_days=4300,
            is_verified_entity=True,
            verified_by_college=True,
            verified_note=f"Verified Engineering Recruiter ({college})",
        ),
        Company(
            name="Tata Consultancy Services",
            normalized_name="tata consultancy services",
            domain="tcs.com",
            website_url="https://www.tcs.com/careers",
            industry="IT Services",
            trust_status="verified",
            domain_age_days=10400,
            is_verified_entity=True,
            verified_by_college=True,
            verified_note=f"Annual Campus Placement Drive Partner ({college})",
        ),
        Company(
            name="BharatInternSkill Hub",
            normalized_name="bharatinternskill hub",
            domain="bharatinternskill.xyz",
            website_url="https://bharatinternskill.xyz",
            industry="Unverified EdTech / Internship Portal",
            trust_status="flagged",
            domain_age_days=19,
            is_verified_entity=False,
            verified_by_college=False,
        ),
        Company(
            name="Apex Tech Solutions India",
            normalized_name="apex tech solutions india",
            domain="apextech-careers.shop",
            website_url="https://apextech-careers.shop",
            industry="IT Staffing",
            trust_status="flagged",
            domain_age_days=12,
            is_verified_entity=False,
            verified_by_college=False,
        ),
        Company(
            name="CodeNova Labs",
            normalized_name="codenova labs",
            domain="codenovalabs.in",
            website_url="https://codenovalabs.in",
            industry="Software Development",
            trust_status="caution",
            domain_age_days=145,
            is_verified_entity=False,
            verified_by_college=False,
        ),
    ]
    db.add_all(companies)
    db.flush()

    company_map = {c.normalized_name: c for c in companies}

    reviews = [
        # Approved reviews
        CommunityReview(
            user_id=demo_student.id,
            company_id=company_map["bharatinternskill hub"].id,
            company_name="BharatInternSkill Hub",
            normalized_company_name="bharatinternskill hub",
            opportunity_title="Web Development Virtual Internship",
            opportunity_url="https://bharatinternskill.xyz/apply",
            verdict="scam",
            rating=1,
            asked_for_fee=True,
            fee_amount_inr=499,
            role_location="Remote (India)",
            comment=(
                "Received an instant 'Offer Letter' on WhatsApp without any interview and was asked "
                "for Rs 499 via UPI for certificate & portal activation. Group stopped replying after payment."
            ),
            helpful_count=42,
            status="approved",
            moderated_by=demo_officer.id,
        ),
        CommunityReview(
            user_id=demo_student_2.id,
            company_id=company_map["apex tech solutions india"].id,
            company_name="Apex Tech Solutions India",
            normalized_company_name="apex tech solutions india",
            opportunity_title="Graduate Software Trainee - Direct Joining",
            verdict="scam",
            rating=1,
            asked_for_fee=True,
            fee_amount_inr=2500,
            role_location="Bengaluru / WFH",
            comment=(
                "Promised Rs 48,000/month WFH with zero coding test. HR contacted from @gmail.com and asked "
                "for Rs 2,500 laptop courier & onboarding kit fee."
            ),
            helpful_count=35,
            status="approved",
            moderated_by=demo_officer.id,
        ),
        CommunityReview(
            user_id=demo_student.id,
            company_id=company_map["zoho corporation"].id,
            company_name="Zoho Corporation",
            normalized_company_name="zoho corporation",
            opportunity_title="Software Developer Intern",
            opportunity_url="https://www.zoho.com/careers",
            verdict="legit",
            rating=5,
            asked_for_fee=False,
            role_location="Chennai",
            comment=(
                "Applied through campus drive and Zoho's official careers page. Three proper rounds: "
                "aptitude, coding, and technical interview. Zero fees charged."
            ),
            helpful_count=18,
            status="approved",
            moderated_by=demo_officer.id,
        ),
        CommunityReview(
            user_id=demo_student_2.id,
            company_id=company_map["razorpay"].id,
            company_name="Razorpay",
            normalized_company_name="razorpay",
            opportunity_title="Backend Engineering Intern",
            opportunity_url="https://razorpay.com/jobs",
            verdict="legit",
            rating=5,
            asked_for_fee=False,
            role_location="Bengaluru",
            comment=(
                "All emails came from @razorpay.com. Completed HackerRank test and 2 engineering interviews. "
                "Stipend credited on time."
            ),
            helpful_count=24,
            status="approved",
            moderated_by=demo_officer.id,
        ),
        # Pending reviews awaiting Placement Officer moderation
        CommunityReview(
            user_id=demo_student.id,
            company_id=company_map["codenova labs"].id,
            company_name="CodeNova Labs",
            normalized_company_name="codenova labs",
            opportunity_title="Frontend React Intern",
            verdict="suspicious",
            rating=2,
            asked_for_fee=False,
            role_location="Remote",
            comment=(
                "No registration fee demanded, but they asked for 2 weeks of unpaid 'evaluation' work "
                "building production dashboards without issuing an official offer letter."
            ),
            helpful_count=0,
            status="pending",
        ),
        CommunityReview(
            user_id=demo_student_2.id,
            company_id=company_map["bharatinternskill hub"].id,
            company_name="BharatInternSkill Hub",
            normalized_company_name="bharatinternskill hub",
            opportunity_title="Python Data Science Intern",
            verdict="scam",
            rating=1,
            asked_for_fee=True,
            fee_amount_inr=999,
            role_location="Remote",
            comment=(
                "Same WhatsApp-only recruiter asked for Rs 999 refundable security deposit within 2 hours "
                "or seat cancellation. Offer PDF had multiple spelling mistakes."
            ),
            helpful_count=0,
            status="pending",
        ),
    ]
    db.add_all(reviews)

    # Campus Scam Alerts posted by Placement Officer
    alerts = [
        CampusAlert(
            title="Advisory: Fake 'TCS / Infosys Direct Joining' WhatsApp Offers Asking ₹1,999 Security Deposit",
            message=(
                f"{college} Placement Cell has received reports of scammers impersonating IT MNC recruiters "
                "using Gmail/Yahoo IDs and demanding UPI payments for laptop kits or verification. "
                "Official campus recruiters NEVER charge registration or security deposit fees."
            ),
            severity="high",
            is_active=True,
            created_by=demo_officer.id,
        ),
        CampusAlert(
            title="Verify Paid Internship Certificate Portals Before Paying",
            message=(
                "Several unverified portals promise guaranteed remote internships for ₹499–₹999 portal fees. "
                "Use ScamShield and check our Verified Recruiters list before making any payment."
            ),
            severity="medium",
            is_active=True,
            created_by=demo_officer.id,
        ),
    ]
    db.add_all(alerts)

    # Seeded sample opportunity checks (anonymized)
    sample_check = OpportunityCheck(
        user_id=demo_student.id,
        company_id=company_map["bharatinternskill hub"].id,
        company_name="BharatInternSkill Hub",
        job_url="https://bharatinternskill.xyz/apply",
        recruiter_email="hr.bharatintern@gmail.com",
        recruiter_phone="+91 98XXXXXX10",
        job_text=(
            "CONGRADULATIONS! You are selected directly without interview for Web Dev Internship. "
            "Stipend Rs 35,000 per month part time from mobile. Pay Rs 499 registration fee via UPI "
            "within 2 hours to confirm your seat or offer expires tonight. Contact only on WhatsApp."
        ),
        risk_score=94.0,
        risk_label="High Risk",
        ml_score=96.0,
        rule_score=95.0,
        community_score=95.0,
        verification_score=88.0,
        red_flags_json=[],
        verification_details_json={},
    )
    db.add(sample_check)
    db.commit()
