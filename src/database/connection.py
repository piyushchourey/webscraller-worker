"""Database connection and session management."""
import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool

from config.settings import get_settings
from src.database.models import Base

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and sessions."""
    
    def __init__(self):
        """Initialize database manager."""
        self.settings = get_settings()
        self.engine: Engine = None
        self.SessionLocal: sessionmaker = None
        self._initialized = False
    
    def initialize(self, create_tables: bool = False):
        """
        Initialize database connection.
        
        Args:
            create_tables: Whether to create tables if they don't exist
        """
        if self._initialized:
            logger.warning("Database already initialized")
            return
        
        try:
            # Create engine with connection pooling
            self.engine = create_engine(
                self.settings.database.url,
                poolclass=QueuePool,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,  # Verify connections before using
                pool_recycle=3600,   # Recycle connections after 1 hour
                echo=self.settings.debug,
            )
            
            # Create session factory
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            # Create tables if requested
            if create_tables:
                logger.info("Creating database tables...")
                Base.metadata.create_all(bind=self.engine)
                logger.info("Database tables created successfully")
            
            self._initialized = True
            logger.info("Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """
        Get a database session context manager.
        
        Yields:
            Session: SQLAlchemy session
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Session error: {e}")
            raise
        finally:
            session.close()
    
    def get_session_instance(self) -> Session:
        """
        Get a new database session instance.
        
        Returns:
            Session: SQLAlchemy session (must be closed manually)
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        return self.SessionLocal()
    
    def close(self):
        """Close database connections."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed")
            self._initialized = False
    
    def health_check(self) -> bool:
        """
        Check database connectivity.
        
        Returns:
            bool: True if database is accessible
        """
        try:
            from sqlalchemy import text
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False


# Singleton instance
_db_manager: DatabaseManager = None


def get_db_manager() -> DatabaseManager:
    """
    Get or create database manager singleton.
    
    Returns:
        DatabaseManager: Database manager instance
    """
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for getting database session.
    
    Yields:
        Session: Database session
    """
    db_manager = get_db_manager()
    with db_manager.get_session() as session:
        yield session


# Export
__all__ = ['DatabaseManager', 'get_db_manager', 'get_db']
