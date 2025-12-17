"""URL processing pipeline."""
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session

from src.database.models import URLStatusModel, URLStatus, ContentType, ScrapedContent, VectorStoreRecord
from src.scrapers.crawler import RecursiveCrawler
from config.settings import get_settings

logger = logging.getLogger(__name__)


class URLProcessor:
    """Process URLs through scraping pipeline (optional external vector-store creation)."""
    
    def __init__(self):
        """Initialize URL processor."""
        self.settings = get_settings()
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize services
        self._init_services()
    
    def _init_services(self):
        """Initialize scraping services (vector-store functions are imported lazily when used)."""
        try:
            # Scraper
            scraper_config = {
                'max_depth': self.settings.scraper.max_depth,
                'timeout': self.settings.scraper.timeout,
                'max_retries': self.settings.scraper.max_retries,
                'delay_between_requests': self.settings.scraper.delay_between_requests,
                'user_agent': self.settings.scraper.user_agent,
                'respect_robots_txt': self.settings.scraper.respect_robots_txt,
                'same_domain_only': True,
            }
            self.crawler = RecursiveCrawler(scraper_config)
            
            self.logger.info("Services initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize services: {e}")
            raise
    
    def process_url(self, url_record: URLStatusModel, db: Session) -> bool:
        """
        Process a single URL through the pipeline:
        1) Scrape
        2) Optional: call external vector-store service for supported content types (PDF/YouTube)
        
        Args:
            url_record: URL status record from database
            db: Database session
            
        Returns:
            bool: True if processing succeeded
        """
        url = url_record.url
        self.logger.info(f"Processing URL: {url}")
        
        try:
            # Update status to processing
            url_record.status = URLStatus.PROCESSING
            url_record.started_at = datetime.utcnow()
            db.commit()
            
            start_time = datetime.utcnow()
            
            # Step 1: Scrape (single URL, not recursive in this context)
            self.logger.info(f"Step 1: Scraping {url}")
            scraped_data = self._scrape_url(url, url_record, db)
            
            if not scraped_data:
                raise Exception("Scraping failed")
            
            # Step 2: External vector-store creation (optional)
            self.logger.info("Step 2: Vector store creation (external) - optional")
            vector_store_ok = self._maybe_create_vector_store(url_record, scraped_data, db)
            
            self.logger.info(f"[SUCCESS] Processing completed successfully for {url}")
            self.logger.info(f"  - Title: {url_record.scraped_content.title if hasattr(url_record, 'scraped_content') else 'N/A'}")
            self.logger.info(f"  - Content length: {len(url_record.scraped_content.cleaned_text or '') if hasattr(url_record, 'scraped_content') and url_record.scraped_content else 0} chars")
            self.logger.info(f"  - Vector store: {vector_store_ok}")
            
            # Update status to completed
            end_time = datetime.utcnow()
            processing_time = (end_time - start_time).total_seconds()
            
            url_record.status = URLStatus.COMPLETED
            url_record.completed_at = end_time
            url_record.processing_time_seconds = processing_time
            url_record.error_message = None
            db.commit()
            
            self.logger.info(f"Successfully processed {url} in {processing_time:.2f}s")
            return True
            
        except Exception as e:
            self.logger.error(f"Error processing {url}: {e}")
            
            # Update status to failed or retrying
            if url_record.retry_count < url_record.max_retries:
                url_record.status = URLStatus.RETRYING
                url_record.retry_count += 1
                self.logger.info(f"Will retry {url} (attempt {url_record.retry_count}/{url_record.max_retries})")
            else:
                url_record.status = URLStatus.FAILED
                self.logger.error(f"Max retries reached for {url}")
            
            url_record.error_message = str(e)
            db.commit()
            
            return False
    
    def _scrape_url(self, url: str, url_record: URLStatusModel, db: Session):
        """Scrape URL and store content. Returns ScrapedData on success, else None."""
        try:
            # Use crawler with depth=0 for single URL
            results = self.crawler.crawl(url, max_depth=0)
            
            if not results or not results[0].scraped_data.success:
                return None
            
            scraped_data = results[0].scraped_data
            
            # Map content type
            content_type_map = {
                'html': ContentType.HTML,
                'pdf': ContentType.PDF,
                'video': ContentType.VIDEO,
                'image': ContentType.IMAGE,
                'document': ContentType.DOCUMENT,
            }
            url_record.content_type = content_type_map.get(
                scraped_data.content_type.value,
                ContentType.OTHER
            )
            
            # Create scraped content record
            scraped_content = ScrapedContent(
                url_status_id=url_record.id,
                title=scraped_data.title,
                cleaned_text=scraped_data.text_content,
                content_metadata=scraped_data.metadata,
                internal_links=scraped_data.internal_links,
                external_links=scraped_data.external_links,
                images=scraped_data.images,
                videos=scraped_data.videos,
                documents=scraped_data.documents,
                content_length=len(scraped_data.text_content) if scraped_data.text_content else 0,
                word_count=len(scraped_data.text_content.split()) if scraped_data.text_content else 0,
                language=scraped_data.language,
            )
            
            db.add(scraped_content)
            db.commit()
            
            # Auto-add discovered internal links as separate URLs for processing
            if scraped_data.internal_links:
                self._add_discovered_links(scraped_data.internal_links, url_record, db)
            
            return scraped_data
            
        except Exception as e:
            self.logger.error(f"Scraping error: {e}")
            raise

    def _maybe_create_vector_store(self, url_record: URLStatusModel, scraped_data, db: Session) -> bool:
        """Optionally create vector store (direct call into createVector.py) and record metadata in DB."""
        try:
            if not self.settings.vector_store.enabled:
                self._record_vector_store(db, url_record.id, status="skipped", source_url=url_record.url, source_type=None)
                return False

            # Import lazily to keep worker usable without optional AI deps
            from src.new_LLM_Server import createVector as cv

            # YouTube URLs: call youtube endpoint and let external service fetch transcript
            url_lower = (url_record.url or "").lower()
            if (url_record.content_type == ContentType.VIDEO) and ("youtube" in url_lower or "youtu.be" in url_lower):
                resp = cv.create_vector_store_from_youtube_url(
                    url_record.url,
                    store_name=f"youtube:{url_record.id}",
                    description=f"Vector store for {url_record.url}",
                )
                self._record_vector_store(db, url_record.id, status="created", source_url=url_record.url, source_type="youtube", service_response=resp)
                return True

            # PDFs: use the raw bytes returned by the PDF scraper (if present)
            if url_record.content_type == ContentType.PDF and getattr(scraped_data, "raw_content", None):
                resp = cv.create_vector_store_from_file_bytes(
                    scraped_data.raw_content,
                    filename="document.pdf",
                    store_name=f"pdf:{url_record.id}",
                    description=f"Vector store for {url_record.url}",
                )
                self._record_vector_store(db, url_record.id, status="created", source_url=url_record.url, source_type="pdf", service_response=resp)
                return True

            # HTML/text pages: send cleaned scraped text directly
            if url_record.content_type == ContentType.HTML and getattr(scraped_data, "text_content", None):
                resp = cv.create_vector_store_from_text(
                    scraped_data.text_content,
                    store_name=f"url:{url_record.id}",
                    description=f"Vector store for {url_record.url}",
                    source_type="html",
                    source=url_record.url,
                    chunk_size=self.settings.vector_store.chunk_size,
                    chunk_overlap=self.settings.vector_store.chunk_overlap,
                )
                self._record_vector_store(db, url_record.id, status="created", source_url=url_record.url, source_type="html", service_response=resp)
                return True

            # Otherwise: not supported by createVector flow
            self._record_vector_store(db, url_record.id, status="skipped", source_url=url_record.url, source_type=str(url_record.content_type) if url_record.content_type else None)
            return False

        except Exception as e:
            self.logger.error(f"Vector-store creation failed for {url_record.url}: {e}")
            self._record_vector_store(db, url_record.id, status="failed", source_url=url_record.url, source_type=str(url_record.content_type) if url_record.content_type else None, error_message=str(e))
            if self.settings.vector_store.required:
                raise
            return False

    @staticmethod
    def _record_vector_store(
        db: Session,
        url_status_id: int,
        *,
        status: str,
        source_url: str,
        source_type: Optional[str],
        service_response: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ) -> None:
        rec = VectorStoreRecord(
            url_status_id=url_status_id,
            status=status,
            source_url=source_url,
            source_type=source_type,
            error_message=error_message,
            external_store_id=(service_response or {}).get("id"),
            name=(service_response or {}).get("name"),
            description=(service_response or {}).get("description"),
            path=(service_response or {}).get("path"),
        )
        db.add(rec)
        db.commit()
    
    def _add_discovered_links(self, internal_links: List[str], parent_url_record: URLStatusModel, db: Session) -> None:
        """
        Add discovered internal links to the database as separate URLs to process.
        
        Args:
            internal_links: List of discovered internal link URLs
            parent_url_record: The parent URL record that discovered these links
            db: Database session
        """
        from src.database.utils import add_url
        
        added_count = 0
        skipped_count = 0
        
        for link in internal_links:
            try:
                # Check if URL already exists
                existing = db.query(URLStatusModel).filter(URLStatusModel.url == link).first()
                if existing:
                    skipped_count += 1
                    continue
                
                # Add new URL with parent relationship
                new_url = URLStatusModel(
                    url=link,
                    status=URLStatus.PENDING,
                    parent_url_id=parent_url_record.id,
                    depth=parent_url_record.depth + 1,
                )
                db.add(new_url)
                added_count += 1
                
            except Exception as e:
                self.logger.warning(f"Failed to add discovered link {link}: {e}")
                continue
        
        if added_count > 0:
            db.commit()
            self.logger.info(f"Added {added_count} discovered internal links to queue (skipped {skipped_count} existing)")


# Export
__all__ = ['URLProcessor']
