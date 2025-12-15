"""Logging configuration."""
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config.settings import get_settings


def setup_logging():
    """Setup application logging."""
    settings = get_settings()
    log_config = settings.logging
    
    # Create logs directory if it doesn't exist
    if log_config.file:
        log_dir = Path(log_config.file).parent
        log_dir.mkdir(parents=True, exist_ok=True)
    
    # Get log level
    log_level = getattr(logging, log_config.level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(log_config.format)
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (rotating)
    if log_config.file:
        file_handler = RotatingFileHandler(
            log_config.file,
            maxBytes=log_config.max_bytes,
            backupCount=log_config.backup_count
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Log startup message
    root_logger.info("="*60)
    root_logger.info("Web Scraper Worker Service Started")
    root_logger.info(f"Log Level: {log_config.level}")
    root_logger.info(f"Environment: {settings.environment}")
    root_logger.info("="*60)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the specified name.
    
    Args:
        name: Logger name
        
    Returns:
        logging.Logger: Logger instance
    """
    return logging.getLogger(name)


# Export
__all__ = ['setup_logging', 'get_logger']
