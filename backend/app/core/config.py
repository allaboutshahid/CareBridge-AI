from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./carebridge.db"
    secret_key: str = "dev-only-change-me"
    access_token_minutes: int = 60
    upload_dir: str = "./uploads"
    max_upload_mb: int = 10
    cors_origins: str = "http://localhost:3000"
    llm_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"
    tesseract_cmd: str = ""  # full path to tesseract.exe if it is not on PATH


settings = Settings()
