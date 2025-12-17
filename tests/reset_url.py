"""Reset a specific URL to pending status for reprocessing."""
import sys
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, URLStatus, ScrapedContent, VectorStoreRecord


def reset_url(url: str):
    """Reset URL to pending and delete associated data."""
    dm = get_db_manager()
    dm.initialize()
    
    session = dm.get_session_instance()
    
    try:
        # Find URL record
        url_record = session.query(URLStatusModel).filter_by(url=url).first()
        
        if not url_record:
            print(f"URL not found: {url}")
            return
        
        print(f"Resetting URL: {url}")
        print(f"Current status: {url_record.status.value}")
        
        # Delete vector-store records (external service metadata)
        vectors_deleted = session.query(VectorStoreRecord).filter_by(
            url_status_id=url_record.id
        ).delete()
        print(f"  - Deleted {vectors_deleted} vector store records")
        
        # Delete scraped content
        scraped_deleted = session.query(ScrapedContent).filter_by(
            url_status_id=url_record.id
        ).delete()
        print(f"  - Deleted {scraped_deleted} scraped content records")
        
        # Reset URL status
        url_record.status = URLStatus.PENDING
        url_record.retry_count = 0
        url_record.error_message = None
        url_record.started_at = None
        url_record.completed_at = None
        url_record.processing_time_seconds = None
        
        session.commit()
        
        print(f"✓ URL reset to pending status")
        
    finally:
        session.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        reset_url(sys.argv[1])
    else:
        print("Usage: python reset_url.py <url>")
