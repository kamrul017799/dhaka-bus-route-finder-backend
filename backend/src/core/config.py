from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings, loaded from the .env file."""

    app_name: str = "Dhaka Bus Route Finder API"
    database_url: str
    fare_per_km: float = 2.70
    min_fare: int = 10

    # Login (JWT)
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Frontend addresses allowed to call the API (comma-separated)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()