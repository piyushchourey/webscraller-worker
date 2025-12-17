"""Configuration settings for the web scraper worker service."""
import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Database configuration."""
    
    model_config = SettingsConfigDict(
        env_prefix='DB_', 
        case_sensitive=False,
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore'
    )
    
    host: str = Field(default="localhost", description="Database host")
    port: int = Field(default=5432, description="Database port")
    name: str = Field(default="scraper.db", description="Database name")
    user: str = Field(default="postgres", description="Database user")
    password: str = Field(default="", description="Database password")
    
    @property
    def url(self) -> str:
        """Generate database connection URL."""
        from urllib.parse import quote_plus
        # Use SQLite if DB_NAME ends with .db, otherwise PostgreSQL
        if self.name.endswith('.db'):
            return f"sqlite:///{self.name}"
        # URL-encode password to handle special characters
        encoded_password = quote_plus(self.password) if self.password else ""
        return f"postgresql://{self.user}:{encoded_password}@{self.host}:{self.port}/{self.name}"


class ScraperSettings(BaseSettings):
    """Web scraper configuration."""
    
    model_config = SettingsConfigDict(env_prefix='SCRAPER_', case_sensitive=False, extra='ignore')
    
    max_depth: int = Field(default=3, description="Maximum recursion depth")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    delay_between_requests: float = Field(default=1.0, description="Delay between requests in seconds")
    user_agent: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        description="User agent string"
    )
    respect_robots_txt: bool = Field(default=True, description="Respect robots.txt")
    max_concurrent_requests: int = Field(default=5, description="Max concurrent requests")


class VectorStoreSettings(BaseSettings):
    """Vector-store integration settings.

    This worker can optionally create vector stores by calling local functions in
    `src/new_LLM_Server/createVector.py` (no HTTP endpoints).
    """

    model_config = SettingsConfigDict(
        env_prefix="VECTOR_STORE_",
        case_sensitive=False,
        extra="ignore",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    enabled: bool = Field(default=False, description="Enable external vector-store creation calls")
    required: bool = Field(default=False, description="Fail URL processing if vector-store creation fails")
    chunk_size: int = Field(default=1000, description="Chunk size used when vectorizing text")
    chunk_overlap: int = Field(default=100, description="Chunk overlap used when vectorizing text")


class WorkerSettings(BaseSettings):
    """Worker service configuration."""
    
    model_config = SettingsConfigDict(env_prefix='WORKER_', case_sensitive=False, extra='ignore')
    
    check_interval: int = Field(default=300, description="Check interval in seconds (default 5 min)")
    batch_size: int = Field(default=10, description="Number of URLs to process per batch")
    max_workers: int = Field(default=3, description="Maximum concurrent workers")
    enable_pdf_processing: bool = Field(default=True, description="Enable PDF processing")
    enable_video_processing: bool = Field(default=False, description="Enable video processing")


class LoggingSettings(BaseSettings):
    """Logging configuration."""
    
    model_config = SettingsConfigDict(env_prefix='LOG_', case_sensitive=False, extra='ignore')
    
    level: str = Field(default="INFO", description="Log level (DEBUG, INFO, WARNING, ERROR)")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )
    file: Optional[str] = Field(default="logs/worker.log", description="Log file path")
    max_bytes: int = Field(default=10485760, description="Max log file size (10MB)")
    backup_count: int = Field(default=5, description="Number of backup log files")


class Settings(BaseSettings):
    """Main application settings."""
    
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'  # Ignore extra fields from .env
    )
    
    # Environment
    environment: str = Field(default="development", description="Environment (development, production)")
    debug: bool = Field(default=False, description="Debug mode")
    
    # Sub-settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    scraper: ScraperSettings = Field(default_factory=ScraperSettings)
    vector_store: VectorStoreSettings = Field(default_factory=VectorStoreSettings)
    worker: WorkerSettings = Field(default_factory=WorkerSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


# Singleton settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# Export
__all__ = ['Settings', 'get_settings']
