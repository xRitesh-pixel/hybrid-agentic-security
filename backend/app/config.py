import os
from dataclasses import dataclass, field


def _csv_values(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Hybrid Agentic Security")
    database_url: str = os.getenv(
        "DATABASE_URL", "sqlite:///./security_assessment.db"
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _csv_values(
            os.getenv("CORS_ORIGINS", "http://localhost:5173")
        )
    )


settings = Settings()
