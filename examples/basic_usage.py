"""Example script showing how to use the worker service."""
from src.core.logging import setup_logging
from src.database.connection import get_db_manager
from src.database.utils import add_url, add_urls_batch, get_statistics

# Setup logging
setup_logging()

# Initialize database
db_manager = get_db_manager()
db_manager.initialize(create_tables=True)

# Example 1: Add a single URL
print("Example 1: Adding a single URL")
with db_manager.get_session() as db:
    url_record = add_url(db, "https://example.com", depth=0)
    print(f"Added URL: {url_record.url} (ID: {url_record.id})")

# Example 2: Add multiple URLs
print("\nExample 2: Adding multiple URLs")
urls_to_add = [
    "https://example.com/page1",
    "https://example.com/page2",
    "https://example.com/page3",
]

with db_manager.get_session() as db:
    records = add_urls_batch(db, urls_to_add, depth=1)
    print(f"Added {len(records)} URLs")

# Example 3: Get statistics
print("\nExample 3: Getting statistics")
with db_manager.get_session() as db:
    stats = get_statistics(db)
    print(f"Total URLs: {stats['total']}")
    print(f"Pending: {stats['pending']}")
    print(f"Completed: {stats['completed']}")
    print(f"Failed: {stats['failed']}")

print("\nNow start the worker service with: python main.py")
