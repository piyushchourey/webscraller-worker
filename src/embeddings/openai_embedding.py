"""OpenAI embedding implementation."""
import logging
from typing import List, Dict, Any
import time

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI not available. Install openai package to enable.")

from src.embeddings.base import BaseEmbedding

logger = logging.getLogger(__name__)


class OpenAIEmbedding(BaseEmbedding):
    """OpenAI embedding generator."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize OpenAI embedding generator."""
        super().__init__(config)
        
        if not OPENAI_AVAILABLE:
            raise ImportError("openai package not installed. Install with: pip install openai")
        
        api_key = config.get('api_key')
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        self.client = OpenAI(api_key=api_key)
        self._model = config.get('model', 'text-embedding-ada-002')
        self.batch_size = config.get('batch_size', 10)
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using OpenAI API.
        
        Args:
            texts: List of text strings
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        if not texts:
            return []
        
        all_embeddings = []
        
        # Process in batches
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            
            try:
                self.logger.debug(f"Generating embeddings for batch {i // self.batch_size + 1}")
                
                response = self.client.embeddings.create(
                    input=batch,
                    model=self._model
                )
                
                # Extract embeddings
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                
                # Rate limiting
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error generating embeddings for batch: {e}")
                # Return zero vectors for failed batch
                embedding_dim = 1536 if 'ada-002' in self._model else 1536
                all_embeddings.extend([[0.0] * embedding_dim] * len(batch))
        
        return all_embeddings
    
    @property
    def model_name(self) -> str:
        """Get model name."""
        return self._model
    
    @property
    def provider_name(self) -> str:
        """Get provider name."""
        return "openai"
