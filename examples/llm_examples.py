"""Example of using Gemini LLM directly."""
from src.llm.gemini import GeminiLLM

# Example text
text = """
Climate change is one of the most pressing challenges facing humanity today.
Rising global temperatures are causing ice caps to melt, sea levels to rise,
and weather patterns to become more extreme. Scientists warn that without
immediate action to reduce greenhouse gas emissions, the consequences could
be catastrophic for future generations. Renewable energy sources like solar
and wind power offer promising solutions, but require significant investment
and policy changes to implement at scale.
"""

# Initialize Gemini
config = {
    'api_key': 'your-gemini-api-key-here',  # Replace with actual key
    'model': 'gemini-pro',
    'temperature': 0.7,
    'max_tokens': 2048,
}

try:
    llm = GeminiLLM(config)
    
    # Example 1: Summarization
    print("Example 1: Summarization")
    summary = llm.summarize(text, max_length=50)
    print(f"Summary: {summary}\n")
    
    # Example 2: Extract key points
    print("Example 2: Key Points")
    key_points = llm.extract_key_points(text, num_points=3)
    for i, point in enumerate(key_points, 1):
        print(f"{i}. {point}")
    print()
    
    # Example 3: Extract entities
    print("Example 3: Named Entities")
    entities = llm.extract_entities(text)
    for entity_type, values in entities.items():
        if values:
            print(f"{entity_type}: {', '.join(values)}")
    print()
    
    # Example 4: Categorization
    print("Example 4: Categories")
    categories = llm.categorize(text)
    print(f"Categories: {', '.join(categories)}\n")
    
    # Example 5: Sentiment analysis
    print("Example 5: Sentiment")
    sentiment = llm.analyze_sentiment(text)
    print(f"Sentiment: {sentiment}\n")
    
    # Example 6: Comprehensive processing
    print("Example 6: Comprehensive Processing")
    results = llm.process_content(text, title="Climate Change Article")
    print("Summary:", results.get('summary'))
    print("Key Points:", results.get('key_points'))
    print("Sentiment:", results.get('sentiment'))
    print("Categories:", results.get('categories'))

except Exception as e:
    print(f"Error: {e}")
    print("\nMake sure you have:")
    print("1. Installed google-generativeai: pip install google-generativeai")
    print("2. Set your Gemini API key in the config")
