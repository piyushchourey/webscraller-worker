"""CLI utilities for managing the worker service."""
import argparse
import sys
from datetime import datetime

from src.core.logging import setup_logging
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, URLStatus
from src.database.utils import add_url, add_urls_batch, get_statistics


def init_database():
    """Initialize database tables."""
    print("Initializing database...")
    db_manager = get_db_manager()
    db_manager.initialize(create_tables=True)
    print("✓ Database initialized successfully")


def add_single_url(url: str, depth: int = 0):
    """Add a single URL to the database."""
    db_manager = get_db_manager()
    db_manager.initialize()
    
    with db_manager.get_session() as db:
        record = add_url(db, url, depth)
        print(f"✓ Added URL: {url} (ID: {record.id})")


def add_multiple_urls(urls: list, depth: int = 0):
    """Add multiple URLs to the database."""
    db_manager = get_db_manager()
    db_manager.initialize()
    
    with db_manager.get_session() as db:
        records = add_urls_batch(db, urls, depth)
        print(f"✓ Added {len(records)} URLs")


def show_statistics():
    """Show processing statistics."""
    db_manager = get_db_manager()
    db_manager.initialize()
    
    with db_manager.get_session() as db:
        stats = get_statistics(db)
        
        print("\n" + "="*50)
        print("Worker Statistics")
        print("="*50)
        print(f"Total URLs:     {stats['total']}")
        print(f"Pending:        {stats['pending']}")
        print(f"Processing:     {stats['processing']}")
        print(f"Completed:      {stats['completed']}")
        print(f"Failed:         {stats['failed']}")
        print(f"Retrying:       {stats['retrying']}")
        print("="*50 + "\n")


def list_pending_urls(limit: int = 10):
    """List pending URLs."""
    db_manager = get_db_manager()
    db_manager.initialize()
    
    with db_manager.get_session() as db:
        urls = db.query(URLStatusModel).filter(
            URLStatusModel.status == URLStatus.PENDING
        ).limit(limit).all()
        
        print(f"\nPending URLs (showing {len(urls)}):")
        print("-" * 80)
        for url in urls:
            print(f"[{url.id}] {url.url} (depth: {url.depth})")
        print("-" * 80 + "\n")


def reset_failed_urls():
    """Reset failed URLs to pending status."""
    db_manager = get_db_manager()
    db_manager.initialize()
    
    with db_manager.get_session() as db:
        failed_urls = db.query(URLStatusModel).filter(
            URLStatusModel.status == URLStatus.FAILED
        ).all()
        
        count = len(failed_urls)
        
        for url in failed_urls:
            url.status = URLStatus.PENDING
            url.retry_count = 0
            url.error_message = None
        
        db.commit()
        print(f"✓ Reset {count} failed URLs to pending status")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Web Scraper Worker CLI")
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Init command
    subparsers.add_parser('init', help='Initialize database')
    
    # Add URL command
    add_parser = subparsers.add_parser('add', help='Add URL to queue')
    add_parser.add_argument('url', help='URL to add')
    add_parser.add_argument('--depth', type=int, default=0, help='Crawl depth')
    
    # Add multiple URLs command
    add_many_parser = subparsers.add_parser('add-many', help='Add multiple URLs from file')
    add_many_parser.add_argument('file', help='File with URLs (one per line)')
    add_many_parser.add_argument('--depth', type=int, default=0, help='Crawl depth')
    
    # Stats command
    subparsers.add_parser('stats', help='Show statistics')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List pending URLs')
    list_parser.add_argument('--limit', type=int, default=10, help='Max URLs to show')
    
    # Reset failed command
    subparsers.add_parser('reset-failed', help='Reset failed URLs to pending')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'init':
            init_database()
        
        elif args.command == 'add':
            add_single_url(args.url, args.depth)
        
        elif args.command == 'add-many':
            with open(args.file, 'r') as f:
                urls = [line.strip() for line in f if line.strip()]
            add_multiple_urls(urls, args.depth)
        
        elif args.command == 'stats':
            show_statistics()
        
        elif args.command == 'list':
            list_pending_urls(args.limit)
        
        elif args.command == 'reset-failed':
            reset_failed_urls()
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    setup_logging()
    main()
