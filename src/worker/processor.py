"""URL processing pipeline."""
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from src.database.models import URLStatusModel, URLStatus, ContentType, ScrapedContent, EmbeddingRecord, LLMProcessingResult
from src.scrapers.crawler import RecursiveCrawler
from src.embeddings.service import EmbeddingService
from src.llm.service import LLMService
from config.settings import get_settings

logger = logging.getLogger(__name__)


class URLProcessor:
    """Process URLs through scraping, embedding, and LLM pipeline."""
    
    def __init__(self):
        """Initialize URL processor."""
        self.settings = get_settings()
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize services
        self._init_services()
    
    def _init_services(self):
        """Initialize scraping, embedding, and LLM services."""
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
            
            # DISABLED FOR TESTING - Embedding service
            # embedding_config = {
            #     'provider': self.settings.embedding.provider,
            #     'model': self.settings.embedding.model,
            #     'api_key': self.settings.embedding.api_key,
            #     'chunk_size': self.settings.embedding.chunk_size,
            #     'chunk_overlap': self.settings.embedding.chunk_overlap,
            #     'batch_size': self.settings.embedding.batch_size,
            # }
            # self.embedding_service = EmbeddingService(embedding_config)
            self.embedding_service = None
            
            # DISABLED FOR TESTING - LLM service
            # llm_config = {
            #     'provider': self.settings.llm.provider,
            #     'api_key': self.settings.llm.api_key,
            #     'model': self.settings.llm.model,
            #     'base_url': self.settings.llm.base_url,
            #     'temperature': self.settings.llm.temperature,
            #     'max_tokens': self.settings.llm.max_tokens,
            # }
            # self.llm_service = LLMService(llm_config)
            self.llm_service = None
            
            self.logger.info("Services initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize services: {e}")
            raise
    
    def process_url(self, url_record: URLStatusModel, db: Session) -> bool:
        """
        Process a single URL through the entire pipeline.
        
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
            scrape_result = self._scrape_url(url, url_record, db)
            
            if not scrape_result:
                raise Exception("Scraping failed")
            
            # Step 2: Generate embeddings (DISABLED FOR TESTING)
            # TODO: Enable after verifying scraping works correctly
            self.logger.info(f"Step 2: Generating embeddings - SKIPPED (disabled for testing)")
            # embedding_result = self._generate_embeddings(url_record, db)
            
            # Step 3: LLM processing (DISABLED FOR TESTING)
            # TODO: Enable after verifying scraping works correctly
            self.logger.info(f"Step 3: LLM processing - SKIPPED (disabled for testing)")
            # llm_result = self._process_with_llm(url_record, db)
            
            self.logger.info(f"[SUCCESS] Scraping completed successfully for {url}")
            self.logger.info(f"  - Title: {url_record.scraped_content.title if hasattr(url_record, 'scraped_content') else 'N/A'}")
            self.logger.info(f"  - Content length: {len(url_record.scraped_content.cleaned_text or '') if hasattr(url_record, 'scraped_content') and url_record.scraped_content else 0} chars")
            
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
    
    def _scrape_url(self, url: str, url_record: URLStatusModel, db: Session) -> bool:
        """Scrape URL and store content."""
        try:
            # Use crawler with depth=0 for single URL
            results = self.crawler.crawl(url, max_depth=0)
            
            if not results or not results[0].scraped_data.success:
                return False
            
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
            
            return True
            
        except Exception as e:
            self.logger.error(f"Scraping error: {e}")
            raise
    
    def _generate_embeddings(self, url_record: URLStatusModel, db: Session) -> bool:
        """Generate embeddings for scraped content."""
        try:
            # Get scraped content
            scraped_content = db.query(ScrapedContent).filter(
                ScrapedContent.url_status_id == url_record.id
            ).first()
            
            if not scraped_content or not scraped_content.cleaned_text:
                self.logger.warning(f"No text content to embed for URL {url_record.id}")
                return False
            
            # Generate embeddings
            embedding_results = self.embedding_service.generate_embeddings(
                scraped_content.cleaned_text
            )
            
            # Store embeddings
            for result in embedding_results:
                embedding_record = EmbeddingRecord(
                    url_status_id=url_record.id,
                    chunk_index=result.chunk_index,
                    chunk_text=result.text_chunk,
                    embedding_vector=result.embedding_vector,
                    embedding_model=self.embedding_service.model_name,
                    embedding_provider=self.embedding_service.provider_name,
                    chunk_size=len(result.text_chunk),
                )
                db.add(embedding_record)
            
            db.commit()
            self.logger.info(f"Stored {len(embedding_results)} embeddings")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Embedding error: {e}")
            raise
    
    def _process_with_llm(self, url_record: URLStatusModel, db: Session) -> bool:
        """Process content with LLM."""
        try:
            # Get scraped content
            scraped_content = db.query(ScrapedContent).filter(
                ScrapedContent.url_status_id == url_record.id
            ).first()
            
            if not scraped_content or not scraped_content.cleaned_text:
                self.logger.warning(f"No text content for LLM processing for URL {url_record.id}")
                return False
            
            # Limit text length for LLM (Gemini has token limits)
            text = scraped_content.cleaned_text
            max_chars = 10000  # Adjust based on model limits
            if len(text) > max_chars:
                text = text[:max_chars]
                self.logger.info(f"Truncated text to {max_chars} characters for LLM")
            
            # Process with LLM
            llm_start = datetime.utcnow()
            results = self.llm_service.process_content(text, scraped_content.title)
            llm_end = datetime.utcnow()
            
            processing_time = (llm_end - llm_start).total_seconds()
            
            # Store results
            llm_result = LLMProcessingResult(
                url_status_id=url_record.id,
                model_name=self.settings.llm.model,
                response=str(results),
                summary=results.get('summary'),
                key_points=results.get('key_points'),
                entities=results.get('entities'),
                categories=results.get('categories'),
                sentiment=results.get('sentiment'),
                processing_time_seconds=processing_time,
                temperature=self.settings.llm.temperature,
            )
            
            db.add(llm_result)
            db.commit()
            
            self.logger.info(f"LLM processing completed in {processing_time:.2f}s")
            return True
            
        except Exception as e:
            self.logger.error(f"LLM processing error: {e}")
            raise


# Export
__all__ = ['URLProcessor']
