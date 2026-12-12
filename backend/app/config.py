from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "ScamShield API"
    app_version: str = "1.2.0"
    environment: str = "development"

    database_url: str = f"sqlite:///{(BASE_DIR / 'scamshield.db').as_posix()}"

    jwt_secret_key: str = "scamshield-dev-secret-change-in-production-9f8e7d6c5b4a"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Campus prototype settings
    allowed_email_domain: str = "cmrit.ac.in"
    college_short_name: str = "CMRIT"

    # AI / LLM provider settings (mock by default when no key is set)
    llm_provider: str = "mock"  # "mock" | "gemini" | "claude"
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    llm_timeout_seconds: float = 8.0

    # Configurable score blending weights
    weight_rules: float = 0.30
    weight_ml: float = 0.25
    weight_ai: float = 0.20
    weight_verification: float = 0.15
    weight_community: float = 0.10

    red_flags_config_path: str = str(BASE_DIR / "config" / "red_flags.yaml")
    model_artifact_path: str = str(BASE_DIR / "artifacts" / "scam_classifier.joblib")
    verification_provider: str = "mock"  # "mock" | "live"

    cors_origins: str = (
        "https://scamshield-cmrit.vercel.app,http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:8080"
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]
        if "https://scamshield-cmrit.vercel.app" not in origins:
            origins.append("https://scamshield-cmrit.vercel.app")
        return origins


settings = Settings()
