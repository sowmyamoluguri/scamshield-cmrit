import hashlib
import re
from abc import ABC, abstractmethod
from typing import Optional
from urllib.parse import urlparse

import requests

from app.config import settings
from app.schemas import CompanyVerificationResult


FREE_EMAIL_PROVIDERS = {
    "gmail.com",
    "yahoo.com",
    "yahoo.co.in",
    "rediffmail.com",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "proton.me",
    "protonmail.com",
    "icloud.com",
}

SUSPICIOUS_TLDS = {".xyz", ".top", ".shop", ".click", ".buzz", ".work", ".loan", ".tk", ".ml"}

TRUSTED_INDIAN_AND_GLOBAL_DOMAINS: dict[str, dict] = {
    "tcs.com": {"age_days": 10400, "brand": "Tata Consultancy Services"},
    "infosys.com": {"age_days": 10200, "brand": "Infosys"},
    "wipro.com": {"age_days": 10100, "brand": "Wipro"},
    "hcltech.com": {"age_days": 8400, "brand": "HCLTech"},
    "techmahindra.com": {"age_days": 7300, "brand": "Tech Mahindra"},
    "zoho.com": {"age_days": 9800, "brand": "Zoho Corporation"},
    "razorpay.com": {"age_days": 4300, "brand": "Razorpay"},
    "flipkart.com": {"age_days": 6900, "brand": "Flipkart"},
    "swiggy.com": {"age_days": 4500, "brand": "Swiggy"},
    "zomato.com": {"age_days": 5800, "brand": "Zomato"},
    "phonepe.com": {"age_days": 4100, "brand": "PhonePe"},
    "zerodha.com": {"age_days": 5900, "brand": "Zerodha"},
    "freshworks.com": {"age_days": 5400, "brand": "Freshworks"},
    "browserstack.com": {"age_days": 5400, "brand": "BrowserStack"},
    "postman.com": {"age_days": 4400, "brand": "Postman"},
    "cred.club": {"age_days": 2900, "brand": "CRED"},
    "google.com": {"age_days": 10500, "brand": "Google"},
    "microsoft.com": {"age_days": 10800, "brand": "Microsoft"},
    "amazon.com": {"age_days": 11000, "brand": "Amazon"},
    "amazon.in": {"age_days": 6500, "brand": "Amazon India"},
    "atlassian.com": {"age_days": 8700, "brand": "Atlassian"},
    "accenture.com": {"age_days": 10200, "brand": "Accenture"},
    "deloitte.com": {"age_days": 10600, "brand": "Deloitte"},
    "internshala.com": {"age_days": 5800, "brand": "Internshala"},
    "naukri.com": {"age_days": 9800, "brand": "Naukri"},
}

LOOKALIKE_BRAND_KEYWORDS = (
    "tcs",
    "infosys",
    "wipro",
    "accenture",
    "flipkart",
    "amazon",
    "google",
    "microsoft",
    "razorpay",
    "zoho",
    "cognizant",
    "capgemini",
)


def extract_domain(url_or_domain: Optional[str]) -> Optional[str]:
    if not url_or_domain or not url_or_domain.strip():
        return None
    raw = url_or_domain.strip().lower()
    if "@" in raw and "://" not in raw:
        return raw.split("@")[-1].strip()
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.netloc or parsed.path.split("/")[0]).split(":")[0]
    host = host.removeprefix("www.").strip()
    return host or None


def root_domain(domain: Optional[str]) -> Optional[str]:
    if not domain:
        return None
    parts = domain.split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "ac", "edu", "org", "gov", "net"} and parts[-1] == "in":
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return domain


class CompanyVerificationProvider(ABC):
    """Pluggable interface for WHOIS, DNS, and corporate domain verification."""

    provider_name: str = "base"

    @abstractmethod
    def verify(
        self,
        company_name: Optional[str] = None,
        job_url: Optional[str] = None,
        recruiter_email: Optional[str] = None,
    ) -> CompanyVerificationResult:
        """Verify company presence, WHOIS domain age, and email/website alignment."""


class MockVerificationProvider(CompanyVerificationProvider):
    """
    Deterministic mock implementation simulating WHOIS domain age & website checks.
    Replace or extend with LiveVerificationProvider when external WHOIS/DNS API keys are configured.
    """

    provider_name = "mock-whois-v1"

    def verify(
        self,
        company_name: Optional[str] = None,
        job_url: Optional[str] = None,
        recruiter_email: Optional[str] = None,
    ) -> CompanyVerificationResult:
        url_domain = extract_domain(job_url)
        email_domain = extract_domain(recruiter_email) if recruiter_email and "@" in recruiter_email else None

        is_free_email = bool(email_domain and email_domain in FREE_EMAIL_PROVIDERS)
        primary_domain = url_domain or (email_domain if email_domain and not is_free_email else None)

        notes: list[str] = []
        risk_points = 0.0

        website_present = bool(url_domain)
        website_reachable = False
        domain_age_days: Optional[int] = None
        email_matches: Optional[bool] = None
        is_lookalike = False

        if not website_present:
            risk_points += 24
            notes.append("No official company website or job posting URL provided.")

        if primary_domain:
            primary_root = root_domain(primary_domain)
            if primary_root in TRUSTED_INDIAN_AND_GLOBAL_DOMAINS:
                info = TRUSTED_INDIAN_AND_GLOBAL_DOMAINS[primary_root]
                domain_age_days = info["age_days"]
                website_reachable = True
                notes.append(f"Recognized established domain '{primary_root}' ({domain_age_days}+ days old).")
            else:
                # Check lookalike impersonation (e.g. tcs-careers-india.xyz, infosys-hr.com)
                is_lookalike = any(
                    brand in primary_domain and primary_root not in TRUSTED_INDIAN_AND_GLOBAL_DOMAINS
                    for brand in LOOKALIKE_BRAND_KEYWORDS
                )
                has_suspicious_tld = any(primary_domain.endswith(tld) for tld in SUSPICIOUS_TLDS)
                has_scam_terms = bool(
                    re.search(r"(career|hire|hiring|job|intern|hr|offer|onboarding|skill)", primary_domain)
                    and "-" in primary_domain
                )

                if is_lookalike or has_suspicious_tld or has_scam_terms:
                    digest = int(hashlib.sha256(primary_domain.encode()).hexdigest()[:4], 16)
                    domain_age_days = 7 + (digest % 38)  # 7..44 days old
                    website_reachable = not has_suspicious_tld
                    risk_points += 38 if is_lookalike else 28
                    if is_lookalike:
                        notes.append(
                            f"Domain '{primary_domain}' mimics a well-known brand name (possible typosquatting)."
                        )
                    if has_suspicious_tld:
                        notes.append(f"Domain uses a high-abuse TLD ({primary_domain.split('.')[-1]}).")
                    notes.append(f"WHOIS check (simulated): newly registered domain (~{domain_age_days} days old).")
                else:
                    digest = int(hashlib.sha256(primary_domain.encode()).hexdigest()[:4], 16)
                    domain_age_days = 240 + (digest % 2200)
                    website_reachable = True
                    risk_points += 10
                    notes.append(f"WHOIS check (simulated): domain age ~{domain_age_days} days.")
        else:
            risk_points += 18

        if is_free_email:
            risk_points += 30
            notes.append(f"Recruiter email uses free webmail '{email_domain}' instead of a corporate domain.")

        if url_domain and email_domain:
            if is_free_email:
                email_matches = False
            else:
                email_matches = root_domain(url_domain) == root_domain(email_domain)
                if not email_matches:
                    risk_points += 24
                    notes.append(
                        f"Email domain '{email_domain}' does not match website domain '{url_domain}'."
                    )
                else:
                    notes.append("Recruiter email domain matches official website domain.")
        elif company_name and email_domain and not is_free_email:
            clean_company = re.sub(r"[^a-z0-9]", "", company_name.lower())
            clean_domain = re.sub(r"[^a-z0-9]", "", (root_domain(email_domain) or "").split(".")[0])
            if clean_company and clean_domain and (clean_domain in clean_company or clean_company[:5] in clean_domain):
                email_matches = True
                notes.append("Corporate email domain aligns with company name.")

        risk_points = min(100.0, max(0.0, risk_points))

        if is_lookalike or risk_points >= 60:
            trust_indicator = "High Risk"
        elif risk_points <= 15 and primary_domain and (domain_age_days or 0) >= 365 and not is_free_email:
            trust_indicator = "Verified"
        elif risk_points <= 38:
            trust_indicator = "Caution"
        else:
            trust_indicator = "Unverified"

        summary_map = {
            "Verified": "Domain history and recruiter email match an established organization.",
            "Caution": "Limited verification signals; verify the role on the company's official career portal.",
            "Unverified": "Missing official corporate domain or recruiter uses personal webmail.",
            "High Risk": "Strong domain impersonation, newly registered URL, or identity mismatch detected.",
        }

        return CompanyVerificationResult(
            provider_name=self.provider_name,
            domain=primary_domain,
            website_present=website_present,
            website_reachable=website_reachable,
            domain_age_days=domain_age_days,
            email_domain_matches_website=email_matches,
            is_free_email_provider=is_free_email,
            is_lookalike_domain=is_lookalike,
            trust_indicator=trust_indicator,
            verification_risk_score=round(risk_points, 1),
            summary=summary_map[trust_indicator],
            notes=notes,
        )


class LiveVerificationProvider(CompanyVerificationProvider):
    """
    Production-ready skeleton that performs live HTTP reachability checks and can be wired to
    RDAP/WHOIS APIs (e.g. rdap.org). Falls back safely on network timeouts.
    """

    provider_name = "live-rdap-http-v1"

    def __init__(self) -> None:
        self._fallback = MockVerificationProvider()

    def verify(
        self,
        company_name: Optional[str] = None,
        job_url: Optional[str] = None,
        recruiter_email: Optional[str] = None,
    ) -> CompanyVerificationResult:
        result = self._fallback.verify(company_name=company_name, job_url=job_url, recruiter_email=recruiter_email)
        result.provider_name = self.provider_name
        if job_url:
            target = job_url if "://" in job_url else f"https://{job_url}"
            try:
                resp = requests.head(target, timeout=3.0, allow_redirects=True)
                result.website_reachable = resp.status_code < 400
                result.notes.append(f"Live HTTP check returned status {resp.status_code}.")
            except requests.RequestException:
                result.website_reachable = False
                result.notes.append("Live HTTP reachability check timed out or failed.")
        return result


def get_verification_provider() -> CompanyVerificationProvider:
    if settings.verification_provider == "live":
        return LiveVerificationProvider()
    return MockVerificationProvider()
