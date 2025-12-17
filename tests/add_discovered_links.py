"""Add all discovered internal links from scraped content to the queue."""
from src.database.connection import get_db_manager
from src.database.models import ScrapedContent, URLStatusModel
from src.database.utils import add_url


def add_discovered_links(base_url: str = None):
    """
    Add all discovered internal links to the processing queue.
    
    Args:
        base_url: Only add links discovered from this specific URL. If None, adds from all URLs.
    """
    dm = get_db_manager()
    dm.initialize()
    
    session = dm.get_session_instance()
    
    try:
        # Get scraped content
        if base_url:
            url_record = session.query(URLStatusModel).filter_by(url=base_url).first()
            if not url_record:
                print(f"URL not found: {base_url}")
                return
            contents = [url_record.scraped_content]
        else:
            contents = session.query(ScrapedContent).all()
        
        added_count = 0
        skipped_count = 0
        
        for content in contents:
            if not content or not content.internal_links:
                continue
            
            url_record = session.query(URLStatusModel).filter_by(id=content.url_status_id).first()
            print(f"\nProcessing links from: {url_record.url}")
            print(f"Found {len(content.internal_links)} internal links")
            
            for link in content.internal_links:
                # Check if URL already exists
                existing = session.query(URLStatusModel).filter_by(url=link).first()
                
                if existing:
                    skipped_count += 1
                    print(f"  [SKIP] Already exists: {link}")
                else:
                    try:
                        # Add to queue
                        add_url(link, parent_url=url_record.url, session=session)
                        added_count += 1
                        print(f"  [ADD] Added: {link}")
                    except Exception as e:
                        print(f"  [ERROR] Failed to add {link}: {e}")
        
        print(f"\n{'='*80}")
        print(f"Summary:")
        print(f"  - Added: {added_count} new URLs")
        print(f"  - Skipped: {skipped_count} (already exist)")
        print(f"{'='*80}")
        
    finally:
        session.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        add_discovered_links(sys.argv[1])
    else:
        add_discovered_links()
