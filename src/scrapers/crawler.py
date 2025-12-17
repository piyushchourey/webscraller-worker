"""Recursive web crawler implementation."""
import logging
from typing import List, Set, Optional, Dict, Any
from urllib.parse import urlparse, urljoin
from collections import deque
from dataclasses import dataclass

from src.scrapers.base import BaseScraper, ScrapedData
from src.scrapers.html_scraper import HTMLScraper
from src.scrapers.pdf_scraper import PDFScraper
from src.scrapers.video_scraper import VideoScraper

logger = logging.getLogger(__name__)


@dataclass
class CrawlResult:
    """Result of a crawl operation."""
    url: str
    scraped_data: ScrapedData
    depth: int
    parent_url: Optional[str] = None
    discovered_urls: List[str] = None
    
    def __post_init__(self):
        if self.discovered_urls is None:
            self.discovered_urls = []


class RecursiveCrawler:
    """Recursive web crawler with depth control."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize recursive crawler.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.max_depth = config.get('max_depth', 3)
        self.respect_robots = config.get('respect_robots_txt', True)
        
        # Initialize scrapers
        self.scrapers: List[BaseScraper] = [
            VideoScraper(config),  # Check videos first (YouTube URLs)
            PDFScraper(config),
            HTMLScraper(config),   # HTML as fallback for most URLs
        ]
        
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def crawl(
        self,
        start_url: str,
        max_depth: Optional[int] = None,
        url_filter: Optional[callable] = None
    ) -> List[CrawlResult]:
        """
        Crawl website recursively starting from start_url.
        
        Args:
            start_url: Starting URL for crawl
            max_depth: Maximum crawl depth (overrides config)
            url_filter: Optional function to filter URLs (returns True to include)
            
        Returns:
            List[CrawlResult]: List of crawl results
        """
        max_depth = max_depth or self.max_depth
        
        # Track visited URLs and results
        visited: Set[str] = set()
        results: List[CrawlResult] = []
        
        # Queue: (url, depth, parent_url)
        queue = deque([(start_url, 0, None)])
        
        self.logger.info(f"Starting crawl from {start_url} (max_depth={max_depth})")
        
        while queue:
            current_url, current_depth, parent_url = queue.popleft()
            
            # Skip if already visited
            if current_url in visited:
                continue
            
            # Skip if depth exceeded
            if current_depth > max_depth:
                continue
            
            # Apply URL filter
            if url_filter and not url_filter(current_url):
                self.logger.debug(f"URL filtered out: {current_url}")
                continue
            
            # Mark as visited
            visited.add(current_url)
            
            # Find appropriate scraper
            scraper = self._get_scraper(current_url)
            if not scraper:
                self.logger.warning(f"No scraper available for {current_url}")
                continue
            
            # Scrape the URL
            self.logger.info(f"Crawling [{current_depth}/{max_depth}]: {current_url}")
            scraped_data = scraper.scrape(current_url)
            
            # Extract discovered URLs
            discovered_urls = []
            if scraped_data.success and current_depth < max_depth:
                discovered_urls = scraper.extract_links(scraped_data)
                
                # Filter URLs to same domain (optional)
                if self.config.get('same_domain_only', True):
                    discovered_urls = self._filter_same_domain(current_url, discovered_urls)
                
                # Add to queue
                for url in discovered_urls:
                    if url not in visited:
                        queue.append((url, current_depth + 1, current_url))
            
            # Store result
            result = CrawlResult(
                url=current_url,
                scraped_data=scraped_data,
                depth=current_depth,
                parent_url=parent_url,
                discovered_urls=discovered_urls
            )
            results.append(result)
            
            self.logger.info(
                f"Crawled {current_url}: success={scraped_data.success}, "
                f"discovered={len(discovered_urls)} URLs"
            )
        
        self.logger.info(f"Crawl completed. Visited {len(visited)} URLs, collected {len(results)} results")
        return results
    
    def _get_scraper(self, url: str) -> Optional[BaseScraper]:
        """Get appropriate scraper for URL."""
        for scraper in self.scrapers:
            if scraper.can_handle(url):
                return scraper
        return None
    
    def _filter_same_domain(self, base_url: str, urls: List[str]) -> List[str]:
        """Filter URLs to keep only same domain."""
        base_domain = urlparse(base_url).netloc
        filtered = []
        
        for url in urls:
            if urlparse(url).netloc == base_domain:
                filtered.append(url)
        
        return filtered
    
    def create_domain_filter(self, allowed_domains: List[str]) -> callable:
        """
        Create a URL filter that only allows specific domains.
        
        Args:
            allowed_domains: List of allowed domain names
            
        Returns:
            callable: Filter function
        """
        def filter_func(url: str) -> bool:
            domain = urlparse(url).netloc
            return any(allowed_domain in domain for allowed_domain in allowed_domains)
        
        return filter_func
    
    def create_pattern_filter(self, include_patterns: List[str], exclude_patterns: List[str] = None) -> callable:
        """
        Create a URL filter based on include/exclude patterns.
        
        Args:
            include_patterns: URL patterns to include
            exclude_patterns: URL patterns to exclude
            
        Returns:
            callable: Filter function
        """
        exclude_patterns = exclude_patterns or []
        
        def filter_func(url: str) -> bool:
            # Check exclude patterns first
            for pattern in exclude_patterns:
                if pattern in url:
                    return False
            
            # Check include patterns
            if not include_patterns:
                return True
            
            for pattern in include_patterns:
                if pattern in url:
                    return True
            
            return False
        
        return filter_func
