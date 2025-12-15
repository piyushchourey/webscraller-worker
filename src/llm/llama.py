"""Meta Llama LLM integration using LangChain."""
import logging
from typing import Dict, Any, Optional, List
import time

try:
    from langchain_community.llms import Ollama
    from langchain.callbacks.manager import CallbackManager
    from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
    LLAMA_AVAILABLE = True
except ImportError:
    LLAMA_AVAILABLE = False
    logging.warning("LangChain or Ollama not available. Install langchain and langchain-community to enable.")

logger = logging.getLogger(__name__)


class LlamaLLM:
    """Meta Llama LLM processor using LangChain and Ollama."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Llama LLM.
        
        Args:
            config: Configuration dictionary with model, base_url, etc.
        """
        if not LLAMA_AVAILABLE:
            raise ImportError(
                "langchain and langchain-community not installed. "
                "Install with: pip install langchain langchain-community"
            )
        
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Model settings
        self.model_name = config.get('model', 'llama2')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 2048)
        self.base_url = config.get('base_url', 'http://localhost:11434')  # Default Ollama URL
        
        # Initialize Ollama (local Llama model)
        callback_manager = CallbackManager([StreamingStdOutCallbackHandler()]) if config.get('stream', False) else None
        
        self.llm = Ollama(
            model=self.model_name,
            base_url=self.base_url,
            temperature=self.temperature,
            callback_manager=callback_manager
        )
        
        self.logger.info(f"Initialized Llama LLM with model: {self.model_name} at {self.base_url}")
    
    def generate(self, prompt: str, temperature: Optional[float] = None, max_tokens: Optional[int] = None) -> str:
        """
        Generate text using Llama.
        
        Args:
            prompt: Input prompt
            temperature: Temperature for generation (overrides config)
            max_tokens: Max tokens (overrides config)
            
        Returns:
            str: Generated text
        """
        try:
            # Use config values if not provided
            temp = temperature if temperature is not None else self.temperature
            
            # Update temperature if different
            if temp != self.llm.temperature:
                self.llm.temperature = temp
            
            # Generate
            response = self.llm.invoke(prompt)
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error generating with Llama: {e}")
            raise
    
    def summarize(self, text: str, max_length: int = 200) -> str:
        """
        Summarize text.
        
        Args:
            text: Text to summarize
            max_length: Maximum summary length in words
            
        Returns:
            str: Summary
        """
        prompt = f"""Summarize the following text in approximately {max_length} words. 
Be concise and capture the main points:

{text}

Summary:"""
        
        return self.generate(prompt, temperature=0.3)
    
    def extract_key_points(self, text: str, num_points: int = 5) -> List[str]:
        """
        Extract key points from text.
        
        Args:
            text: Text to analyze
            num_points: Number of key points to extract
            
        Returns:
            List[str]: List of key points
        """
        prompt = f"""Extract the {num_points} most important key points from the following text.
Return each point on a new line, starting with a dash (-).

Text:
{text}

Key Points:"""
        
        response = self.generate(prompt, temperature=0.3)
        
        # Parse key points
        points = []
        for line in response.split('\n'):
            line = line.strip()
            if line.startswith('-') or line.startswith('•'):
                point = line[1:].strip()
                if point:
                    points.append(point)
        
        return points[:num_points]
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Extract named entities from text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dict[str, List[str]]: Dictionary of entity types and their values
        """
        prompt = f"""Extract named entities from the following text.
Categorize them into: PERSON, ORGANIZATION, LOCATION, DATE, and OTHER.
Return in this format:
PERSON: entity1, entity2
ORGANIZATION: entity1, entity2
...

Text:
{text}

Entities:"""
        
        response = self.generate(prompt, temperature=0.1)
        
        # Parse entities
        entities = {
            'PERSON': [],
            'ORGANIZATION': [],
            'LOCATION': [],
            'DATE': [],
            'OTHER': []
        }
        
        for line in response.split('\n'):
            line = line.strip()
            if ':' in line:
                parts = line.split(':', 1)
                category = parts[0].strip().upper()
                values = parts[1].strip()
                
                if category in entities:
                    entities[category] = [v.strip() for v in values.split(',') if v.strip()]
        
        return entities
    
    def categorize(self, text: str, categories: Optional[List[str]] = None) -> List[str]:
        """
        Categorize text into predefined categories.
        
        Args:
            text: Text to categorize
            categories: List of possible categories (optional)
            
        Returns:
            List[str]: Relevant categories
        """
        if categories:
            categories_str = ', '.join(categories)
            prompt = f"""Categorize the following text into one or more of these categories: {categories_str}
Return only the relevant category names, separated by commas.

Text:
{text}

Categories:"""
        else:
            prompt = f"""Analyze and categorize the following text into relevant topics or categories.
Return 2-5 category names, separated by commas.

Text:
{text}

Categories:"""
        
        response = self.generate(prompt, temperature=0.3)
        
        # Parse categories
        result_categories = [cat.strip() for cat in response.split(',') if cat.strip()]
        return result_categories
    
    def analyze_sentiment(self, text: str) -> str:
        """
        Analyze sentiment of text.
        
        Args:
            text: Text to analyze
            
        Returns:
            str: Sentiment (positive, negative, neutral)
        """
        prompt = f"""Analyze the sentiment of the following text.
Return only one word: positive, negative, or neutral.

Text:
{text}

Sentiment:"""
        
        response = self.generate(prompt, temperature=0.1).strip().lower()
        
        # Normalize response
        if 'positive' in response:
            return 'positive'
        elif 'negative' in response:
            return 'negative'
        else:
            return 'neutral'
    
    def process_content(self, text: str, title: Optional[str] = None) -> Dict[str, Any]:
        """
        Comprehensive content processing.
        
        Args:
            text: Text to process
            title: Optional title
            
        Returns:
            Dict[str, Any]: Processing results
        """
        self.logger.info("Processing content with Llama")
        
        results = {}
        
        try:
            # Generate summary
            self.logger.debug("Generating summary...")
            results['summary'] = self.summarize(text)
            time.sleep(0.5)  # Rate limiting
            
            # Extract key points
            self.logger.debug("Extracting key points...")
            results['key_points'] = self.extract_key_points(text)
            time.sleep(0.5)
            
            # Extract entities
            self.logger.debug("Extracting entities...")
            results['entities'] = self.extract_entities(text)
            time.sleep(0.5)
            
            # Categorize
            self.logger.debug("Categorizing content...")
            results['categories'] = self.categorize(text)
            time.sleep(0.5)
            
            # Analyze sentiment
            self.logger.debug("Analyzing sentiment...")
            results['sentiment'] = self.analyze_sentiment(text)
            
            self.logger.info("Content processing completed successfully")
            
        except Exception as e:
            self.logger.error(f"Error during content processing: {e}")
            raise
        
        return results


# Export
__all__ = ['LlamaLLM']
