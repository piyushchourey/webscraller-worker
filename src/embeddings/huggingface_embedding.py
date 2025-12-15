"""HuggingFace embedding implementation."""
import logging
from typing import List, Dict, Any
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logging.warning("sentence-transformers not available. Install to enable HuggingFace embeddings.")

from src.embeddings.base import BaseEmbedding

logger = logging.getLogger(__name__)


class HuggingFaceEmbedding(BaseEmbedding):
    """HuggingFace embedding generator using sentence-transformers."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize HuggingFace embedding generator."""
        super().__init__(config)
        
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "sentence-transformers not installed. "
                "Install with: pip install sentence-transformers"
            )
        
        self._model_name = config.get('model', 'all-MiniLM-L6-v2')
        self.batch_size = config.get('batch_size', 32)
        
        # Load model
        self.logger.info(f"Loading HuggingFace model: {self._model_name}")
        self.model = SentenceTransformer(self._model_name)
        self.logger.info("Model loaded successfully")
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using HuggingFace model.
        
        Args:
            texts: List of text strings
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        if not texts:
            return []
        
        try:
            self.logger.debug(f"Generating embeddings for {len(texts)} texts")
            
            # Generate embeddings
            embeddings = self.model.encode(
                texts,
                batch_size=self.batch_size,
                show_progress_bar=False,
                convert_to_numpy=True
            )
            
            # Convert to list of lists
            embeddings_list = embeddings.tolist()
            
            return embeddings_list
            
        except Exception as e:
            self.logger.error(f"Error generating embeddings: {e}")
            # Return zero vectors
            embedding_dim = self.model.get_sentence_embedding_dimension()
            return [[0.0] * embedding_dim] * len(texts)
    
    @property
    def model_name(self) -> str:
        """Get model name."""
        return self._model_name
    
    @property
    def provider_name(self) -> str:
        """Get provider name."""
        return "huggingface"
