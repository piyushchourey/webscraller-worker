"""Test the complete web crawler pipeline (crawler-only + optional vector-store integration)."""
import sys
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, ScrapedContent, VectorStoreRecord
from src.database.utils import add_url

def main():
    """Test the complete pipeline."""
    print("=" * 80)
    print("WEB CRAWLER TEST")
    print("=" * 80)
    
    # Initialize database
    db_manager = get_db_manager()
    db_manager.initialize()
    
    with db_manager.get_session() as db:
        # Get statistics
        total_urls = db.query(URLStatusModel).count()
        total_content = db.query(ScrapedContent).count()
        total_vector_stores = db.query(VectorStoreRecord).count()
        
        print(f"\n📊 Current Statistics:")
        print(f"  Total URLs: {total_urls}")
        print(f"  Scraped Content: {total_content}")
        print(f"  Vector Store Records: {total_vector_stores}")
        
        # Show recent content with vector-store records
        print(f"\n📄 Recent Content:")
        print("-" * 80)
        
        content_records = db.query(ScrapedContent).limit(10).all()
        
        for content in content_records:
            url_record = db.query(URLStatusModel).filter(
                URLStatusModel.id == content.url_status_id
            ).first()
            
            stores = db.query(VectorStoreRecord).filter(
                VectorStoreRecord.url_status_id == content.url_status_id
            ).all()
            
            print(f"\n🔗 URL: {url_record.url}")
            print(f"   Status: {url_record.status.value}")
            print(f"   Title: {content.title}")
            print(f"   Content Length: {content.content_length} chars")
            print(f"   Word Count: {content.word_count} words")
            print(f"   Internal Links: {len(content.internal_links) if content.internal_links else 0}")
            print(f"   External Links: {len(content.external_links) if content.external_links else 0}")
            print(f"   Images: {len(content.images) if content.images else 0}")
            print(f"   📦 Vector Stores: {len(stores)} record(s)")
            
            if stores:
                s0 = stores[0]
                print(f"      Status: {s0.status}")
                print(f"      Source Type: {s0.source_type}")
                print(f"      External Store ID: {s0.external_store_id}")
                if s0.error_message:
                    print(f"      Error: {s0.error_message}")

if __name__ == "__main__":
    main()
