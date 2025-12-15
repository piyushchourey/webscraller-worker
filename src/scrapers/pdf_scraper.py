"""PDF scraper implementation."""
import logging
import time
from typing import Optional, List, Dict, Any
import requests
from io import BytesIO
from urllib.parse import urlparse

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("PyPDF2 not available. PDF scraping disabled.")

from src.scrapers.base import BaseScraper, ScrapedData, ScraperContentType

logger = logging.getLogger(__name__)


class PDFScraper(BaseScraper):
    """Scraper for PDF documents."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize PDF scraper."""
        super().__init__(config)
        
        if not PDF_AVAILABLE:
            self.logger.warning("PDF scraping is disabled. Install PyPDF2 to enable.")
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': config.get('user_agent', 'Mozilla/5.0')
        })
    
    def can_handle(self, url: str, content_type: Optional[str] = None) -> bool:
        """Check if this scraper can handle PDF content."""
        if not PDF_AVAILABLE:
            return False
        
        if content_type:
            return 'pdf' in content_type.lower()
        
        parsed = urlparse(url)
        return parsed.path.lower().endswith('.pdf')
    
    def scrape(self, url: str) -> ScrapedData:
        """
        Scrape PDF content from URL.
        
        Args:
            url: URL to PDF
            
        Returns:
            ScrapedData: Scraped data
        """
        if not PDF_AVAILABLE:
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.PDF,
                success=False,
                error="PyPDF2 not installed"
            )
        
        try:
            self.logger.info(f"Scraping PDF: {url}")
            
            # Respect delay
            time.sleep(self.config.get('delay_between_requests', 1.0))
            
            # Download PDF
            timeout = self.config.get('timeout', 30)
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            
            # Verify content type
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type:
                return ScrapedData(
                    url=url,
                    content_type=ScraperContentType.PDF,
                    success=False,
                    error=f"Unexpected content type: {content_type}"
                )
            
            # Parse PDF
            pdf_file = BytesIO(response.content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            # Extract text from all pages
            text_content = []
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
            
            combined_text = '\n'.join(text_content)
            
            # Extract metadata
            metadata = self._extract_metadata(pdf_reader, response)
            
            # Extract title from metadata or filename
            title = None
            if pdf_reader.metadata and '/Title' in pdf_reader.metadata:
                title = str(pdf_reader.metadata['/Title'])
            
            if not title:
                # Use filename as title
                parsed = urlparse(url)
                filename = parsed.path.split('/')[-1]
                title = filename.replace('.pdf', '').replace('_', ' ').replace('-', ' ')
            
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.PDF,
                title=title,
                text_content=combined_text,
                raw_content=response.content,
                metadata=metadata,
                success=True
            )
            
        except requests.RequestException as e:
            self.logger.error(f"Request error for PDF {url}: {e}")
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.PDF,
                success=False,
                error=str(e)
            )
        except Exception as e:
            self.logger.error(f"PDF parsing error for {url}: {e}")
            return ScrapedData(
                url=url,
                content_type=ScraperContentType.PDF,
                success=False,
                error=str(e)
            )
    
    def extract_links(self, scraped_data: ScrapedData) -> List[str]:
        """PDFs typically don't contain crawlable links."""
        return []
    
    def _extract_metadata(self, pdf_reader: 'PyPDF2.PdfReader', response: requests.Response) -> Dict[str, Any]:
        """Extract metadata from PDF."""
        metadata = {
            'status_code': response.status_code,
            'content_type': response.headers.get('content-type'),
            'num_pages': len(pdf_reader.pages),
        }
        
        # PDF metadata
        if pdf_reader.metadata:
            pdf_metadata = {}
            for key, value in pdf_reader.metadata.items():
                # Remove leading slash from keys
                clean_key = key.lstrip('/')
                pdf_metadata[clean_key] = str(value)
            
            metadata['pdf_info'] = pdf_metadata
        
        return metadata
    
    def __del__(self):
        """Clean up session."""
        if hasattr(self, 'session'):
            self.session.close()
