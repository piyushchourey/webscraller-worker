"""Embedding service factory and manager."""
import logging
from typing import Dict, Any, Optional

from src.embeddings.base import BaseEmbedding
from src.embeddings.openai_embedding import OpenAIEmbedding, OPENAI_AVAILABLE
from src.embeddings.huggingface_embedding import HuggingFaceEmbedding, SENTENCE_TRANSFORMERS_AVAILABLE

logger = logging.getLogger(__name__)


class EmbeddingFactory:
    """Factory for creating embedding generators."""
    
    @staticmethod
    def create(provider: str, config: Dict[str, Any]) -> BaseEmbedding:
        """
        Create embedding generator based on provider.
        
        Args:
            provider: Provider name (openai, huggingface)
            config: Configuration dictionary
            
        Returns:
            BaseEmbedding: Embedding generator instance
            
        Raises:
            ValueError: If provider is unknown or not available
        """
        provider = provider.lower()
        
        if provider == 'openai':
            if not OPENAI_AVAILABLE:
                raise ValueError("OpenAI provider not available. Install: pip install openai")
            return OpenAIEmbedding(config)
        
        elif provider == 'huggingface':
            if not SENTENCE_TRANSFORMERS_AVAILABLE:
                raise ValueError(
                    "HuggingFace provider not available. "
                    "Install: pip install sentence-transformers"
                )
            return HuggingFaceEmbedding(config)
        
        else:
            raise ValueError(f"Unknown embedding provider: {provider}")
    
    @staticmethod
    def get_available_providers() -> list:
        """Get list of available providers."""
        providers = []
        
        if OPENAI_AVAILABLE:
            providers.append('openai')
        
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            providers.append('huggingface')
        
        return providers


class EmbeddingService:
    """Service for managing embeddings."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize embedding service.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Create embedding generator
        provider = config.get('provider', 'openai')
        
        try:
            self.embedding_generator = EmbeddingFactory.create(provider, config)
            self.logger.info(
                f"Initialized embedding service with provider: {provider}, "
                f"model: {self.embedding_generator.model_name}"
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize embedding generator: {e}")
            raise
    
    def generate_embeddings(self, text: str):
        """
        Generate embeddings for text.
        
        Args:
            text: Text to embed
            
        Returns:
            List[EmbeddingResult]: List of embedding results
        """
        return self.embedding_generator.process_text(text)
    
    @property
    def model_name(self) -> str:
        """Get model name."""
        return self.embedding_generator.model_name
    
    @property
    def provider_name(self) -> str:
        """Get provider name."""
        return self.embedding_generator.provider_name


# Export
__all__ = ['EmbeddingFactory', 'EmbeddingService']
