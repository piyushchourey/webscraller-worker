# Quick Start Guide

## 🚀 Getting Started in 5 Minutes

### 1. Install Dependencies

```powershell
# Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install packages
pip install -r requirements.txt
```

### 2. Setup Environment

```powershell
# Copy environment template
cp .env.example .env

# Edit .env with your settings (use notepad or your favorite editor)
notepad .env
```

**Minimum required settings:**
```env
# Database
DB_PASSWORD=your_password

# Embedding (choose one)
EMBEDDING_PROVIDER=huggingface  # No API key needed
# OR
EMBEDDING_PROVIDER=openai
EMBEDDING_API_KEY=sk-...

# LLM (required)
LLM_API_KEY=your_gemini_api_key
```

### 3. Setup Database

```powershell
# Create PostgreSQL database
# Using psql:
psql -U postgres
CREATE DATABASE scraper_db;
\q

# Initialize tables
python cli.py init
```

### 4. Add URLs

```powershell
# Add a single URL
python cli.py add "https://example.com"

# Add multiple URLs from file
# Create urls.txt with one URL per line, then:
python cli.py add-many urls.txt

# Or add programmatically (see examples/basic_usage.py)
```

### 5. Start Worker

```powershell
# Start the worker service
python main.py

# The worker will:
# - Check for pending URLs every 5 minutes
# - Process them through scraping → embedding → LLM pipeline
# - Update status in database
# - Run forever until you stop it (Ctrl+C)
```

### 6. Monitor Progress

```powershell
# In another terminal, check statistics
python cli.py stats

# List pending URLs
python cli.py list --limit 20
```

## 🐳 Docker Quick Start

Even faster with Docker:

```powershell
# 1. Set your Gemini API key
$env:GEMINI_API_KEY="your_gemini_api_key"

# 2. Start everything
docker-compose up -d

# 3. Add URLs
docker-compose exec worker python cli.py add "https://example.com"

# 4. Check logs
docker-compose logs -f worker

# 5. Check stats
docker-compose exec worker python cli.py stats
```

## 📊 Database Tables Created

- `url_status` - Main URL tracking table
- `scraped_content` - Scraped page content
- `embedding_records` - Text embeddings
- `llm_processing_results` - LLM analysis results

## 🔧 Common Commands

```powershell
# CLI commands
python cli.py init              # Initialize database
python cli.py add <url>         # Add URL
python cli.py add-many <file>   # Add URLs from file
python cli.py stats             # Show statistics
python cli.py list              # List pending URLs
python cli.py reset-failed      # Retry failed URLs

# Worker service
python main.py                  # Start worker

# Examples
python examples/basic_usage.py
python examples/scraping_examples.py
python examples/embedding_examples.py
python examples/llm_examples.py
```

## 🎯 What Gets Processed

For each URL, the worker:

1. **Scrapes** the page (HTML, PDF, etc.)
   - Extracts title, text content, links
   - Detects images, videos, documents
   - Stores metadata

2. **Generates Embeddings**
   - Chunks text into manageable pieces
   - Creates vector embeddings
   - Stores for semantic search

3. **LLM Processing** (Gemini)
   - Generates summary
   - Extracts key points
   - Identifies entities
   - Categorizes content
   - Analyzes sentiment

## 📝 Configuration Options

Key settings in `.env`:

```env
# Worker behavior
WORKER_CHECK_INTERVAL=300       # Check every 5 minutes
WORKER_BATCH_SIZE=10            # Process 10 URLs per batch

# Scraper settings
SCRAPER_MAX_DEPTH=3             # Recursive depth
SCRAPER_TIMEOUT=30              # Request timeout
SCRAPER_DELAY_BETWEEN_REQUESTS=1.0  # Be polite

# Embedding settings
EMBEDDING_CHUNK_SIZE=512        # Text chunk size
EMBEDDING_CHUNK_OVERLAP=50      # Overlap between chunks

# LLM settings
LLM_TEMPERATURE=0.7             # Creativity (0-1)
LLM_MAX_TOKENS=2048            # Max response length
```

## 🆘 Troubleshooting

**Database connection failed:**
- Check PostgreSQL is running: `psql -U postgres -l`
- Verify credentials in `.env`

**Import errors:**
- Make sure virtual environment is activated
- Reinstall: `pip install -r requirements.txt`

**API errors:**
- Check API keys are correct in `.env`
- Verify API quotas/limits

**Worker not processing:**
- Check database has pending URLs: `python cli.py stats`
- Check logs in `logs/worker.log`

## 📚 Next Steps

1. Check `README.md` for full documentation
2. Explore `examples/` directory for usage examples
3. Read code comments for customization
4. Add your own scrapers/embeddings/LLM providers

## 🎉 You're Ready!

The worker is now processing URLs in the background. Add more URLs anytime and they'll be processed automatically.
