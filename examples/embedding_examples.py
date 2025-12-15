"""Example of using embeddings directly."""
from src.embeddings.service import EmbeddingService

# Example text
text = """
Artificial intelligence (AI) is transforming the world in profound ways.
Machine learning algorithms can now process vast amounts of data and identify
patterns that humans might miss. Natural language processing enables computers
to understand and generate human language with remarkable accuracy.
"""

# Example 1: Using OpenAI embeddings
print("Example 1: OpenAI Embeddings")
config = {
    'provider': 'openai',
    'model': 'text-embedding-ada-002',
    'api_key': 'your-api-key-here',  # Replace with actual key
    'chunk_size': 200,
    'chunk_overlap': 20,
}

try:
    embedding_service = EmbeddingService(config)
    results = embedding_service.generate_embeddings(text)
    
    print(f"Generated {len(results)} embeddings")
    for i, result in enumerate(results):
        print(f"Chunk {i}: {len(result.text_chunk)} chars, embedding dim: {len(result.embedding_vector)}")
except Exception as e:
    print(f"Error: {e}")

# Example 2: Using HuggingFace embeddings (local, no API key needed)
print("\nExample 2: HuggingFace Embeddings")
config = {
    'provider': 'huggingface',
    'model': 'all-MiniLM-L6-v2',
    'chunk_size': 200,
    'chunk_overlap': 20,
}

try:
    embedding_service = EmbeddingService(config)
    results = embedding_service.generate_embeddings(text)
    
    print(f"Generated {len(results)} embeddings")
    for i, result in enumerate(results):
        print(f"Chunk {i}: {len(result.text_chunk)} chars, embedding dim: {len(result.embedding_vector)}")
except Exception as e:
    print(f"Error: {e}")
