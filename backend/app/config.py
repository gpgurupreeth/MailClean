"""
Configuration Module
Loads and validates environment variables for the application.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application Metadata
    APP_NAME: str = "MailClean Pro"
    APP_VERSION: str = "0.1.0"
    COMPANY_NAME: str = "Mavrix Technologies"
    
    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    
    # CORS Configuration
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    
    # File Processing Limits
    MAX_FILE_SIZE_MB: int = 10
    MAX_RECORDS: int = 50000
    ALLOWED_EXTENSIONS: list[str] = [".csv", ".xlsx"]
    
    # Verification Configuration
    REQUEST_DELAY: float = 0.1  # Delay between requests in seconds
    DNS_TIMEOUT: int = 5  # DNS lookup timeout in seconds
    MX_TIMEOUT: int = 5  # MX lookup timeout in seconds
    SMTP_TIMEOUT: int = 10  # SMTP check timeout in seconds
    ENABLE_SMTP_CHECK: bool = False  # SMTP verification disabled by default
    
    # Concurrency Configuration
    MAX_WORKERS: int = 20  # ThreadPoolExecutor max workers
    
    # Job Management
    JOB_EXPIRATION_MINUTES: int = 60  # Jobs expire after 1 hour
    CLEANUP_INTERVAL_MINUTES: int = 15  # Cleanup runs every 15 minutes
    
    # Temporary File Storage
    UPLOAD_DIR: Path = Path("data/uploads")
    PROCESSED_DIR: Path = Path("data/processed")
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure directories exist
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
