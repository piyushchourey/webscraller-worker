"""Main worker service that runs forever."""
import logging
import time
import signal
import sys
from datetime import datetime
from typing import List

from sqlalchemy.orm import Session
from sqlalchemy import and_

from config.settings import get_settings
from src.core.logging import setup_logging
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, URLStatus
from src.worker.processor import URLProcessor

logger = logging.getLogger(__name__)


class WorkerService:
    """Main worker service for processing URLs."""
    
    def __init__(self):
        """Initialize worker service."""
        self.settings = get_settings()
        self.running = False
        self.processor = URLProcessor()
        self.db_manager = get_db_manager()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
        self.stop()
    
    def start(self):
        """Start the worker service."""
        self.logger.info("="*60)
        self.logger.info("Starting Web Scraper Worker Service")
        self.logger.info(f"Check interval: {self.settings.worker.check_interval} seconds")
        self.logger.info(f"Batch size: {self.settings.worker.batch_size}")
        self.logger.info("="*60)
        
        # Initialize database
        try:
            self.db_manager.initialize(create_tables=True)
            self.logger.info("Database initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            sys.exit(1)
        
        # Check database health
        if not self.db_manager.health_check():
            self.logger.error("Database health check failed")
            sys.exit(1)
        
        self.running = True
        self.logger.info("Worker service started successfully")
        
        # Main loop
        self._run_loop()
    
    def _run_loop(self):
        """Main worker loop."""
        while self.running:
            try:
                self.logger.info("Checking for pending URLs...")
                
                # Get pending URLs
                pending_urls = self._get_pending_urls()
                
                if pending_urls:
                    self.logger.info(f"Found {len(pending_urls)} pending URLs to process")
                    self._process_urls(pending_urls)
                else:
                    self.logger.info("No pending URLs found")
                
                # Sleep until next check
                if self.running:
                    self.logger.info(f"Sleeping for {self.settings.worker.check_interval} seconds...")
                    time.sleep(self.settings.worker.check_interval)
                    
            except Exception as e:
                self.logger.error(f"Error in worker loop: {e}", exc_info=True)
                # Sleep a bit before retrying
                if self.running:
                    time.sleep(60)
    
    def _get_pending_urls(self) -> List[URLStatusModel]:
        """
        Get pending URLs from database.
        
        Returns:
            List[URLStatusModel]: List of pending URL records
        """
        try:
            with self.db_manager.get_session() as db:
                # Query for pending or retrying URLs
                pending_urls = db.query(URLStatusModel).filter(
                    and_(
                        URLStatusModel.status.in_([URLStatus.PENDING, URLStatus.RETRYING]),
                        URLStatusModel.retry_count < URLStatusModel.max_retries
                    )
                ).order_by(
                    URLStatusModel.created_at.asc()
                ).limit(
                    self.settings.worker.batch_size
                ).all()
                
                # Detach from session for processing
                for url in pending_urls:
                    db.expunge(url)
                
                return pending_urls
                
        except Exception as e:
            self.logger.error(f"Error fetching pending URLs: {e}")
            return []
    
    def _process_urls(self, urls: List[URLStatusModel]):
        """
        Process a batch of URLs.
        
        Args:
            urls: List of URL records to process
        """
        for url_record in urls:
            if not self.running:
                self.logger.info("Worker stopping, skipping remaining URLs")
                break
            
            try:
                # Create new session for each URL
                with self.db_manager.get_session() as db:
                    # Re-attach to session
                    db.add(url_record)
                    
                    # Process URL
                    success = self.processor.process_url(url_record, db)
                    
                    if success:
                        self.logger.info(f"[SUCCESS] Successfully processed: {url_record.url}")
                    else:
                        self.logger.warning(f"[FAILED] Failed to process: {url_record.url}")
                    
            except Exception as e:
                self.logger.error(f"Error processing URL {url_record.url}: {e}", exc_info=True)
                
                # Update error in database
                try:
                    with self.db_manager.get_session() as db:
                        db.add(url_record)
                        url_record.status = URLStatus.FAILED
                        url_record.error_message = str(e)
                        db.commit()
                except Exception as db_error:
                    self.logger.error(f"Failed to update error status: {db_error}")
    
    def stop(self):
        """Stop the worker service."""
        self.logger.info("Stopping worker service...")
        self.running = False
        
        # Close database connections
        if self.db_manager:
            self.db_manager.close()
        
        self.logger.info("Worker service stopped")
    
    def get_statistics(self) -> dict:
        """
        Get processing statistics.
        
        Returns:
            dict: Statistics
        """
        try:
            with self.db_manager.get_session() as db:
                stats = {
                    'total_urls': db.query(URLStatusModel).count(),
                    'pending': db.query(URLStatusModel).filter(
                        URLStatusModel.status == URLStatus.PENDING
                    ).count(),
                    'processing': db.query(URLStatusModel).filter(
                        URLStatusModel.status == URLStatus.PROCESSING
                    ).count(),
                    'completed': db.query(URLStatusModel).filter(
                        URLStatusModel.status == URLStatus.COMPLETED
                    ).count(),
                    'failed': db.query(URLStatusModel).filter(
                        URLStatusModel.status == URLStatus.FAILED
                    ).count(),
                    'retrying': db.query(URLStatusModel).filter(
                        URLStatusModel.status == URLStatus.RETRYING
                    ).count(),
                }
                
                return stats
                
        except Exception as e:
            self.logger.error(f"Error getting statistics: {e}")
            return {}


def main():
    """Main entry point."""
    # Setup logging
    setup_logging()
    
    # Create and start worker
    worker = WorkerService()
    
    try:
        worker.start()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        worker.stop()


if __name__ == "__main__":
    main()


# Export
__all__ = ['WorkerService', 'main']
