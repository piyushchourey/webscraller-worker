"""Base embedding interface."""
import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingResult:
    """Result of embedding generation."""
    text_chunk: str
    embedding_vector: List[float]
    chunk_index: int
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class TextChunk:
    """Container for text chunk."""
    text: str
    chunk_index: int
    start_pos: int
    end_pos: int
    metadata: Optional[Dict[str, Any]] = None


class BaseEmbedding(ABC):
    """Base class for embedding generators."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize embedding generator.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.chunk_size = config.get('chunk_size', 512)
        self.chunk_overlap = config.get('chunk_overlap', 50)
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def chunk_text(self, text: str) -> List[TextChunk]:
        """
        Split text into chunks for embedding.
        
        Args:
            text: Text to chunk
            
        Returns:
            List[TextChunk]: List of text chunks
        """
        if not text:
            return []
        
        chunks = []
        words = text.split()
        
        if not words:
            return []
        
        # Calculate chunk size in words (approximate)
        words_per_chunk = self.chunk_size // 4  # Rough estimate: 4 chars per word
        overlap_words = self.chunk_overlap // 4
        
        chunk_index = 0
        start_idx = 0
        
        while start_idx < len(words):
            end_idx = min(start_idx + words_per_chunk, len(words))
            
            chunk_words = words[start_idx:end_idx]
            chunk_text = ' '.join(chunk_words)
            
            # Calculate character positions
            start_pos = len(' '.join(words[:start_idx]))
            end_pos = start_pos + len(chunk_text)
            
            chunk = TextChunk(
                text=chunk_text,
                chunk_index=chunk_index,
                start_pos=start_pos,
                end_pos=end_pos
            )
            chunks.append(chunk)
            
            # Move to next chunk with overlap
            start_idx = end_idx - overlap_words
            if start_idx >= len(words):
                break
            
            chunk_index += 1
        
        self.logger.debug(f"Created {len(chunks)} chunks from text of length {len(text)}")
        return chunks
    
    @abstractmethod
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a batch of texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        pass
    
    def process_text(self, text: str) -> List[EmbeddingResult]:
        """
        Process text: chunk and generate embeddings.
        
        Args:
            text: Text to process
            
        Returns:
            List[EmbeddingResult]: List of embedding results
        """
        # Chunk text
        chunks = self.chunk_text(text)
        
        if not chunks:
            return []
        
        # Extract text from chunks
        chunk_texts = [chunk.text for chunk in chunks]
        
        # Generate embeddings
        embeddings = self.generate_embeddings(chunk_texts)
        
        # Combine results
        results = []
        for chunk, embedding in zip(chunks, embeddings):
            result = EmbeddingResult(
                text_chunk=chunk.text,
                embedding_vector=embedding,
                chunk_index=chunk.chunk_index,
                metadata={
                    'start_pos': chunk.start_pos,
                    'end_pos': chunk.end_pos,
                    'chunk_length': len(chunk.text)
                }
            )
            results.append(result)
        
        return results
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Get model name."""
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get provider name."""
        pass
