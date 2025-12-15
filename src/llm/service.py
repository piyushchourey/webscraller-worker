"""LLM service factory and manager."""
import logging
from typing import Dict, Any

from src.llm.gemini import GeminiLLM, GEMINI_AVAILABLE
from src.llm.llama import LlamaLLM, LLAMA_AVAILABLE

logger = logging.getLogger(__name__)


class LLMFactory:
    """Factory for creating LLM processors."""
    
    @staticmethod
    def create(provider: str, config: Dict[str, Any]):
        """
        Create LLM processor based on provider.
        
        Args:
            provider: Provider name ('gemini', 'llama')
            config: Configuration dictionary
            
        Returns:
            LLM processor instance
            
        Raises:
            ValueError: If provider is unknown or not available
        """
        provider = provider.lower()
        
        if provider == 'gemini':
            if not GEMINI_AVAILABLE:
                raise ValueError(
                    "Gemini provider not available. "
                    "Install: pip install google-generativeai"
                )
            return GeminiLLM(config)
        
        elif provider == 'llama':
            if not LLAMA_AVAILABLE:
                raise ValueError(
                    "Llama provider not available. "
                    "Install: pip install langchain langchain-community"
                )
            return LlamaLLM(config)
        
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")
    
    @staticmethod
    def get_available_providers() -> list:
        """Get list of available providers."""
        providers = []
        
        if GEMINI_AVAILABLE:
            providers.append('gemini')
        
        if LLAMA_AVAILABLE:
            providers.append('llama')
        
        return providers


class LLMService:
    """Service for managing LLM operations."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize LLM service.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Default to Gemini
        provider = config.get('provider', 'gemini')
        
        try:
            self.llm = LLMFactory.create(provider, config)
            self.logger.info(f"Initialized LLM service with provider: {provider}")
        except Exception as e:
            self.logger.error(f"Failed to initialize LLM: {e}")
            raise
    
    def process_content(self, text: str, title: str = None) -> Dict[str, Any]:
        """
        Process content with LLM.
        
        Args:
            text: Text to process
            title: Optional title
            
        Returns:
            Dict[str, Any]: Processing results
        """
        return self.llm.process_content(text, title)
    
    def summarize(self, text: str, max_length: int = 200) -> str:
        """Summarize text."""
        return self.llm.summarize(text, max_length)
    
    def extract_key_points(self, text: str, num_points: int = 5):
        """Extract key points."""
        return self.llm.extract_key_points(text, num_points)


# Export
__all__ = ['LLMFactory', 'LLMService']
