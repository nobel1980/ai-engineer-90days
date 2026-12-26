from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Typed application settings loaded from environment variables or .env."""

    app_name: str = "Manpower ERP Candidate Intake API"
    app_env: str = "development"
    default_agency_tenant: str = "agency_dhaka_01"
    min_candidate_age: int = 21
    max_candidate_age: int = 55

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ERP_",
        extra="ignore",
    )


settings = AppSettings()
