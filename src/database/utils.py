"""Database utilities and helpers."""
import logging
from typing import List, Optional
from sqlalchemy.orm import Session

from src.database.models import URLStatusModel, URLStatus

logger = logging.getLogger(__name__)


def add_url(db: Session, url: str, depth: int = 0, parent_id: Optional[int] = None) -> URLStatusModel:
    """
    Add a new URL to the database if it doesn't exist.
    
    Args:
        db: Database session
        url: URL to add
        depth: Crawl depth
        parent_id: Parent URL ID
        
    Returns:
        URLStatusModel: URL record
    """
    # Check if URL already exists
    existing = db.query(URLStatusModel).filter(URLStatusModel.url == url).first()
    
    if existing:
        logger.debug(f"URL already exists: {url}")
        return existing
    
    # Create new URL record
    url_record = URLStatusModel(
        url=url,
        status=URLStatus.PENDING,
        depth=depth,
        parent_url_id=parent_id
    )
    
    db.add(url_record)
    db.commit()
    db.refresh(url_record)
    
    logger.info(f"Added new URL: {url}")
    return url_record


def add_urls_batch(db: Session, urls: List[str], depth: int = 0, parent_id: Optional[int] = None) -> List[URLStatusModel]:
    """
    Add multiple URLs to the database in batch.
    
    Args:
        db: Database session
        urls: List of URLs to add
        depth: Crawl depth
        parent_id: Parent URL ID
        
    Returns:
        List[URLStatusModel]: List of URL records
    """
    added_records = []
    
    for url in urls:
        try:
            record = add_url(db, url, depth, parent_id)
            added_records.append(record)
        except Exception as e:
            logger.error(f"Failed to add URL {url}: {e}")
    
    return added_records


def get_url_by_id(db: Session, url_id: int) -> Optional[URLStatusModel]:
    """
    Get URL record by ID.
    
    Args:
        db: Database session
        url_id: URL ID
        
    Returns:
        Optional[URLStatusModel]: URL record or None
    """
    return db.query(URLStatusModel).filter(URLStatusModel.id == url_id).first()


def get_url_by_url(db: Session, url: str) -> Optional[URLStatusModel]:
    """
    Get URL record by URL string.
    
    Args:
        db: Database session
        url: URL string
        
    Returns:
        Optional[URLStatusModel]: URL record or None
    """
    return db.query(URLStatusModel).filter(URLStatusModel.url == url).first()


def get_pending_count(db: Session) -> int:
    """
    Get count of pending URLs.
    
    Args:
        db: Database session
        
    Returns:
        int: Count of pending URLs
    """
    return db.query(URLStatusModel).filter(URLStatusModel.status == URLStatus.PENDING).count()


def get_statistics(db: Session) -> dict:
    """
    Get processing statistics.
    
    Args:
        db: Database session
        
    Returns:
        dict: Statistics dictionary
    """
    stats = {
        'total': db.query(URLStatusModel).count(),
        'pending': db.query(URLStatusModel).filter(URLStatusModel.status == URLStatus.PENDING).count(),
        'processing': db.query(URLStatusModel).filter(URLStatusModel.status == URLStatus.PROCESSING).count(),
        'completed': db.query(URLStatusModel).filter(URLStatusModel.status == URLStatus.COMPLETED).count(),
        'failed': db.query(URLStatusModel).filter(URLStatusModel.status == URLStatus.FAILED).count(),
        'retrying': db.query(URLStatusModel).filter(URLStatusModel.status == URLStatus.RETRYING).count(),
    }
    
    return stats


# Export
__all__ = [
    'add_url',
    'add_urls_batch',
    'get_url_by_id',
    'get_url_by_url',
    'get_pending_count',
    'get_statistics'
]
