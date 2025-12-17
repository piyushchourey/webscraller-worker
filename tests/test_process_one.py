"""Manual test to process one URL and verify embedding generation."""
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, URLStatus
from src.worker.processor import URLProcessor


def process_one_url():
    """Process one pending URL manually with detailed logging."""
    dm = get_db_manager()
    dm.initialize()
    
    session = dm.get_session_instance()
    
    try:
        # Find pending URL
        url_record = session.query(URLStatusModel).filter_by(
            status=URLStatus.PENDING
        ).first()
        
        if not url_record:
            print("No pending URLs found")
            return
        
        print(f"Processing URL: {url_record.url}")
        print(f"Current status: {url_record.status.value}")
        print("=" * 80)
        
        # Create processor
        processor = URLProcessor()
        
        # Process the URL
        success = processor.process_url(url_record, session)
        
        print("=" * 80)
        if success:
            print(f"✓ SUCCESS: URL processed successfully")
        else:
            print(f"✗ FAILED: URL processing failed")
            print(f"Error: {url_record.error_message}")
        
    except Exception as e:
        print(f"✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        session.close()


if __name__ == "__main__":
    process_one_url()
