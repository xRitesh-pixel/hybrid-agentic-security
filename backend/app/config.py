import os
from dataclasses import dataclass, field
from pathlib import Path


def _csv_values(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Hybrid Agentic Security")
    database_url: str = os.getenv(
        "DATABASE_URL", "sqlite:///./security_assessment.db"
    )
    storage_root: Path = field(
        default_factory=lambda: Path(
            os.getenv(
                "STORAGE_ROOT",
                str(Path(__file__).resolve().parents[2] / "storage"),
            )
        )
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _csv_values(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            )
        )
    )
    assessment_model: str = os.getenv(
        "ASSESSMENT_MODEL", "qwen2.5-coder:1.5b"
    )
    assessment_timeout_seconds: int = int(
        os.getenv("ASSESSMENT_TIMEOUT_SECONDS", "180")
    )
    verification_docker_image: str = os.getenv(
        "VERIFICATION_DOCKER_IMAGE", "hybrid-agentic-security-verifier:1"
    )


settings = Settings()
