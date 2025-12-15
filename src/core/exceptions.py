"""Exception classes for the application."""


class ScraperException(Exception):
    """Base exception for scraper errors."""
    pass


class DatabaseException(Exception):
    """Base exception for database errors."""
    pass


class EmbeddingException(Exception):
    """Base exception for embedding errors."""
    pass


class LLMException(Exception):
    """Base exception for LLM errors."""
    pass


class WorkerException(Exception):
    """Base exception for worker errors."""
    pass


class ConfigurationException(Exception):
    """Base exception for configuration errors."""
    pass


# Export
__all__ = [
    'ScraperException',
    'DatabaseException',
    'EmbeddingException',
    'LLMException',
    'WorkerException',
    'ConfigurationException'
]
