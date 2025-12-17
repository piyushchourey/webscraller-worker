"""HTML web scraper implementation."""
import logging
import time
from typing import Optional, List, Dict, Any
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.scrapers.base import BaseScraper, ScrapedData, ScraperContentType

logger = logging.getLogger(__name__)


class HTMLScraper(BaseScraper):
    """Scraper for HTML web pages."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize HTML scraper."""
        super().__init__(config)
        
        # Create session with retry strategy
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        """Create requests session with retry logic."""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=self.config.get('max_retries', 3),
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set headers
        session.headers.update({
            'User-Agent': self.config.get('user_agent', 'Mozilla/5.0'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        return session
    
    def can_handle(self, url: str, content_type: Optional[str] = None) -> bool:
        """Check if this scraper can handle HTML content."""
        if content_type:
            return 'html' in content_type.lower()
        
        # Check URL extension
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Exclude common non-HTML extensions
        non_html_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.mp4', '.mp3', '.zip', '.doc', '.docx']
        if any(path.endswith(ext) for ext in non_html_extensions):
            return False
        
        return True
    
    def scrape(self, url: str) -> ScrapedData:
        """
        Scrape HTML content from URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            ScrapedData: Scraped data
        """
        try:
            self.logger.info(f"Scraping HTML: {url}")
            
            # Respect delay
            time.sleep(self.config.get('delay_between_requests', 1.0))
            
            # Make request
            timeout = self.config.get('timeout', 30)
            response = self.session.get(url, timeout=timeout, allow_redirects=True)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'html' not in content_type:
                return ScrapedData(
                    url=url,
                    content_type=ScraperContentType.UNKNOWN,
                    success=False,
                    error=f"Unexpected content type: {content_type}"
                )
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract title
            title = None
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text().strip()
            
            # Remove script and style elements
            for script in soup(["script", "style", "noscript"]):
                script.decompose()
            
            # Extract text
            text_content = soup.get_text(separator=' ', strip=True)
            
            # Clean up text (remove extra whitespace)
            text_content = ' '.join(text_content.split())
            
            # Extract metadata
            metadata = self._extract_metadata(soup, response)
            
            # Extract links
            internal_links, external_links = self._extract_links(soup, url)
            
            # Extract media
            images = self._extract_images(soup, url)
            videos = self._extract_videos(soup, url)
            documents = self._extract_documents(soup, url)
            
            # Detect language
            language = self._detect_language(soup)
            
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.HTML,
                title=title,
                text_content=text_content,
                raw_content=response.content,
                metadata=metadata,
                internal_links=internal_links,
                external_links=external_links,
                images=images,
                videos=videos,
                documents=documents,
                language=language,
                success=True
            )
            
        except requests.RequestException as e:
            self.logger.error(f"Request error for {url}: {e}")
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.HTML,
                success=False,
                error=str(e)
            )
        except Exception as e:
            self.logger.error(f"Scraping error for {url}: {e}")
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.HTML,
                success=False,
                error=str(e)
            )
    
    def extract_links(self, scraped_data: ScrapedData) -> List[str]:
        """Extract all links from scraped data."""
        links = []
        if scraped_data.internal_links:
            links.extend(scraped_data.internal_links)
        if scraped_data.external_links:
            links.extend(scraped_data.external_links)
        return links
    
    def _extract_metadata(self, soup: BeautifulSoup, response: requests.Response) -> Dict[str, Any]:
        """Extract metadata from HTML."""
        metadata = {
            'status_code': response.status_code,
            'headers': dict(response.headers),
            'final_url': response.url,
        }
        
        # Meta tags
        meta_tags = {}
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property')
            content = meta.get('content')
            if name and content:
                meta_tags[name] = content
        
        if meta_tags:
            metadata['meta_tags'] = meta_tags
        
        return metadata
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> tuple:
        """Extract internal and external links."""
        internal_links = []
        external_links = []
        
        base_domain = urlparse(base_url).netloc
        
        # Social media domains to skip
        social_media_domains = [
            'instagram.com', 'www.instagram.com',
            'linkedin.com', 'www.linkedin.com',
            'facebook.com', 'www.facebook.com', 'fb.com',
            'twitter.com', 'www.twitter.com', 'x.com',
            'youtube.com', 'www.youtube.com', 'youtu.be',
            'tiktok.com', 'www.tiktok.com',
            'pinterest.com', 'www.pinterest.com',
            'snapchat.com', 'www.snapchat.com',
            'reddit.com', 'www.reddit.com',
            'whatsapp.com', 'wa.me',
            'telegram.org', 't.me',
        ]
        
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            
            # Skip empty, javascript, mailto, tel links
            if not href or href.startswith(('#', 'javascript:', 'mailto:', 'tel:')):
                continue
            
            # Make absolute URL
            absolute_url = urljoin(base_url, href)
            
            # Remove fragment
            absolute_url = absolute_url.split('#')[0]
            
            # Get link domain
            link_domain = urlparse(absolute_url).netloc
            
            # Skip social media links
            if any(social in link_domain for social in social_media_domains):
                continue
            
            # Categorize as internal or external
            if link_domain == base_domain:
                if absolute_url not in internal_links:
                    internal_links.append(absolute_url)
            else:
                if absolute_url not in external_links:
                    external_links.append(absolute_url)
        
        return internal_links, external_links
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract image URLs."""
        images = []
        for img in soup.find_all('img', src=True):
            src = img['src'].strip()
            if src:
                absolute_url = urljoin(base_url, src)
                if absolute_url not in images:
                    images.append(absolute_url)
        return images
    
    def _extract_videos(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract video URLs."""
        videos = []
        
        # Video tags
        for video in soup.find_all('video'):
            src = video.get('src')
            if src:
                videos.append(urljoin(base_url, src))
            
            # Source tags within video
            for source in video.find_all('source', src=True):
                videos.append(urljoin(base_url, source['src']))
        
        # Embedded videos (iframe)
        for iframe in soup.find_all('iframe', src=True):
            src = iframe['src']
            if any(domain in src for domain in ['youtube.com', 'vimeo.com', 'dailymotion.com']):
                videos.append(src)
        
        return list(set(videos))
    
    def _extract_documents(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract document URLs (PDF, DOC, etc.)."""
        documents = []
        doc_extensions = ['.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx']
        
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            absolute_url = urljoin(base_url, href)
            
            if any(absolute_url.lower().endswith(ext) for ext in doc_extensions):
                if absolute_url not in documents:
                    documents.append(absolute_url)
        
        return documents
    
    def _detect_language(self, soup: BeautifulSoup) -> Optional[str]:
        """Detect page language."""
        # Check html lang attribute
        html_tag = soup.find('html')
        if html_tag and html_tag.get('lang'):
            return html_tag['lang']
        
        # Check meta tag
        meta_lang = soup.find('meta', attrs={'http-equiv': 'content-language'})
        if meta_lang and meta_lang.get('content'):
            return meta_lang['content']
        
        return None
    
    def __del__(self):
        """Clean up session."""
        if hasattr(self, 'session'):
            self.session.close()
