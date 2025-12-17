"""Check whether vector stores were created (via external createVector service)."""
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, VectorStoreRecord


def check_vector_stores():
    """Check vector-store status for all URLs."""
    dm = get_db_manager()
    dm.initialize()
    
    session = dm.get_session_instance()
    
    try:
        # Get all URL records
        urls = session.query(URLStatusModel).all()
        
        print("=" * 80)
        print(f"VECTOR STORE STATUS - Total URLs: {len(urls)}")
        print("=" * 80)
        
        for i, url_record in enumerate(urls, 1):
            print(f"\n{i}. URL: {url_record.url}")
            print(f"   Status: {url_record.status.value}")
            
            # Check if scraped content exists
            if url_record.scraped_content:
                print(f"   ✓ Scraped content exists")
                print(f"     - Content length: {len(url_record.scraped_content.cleaned_text or '')} chars")
                
                # Check vector stores
                stores = session.query(VectorStoreRecord).filter_by(
                    url_status_id=url_record.id
                ).all()
                
                if stores:
                    print(f"   ✓ VECTOR STORES: {len(stores)} record(s)")
                    for j, store in enumerate(stores[:3], 1):
                        print(f"     Record {j}:")
                        print(f"       - Status: {store.status}")
                        print(f"       - Source type: {store.source_type}")
                        print(f"       - External store id: {store.external_store_id}")
                        print(f"       - Name: {store.name}")
                        print(f"       - Path: {store.path}")
                        if store.error_message:
                            print(f"       - Error: {store.error_message}")
                    if len(stores) > 3:
                        print(f"     ... and {len(stores) - 3} more record(s)")
                else:
                    print(f"   ✗ NO VECTOR STORE RECORDS FOUND")
            else:
                print(f"   ✗ No scraped content")
            
            print("-" * 80)
        
        # Summary
        total_stores = session.query(VectorStoreRecord).count()
        print(f"\n{'=' * 80}")
        print(f"SUMMARY:")
        print(f"  Total URLs: {len(urls)}")
        print(f"  Total Vector Store Records: {total_stores}")
        print(f"{'=' * 80}\n")
        
    finally:
        session.close()


if __name__ == "__main__":
    check_vector_stores()
