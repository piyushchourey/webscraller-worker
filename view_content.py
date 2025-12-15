"""View scraped content from the database."""
import sys
from src.database.connection import get_db_manager
from src.database.models import ScrapedContent, URLStatusModel


def view_all_content():
    """Display all scraped content."""
    dm = get_db_manager()
    dm.initialize()
    
    session = dm.get_session_instance()
    
    try:
        # Get all scraped content with URL info
        contents = session.query(ScrapedContent).join(URLStatusModel).all()
        
        print("=" * 80)
        print(f"SCRAPED CONTENT DATABASE - Total Pages: {len(contents)}")
        print("=" * 80)
        
        for i, content in enumerate(contents, 1):
            url_record = session.query(URLStatusModel).filter_by(id=content.url_status_id).first()
            
            print(f"\n{i}. URL: {url_record.url}")
            print(f"   Status: {url_record.status.value}")
            print(f"   Title: {content.title or 'N/A'}")
            print(f"   Content Length: {len(content.cleaned_text or '')} characters")
            print(f"   Raw HTML Length: {len(content.raw_html or '')} bytes")
            print(f"   Internal Links: {len(content.internal_links) if content.internal_links else 0}")
            print(f"   External Links: {len(content.external_links) if content.external_links else 0}")
            print(f"   Images Found: {len(content.images) if content.images else 0}")
            print(f"   Created: {url_record.created_at}")
            
            # Show first 500 characters of content
            if content.cleaned_text:
                print(f"\n   --- Content Preview (first 500 chars) ---")
                print(f"   {content.cleaned_text[:500]}...")
            
            # Show discovered links
            all_links = []
            if content.internal_links:
                all_links.extend(content.internal_links)
            if content.external_links:
                all_links.extend(content.external_links)
            
            if all_links:
                print(f"\n   --- Discovered Links (first 10 of {len(all_links)}) ---")
                for link in all_links[:10]:
                    print(f"   - {link}")
            
            print("\n" + "-" * 80)
        
    finally:
        session.close()


def view_specific_url(url: str):
    """Display content for a specific URL."""
    dm = get_db_manager()
    dm.initialize()
    
    session = dm.get_session_instance()
    
    try:
        # Find URL record
        url_record = session.query(URLStatusModel).filter_by(url=url).first()
        
        if not url_record:
            print(f"URL not found: {url}")
            return
        
        content = url_record.scraped_content
        
        if not content:
            print(f"No scraped content for URL: {url}")
            return
        
        print("=" * 80)
        print(f"CONTENT FOR: {url}")
        print("=" * 80)
        print(f"Title: {content.title or 'N/A'}")
        print(f"Status: {url_record.status.value}")
        print(f"Content Length: {len(content.cleaned_text or '')} characters")
        print(f"Internal Links: {len(content.internal_links) if content.internal_links else 0}")
        print(f"External Links: {len(content.external_links) if content.external_links else 0}")
        print(f"Images Found: {len(content.images) if content.images else 0}")
        print(f"\n--- FULL CONTENT ---\n")
        print(content.cleaned_text or "No content")
        print("\n" + "=" * 80)
        
        # Combine all links
        all_links = []
        if content.internal_links:
            all_links.extend([(link, 'internal') for link in content.internal_links])
        if content.external_links:
            all_links.extend([(link, 'external') for link in content.external_links])
        
        if all_links:
            print(f"\n--- ALL DISCOVERED LINKS ({len(all_links)}) ---")
            for i, (link, link_type) in enumerate(all_links, 1):
                print(f"{i}. [{link_type}] {link}")
        
        if content.images and len(content.images) > 0:
            print(f"\n--- ALL IMAGES ({len(content.images)}) ---")
            for i, img in enumerate(content.images, 1):
                print(f"{i}. {img}")
        
    finally:
        session.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # View specific URL
        view_specific_url(sys.argv[1])
    else:
        # View all content
        view_all_content()
