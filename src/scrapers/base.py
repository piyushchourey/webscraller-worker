"""Base scraper interface and utilities."""
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ScraperContentType(Enum):
    """Content types that can be scraped."""
    HTML = "html"
    PDF = "pdf"
    VIDEO = "video"
    IMAGE = "image"
    DOCUMENT = "document"
    UNKNOWN = "unknown"


@dataclass
class ScrapedData:
    """Container for scraped data."""
    url: str
    content_type: ScraperContentType
    title: Optional[str] = None
    text_content: Optional[str] = None
    raw_content: Optional[bytes] = None
    metadata: Optional[Dict[str, Any]] = None
    internal_links: Optional[List[str]] = None
    external_links: Optional[List[str]] = None
    images: Optional[List[str]] = None
    videos: Optional[List[str]] = None
    documents: Optional[List[str]] = None
    language: Optional[str] = None
    success: bool = True
    error: Optional[str] = None


class BaseScraper(ABC):
    """Base class for all scrapers."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize scraper.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def can_handle(self, url: str, content_type: Optional[str] = None) -> bool:
        """
        Check if this scraper can handle the given URL/content type.
        
        Args:
            url: URL to scrape
            content_type: Optional content type hint
            
        Returns:
            bool: True if this scraper can handle the content
        """
        pass
    
    @abstractmethod
    def scrape(self, url: str) -> ScrapedData:
        """
        Scrape content from URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            ScrapedData: Scraped data
        """
        pass
    
    @abstractmethod
    def extract_links(self, scraped_data: ScrapedData) -> List[str]:
        """
        Extract links from scraped content.
        
        Args:
            scraped_data: Previously scraped data
            
        Returns:
            List[str]: List of discovered URLs
        """
        pass
