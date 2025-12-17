"""Database models for the web scraper worker service."""
from datetime import datetime
from typing import Optional
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, 
    Enum, JSON, Float, Boolean, ForeignKey, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class URLStatus(str, PyEnum):
    """URL processing status enum."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class ContentType(str, PyEnum):
    """Content type enum."""
    HTML = "html"
    PDF = "pdf"
    VIDEO = "video"
    IMAGE = "image"
    DOCUMENT = "document"
    OTHER = "other"


class URLStatusModel(Base):
    """Model for tracking URL scraping status."""
    
    __tablename__ = "url_status"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), nullable=False, unique=True, index=True)
    status = Column(Enum(URLStatus), default=URLStatus.PENDING, nullable=False, index=True)
    content_type = Column(Enum(ContentType), nullable=True)
    
    # Metadata
    depth = Column(Integer, default=0, nullable=False)
    parent_url_id = Column(Integer, ForeignKey('url_status.id'), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # Processing info
    processing_time_seconds = Column(Float, nullable=True)
    
    # Relationships
    parent = relationship("URLStatusModel", remote_side=[id], backref="children")
    scraped_content = relationship("ScrapedContent", back_populates="url_status", uselist=False)
    vector_stores = relationship("VectorStoreRecord", back_populates="url_status")
    
    # Indexes
    __table_args__ = (
        Index('ix_url_status_status_created', 'status', 'created_at'),
        Index('ix_url_status_parent_depth', 'parent_url_id', 'depth'),
    )
    
    def __repr__(self):
        return f"<URLStatus(id={self.id}, url={self.url[:50]}..., status={self.status})>"


class ScrapedContent(Base):
    """Model for storing scraped content."""
    
    __tablename__ = "scraped_content"
    
    id = Column(Integer, primary_key=True, index=True)
    url_status_id = Column(Integer, ForeignKey('url_status.id'), nullable=False, unique=True)
    
    # Content
    title = Column(String(512), nullable=True)
    raw_html = Column(Text, nullable=True)
    cleaned_text = Column(Text, nullable=True)
    content_metadata = Column(JSON, nullable=True)  # Store headers, meta tags, etc.
    
    # Links found
    internal_links = Column(JSON, nullable=True)
    external_links = Column(JSON, nullable=True)
    
    # Media
    images = Column(JSON, nullable=True)
    videos = Column(JSON, nullable=True)
    documents = Column(JSON, nullable=True)
    
    # Content metrics
    content_length = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    language = Column(String(10), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    url_status = relationship("URLStatusModel", back_populates="scraped_content")
    
    def __repr__(self):
        return f"<ScrapedContent(id={self.id}, url_status_id={self.url_status_id})>"


class VectorStoreRecord(Base):
    """Metadata about vector-store creation performed by an external service (createVector.py)."""

    __tablename__ = "vector_store_records"

    id = Column(Integer, primary_key=True, index=True)
    url_status_id = Column(Integer, ForeignKey("url_status.id"), nullable=False, index=True)

    # External service response fields (kept generic on purpose)
    external_store_id = Column(String(64), nullable=True, index=True)
    name = Column(String(256), nullable=True)
    description = Column(Text, nullable=True)
    path = Column(String(512), nullable=True)
    source_url = Column(String(2048), nullable=True)
    source_type = Column(String(32), nullable=True)  # e.g. 'pdf', 'youtube', 'document'

    # Status
    status = Column(String(32), default="created", nullable=False, index=True)  # created/failed/skipped
    error_message = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    url_status = relationship("URLStatusModel", back_populates="vector_stores")

    __table_args__ = (
        Index("ix_vector_store_url_status_created", "url_status_id", "created_at"),
    )

    def __repr__(self):
        return f"<VectorStoreRecord(id={self.id}, url_status_id={self.url_status_id}, status={self.status})>"
