# Llama Setup Guide (Free & Local)

## Why Llama instead of OpenAI?

✅ **Free** - No API costs
✅ **Local** - Runs on your machine, no internet needed
✅ **Privacy** - Your data stays on your machine
✅ **No rate limits** - Use as much as you want

## Prerequisites

You need to install **Ollama** to run Llama models locally.

## Installation Steps

### 1. Install Ollama

**Windows:**
```powershell
# Download and install from: https://ollama.ai/download
# Or use winget:
winget install Ollama.Ollama
```

**Linux/Mac:**
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

### 2. Download Llama Model

```powershell
# Download Llama 2 (7B model - recommended)
ollama pull llama2

# Or for smaller/faster model:
ollama pull llama2:7b

# Or for better quality (larger):
ollama pull llama2:13b
```

### 3. Verify Ollama is Running

```powershell
# Check if Ollama service is running
ollama list

# Test the model
ollama run llama2 "Hello, how are you?"
```

### 4. Install Python Dependencies

```powershell
pip install langchain langchain-community
```

## Configuration

Your `.env` file is already configured for Llama:

```env
LLM_PROVIDER=llama
LLM_MODEL=llama2
LLM_BASE_URL=http://localhost:11434
```

## Available Models

| Model | Size | RAM Required | Speed | Quality |
|-------|------|--------------|-------|---------|
| llama2 | 7B | 8GB | Fast | Good |
| llama2:13b | 13B | 16GB | Medium | Better |
| llama2:70b | 70B | 64GB | Slow | Best |
| codellama | 7B | 8GB | Fast | Code-focused |
| mistral | 7B | 8GB | Fast | Excellent |

To switch models:
```powershell
# Pull the model
ollama pull mistral

# Update .env
LLM_MODEL=mistral
```

## Testing Llama Integration

### Test Ollama directly:
```powershell
# Interactive chat
ollama run llama2

# Single query
ollama run llama2 "Summarize: The quick brown fox jumps over the lazy dog."
```

### Test in Python:
```python
from src.llm.llama import LlamaLLM

config = {
    'model': 'llama2',
    'base_url': 'http://localhost:11434',
    'temperature': 0.7
}

llm = LlamaLLM(config)
response = llm.generate("Hello, tell me a joke!")
print(response)
```

## Current Status - Testing Scraping Only

**Note:** Embedding and LLM processing are currently **DISABLED** for testing.

The worker will:
1. ✅ Scrape websites (HTML/PDF)
2. ✅ Store scraped content in database
3. ❌ Skip embedding generation (disabled)
4. ❌ Skip LLM processing (disabled)

This allows you to verify that scraping works correctly first.

## To Enable Full Pipeline Later

When ready to enable embeddings and LLM:

1. **Edit `src/worker/processor.py`:**
   - Uncomment lines in `process_url()` method
   - Remove the "DISABLED FOR TESTING" sections

2. **Ensure Ollama is running:**
   ```powershell
   ollama serve
   ```

3. **Restart worker:**
   ```powershell
   python main.py
   ```

## Troubleshooting

### "Connection refused" error:
```powershell
# Start Ollama service
ollama serve
```

### "Model not found" error:
```powershell
# Pull the model first
ollama pull llama2
```

### Slow performance:
- Use smaller model: `llama2:7b`
- Close other applications
- Ensure sufficient RAM

### Out of memory:
- Use smaller model
- Reduce batch size in config
- Close other applications

## Performance Tips

1. **First run is slower** - Model loads into RAM
2. **Keep Ollama running** - Faster subsequent requests
3. **Use GPU** - Much faster if you have NVIDIA GPU
4. **Cache responses** - Same prompt = same response

## Comparing with Gemini

| Feature | Llama (Local) | Gemini (Cloud) |
|---------|---------------|----------------|
| Cost | Free | Paid |
| Speed | Fast (after load) | Very Fast |
| Privacy | Complete | Data sent to Google |
| Setup | Install Ollama | Just API key |
| Quality | Good | Excellent |
| Offline | Yes | No |

## Using LangChain (Already Integrated)

The Llama integration uses LangChain, which provides:
- ✅ Easy model switching
- ✅ Prompt templates
- ✅ Chain composition
- ✅ Memory management
- ✅ Streaming support

You can extend it to use other LangChain features:
```python
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate

template = "Summarize this: {text}"
prompt = PromptTemplate(template=template, input_variables=["text"])
chain = LLMChain(llm=llm, prompt=prompt)
```

## Next Steps

1. ✅ Verify Ollama is installed and running
2. ✅ Download llama2 model
3. ✅ Test scraping functionality
4. Later: Enable embeddings and LLM processing
5. Later: Experiment with different models

## Support

- Ollama docs: https://ollama.ai/
- LangChain docs: https://python.langchain.com/
- Llama models: https://ollama.ai/library

Run this to verify everything:
```powershell
ollama list
python -c "from langchain_community.llms import Ollama; print('LangChain OK')"
```
