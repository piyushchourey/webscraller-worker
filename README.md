# Web Scraper Worker Service

A production-ready Python worker service for recursive web scraping with embedding generation and LLM processing using Google Gemini.

## Features

✨ **Recursive Web Crawling**
- Configurable depth control
- Support for HTML pages and PDF documents
- Automatic content type detection
- Robust error handling and retry logic

🔍 **Content Processing**
- Text extraction and cleaning
- Link discovery (internal/external)
- Media detection (images, videos, documents)

🤖 **Embeddings**
- Multiple providers: OpenAI, HuggingFace
- Configurable chunk size and overlap
- Batch processing support

🧠 **LLM Processing (Gemini)**
- Automatic summarization
- Key point extraction
- Named entity recognition
- Content categorization
- Sentiment analysis

💾 **Database Integration**
- PostgreSQL with SQLAlchemy
- Status tracking (pending, processing, completed, failed)
- Full content and metadata storage
- Relationship mapping (parent URLs, embeddings, LLM results)

⚙️ **Production-Ready**
- Runs as a background service (checks every 5 minutes)
- Configurable via environment variables
- Comprehensive logging with rotation
- Graceful shutdown handling
- Retry mechanism for failed URLs

## Architecture

```
Python Worker Service (runs forever)
        |
        |-- Every 5 min → Check database 'url_status' table
        |
        |-- If status = 'pending' →
        |
        |   1. Recursive Scraping/Crawling
        |      - HTML scraper
        |      - PDF scraper (separate class)
        |      - Video detection
        |
        |   2. Embedding Generation (separate classes)
        |      - OpenAI embeddings
        |      - HuggingFace embeddings
        |
        |   3. LLM Processing (Gemini)
        |      - Summarization
        |      - Key points
        |      - Entities
        |      - Categories
        |      - Sentiment
        |
        |-- Update status → completed / failed
```

## Project Structure

```
webscraller-worker/
├── config/
│   ├── __init__.py
│   └── settings.py           # Configuration management
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── logging.py        # Logging setup
│   │   └── exceptions.py     # Custom exceptions
│   ├── database/
│   │   ├── __init__.py
│   │   ├── models.py         # SQLAlchemy models
│   │   └── connection.py     # Database connection
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── base.py           # Base scraper interface
│   │   ├── html_scraper.py   # HTML scraper
│   │   ├── pdf_scraper.py    # PDF scraper
│   │   └── crawler.py        # Recursive crawler
│   ├── embeddings/
│   │   ├── __init__.py
│   │   ├── base.py           # Base embedding interface
│   │   ├── openai_embedding.py
│   │   ├── huggingface_embedding.py
│   │   └── service.py        # Embedding service
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── gemini.py         # Gemini integration
│   │   └── service.py        # LLM service
│   └── worker/
│       ├── __init__.py
│       ├── processor.py      # URL processing pipeline
│       └── service.py        # Main worker service
├── tests/
│   └── __init__.py
├── logs/                     # Log files (created automatically)
├── .env.example             # Example environment variables
├── .gitignore
├── requirements.txt
├── setup.py
├── main.py                  # Entry point
└── README.md

```

## Installation

### 1. Clone the repository

```bash
cd webscraller-worker
```

### 2. Create virtual environment

```bash
python -m venv venv
.\venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Setup database

Create a PostgreSQL database:

```sql
CREATE DATABASE scraper_db;
```

### 5. Configure environment

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=scraper_db
DB_USER=postgres
DB_PASSWORD=your_password

# Embedding (choose provider)
EMBEDDING_PROVIDER=openai
EMBEDDING_API_KEY=your_openai_key
# OR
EMBEDDING_PROVIDER=huggingface
EMBEDDING_MODEL=all-MiniLM-L6-v2

# LLM (Gemini)
LLM_API_KEY=your_gemini_api_key

# Worker
WORKER_CHECK_INTERVAL=300  # 5 minutes
WORKER_BATCH_SIZE=10
```

## Usage

### Start the worker service

```bash
python main.py
```

The worker will:
1. Initialize database tables (if not exists)
2. Check for pending URLs every 5 minutes
3. Process URLs through the pipeline
4. Run continuously until stopped (Ctrl+C)

### Add URLs to process

Insert URLs into the database:

```python
from sqlalchemy.orm import Session
from src.database.connection import get_db_manager
from src.database.models import URLStatusModel, URLStatus

db_manager = get_db_manager()
db_manager.initialize()

with db_manager.get_session() as db:
    url = URLStatusModel(
        url="https://example.com",
        status=URLStatus.PENDING,
        depth=0
    )
    db.add(url)
    db.commit()
```

Or via SQL:

```sql
INSERT INTO url_status (url, status, depth, created_at, updated_at)
VALUES ('https://example.com', 'pending', 0, NOW(), NOW());
```

## Configuration

All configuration is managed through environment variables (see `.env.example`):

### Database Settings
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`

### Scraper Settings
- `SCRAPER_MAX_DEPTH`: Maximum recursion depth (default: 3)
- `SCRAPER_TIMEOUT`: Request timeout in seconds (default: 30)
- `SCRAPER_MAX_RETRIES`: Maximum retry attempts (default: 3)
- `SCRAPER_DELAY_BETWEEN_REQUESTS`: Delay in seconds (default: 1.0)

### Embedding Settings
- `EMBEDDING_PROVIDER`: openai or huggingface
- `EMBEDDING_MODEL`: Model name
- `EMBEDDING_API_KEY`: API key (for OpenAI)
- `EMBEDDING_CHUNK_SIZE`: Text chunk size (default: 512)
- `EMBEDDING_CHUNK_OVERLAP`: Overlap between chunks (default: 50)

### LLM Settings
- `LLM_API_KEY`: Gemini API key
- `LLM_MODEL`: Model name (default: gemini-pro)
- `LLM_TEMPERATURE`: Temperature (default: 0.7)
- `LLM_MAX_TOKENS`: Max tokens (default: 2048)

### Worker Settings
- `WORKER_CHECK_INTERVAL`: Check interval in seconds (default: 300)
- `WORKER_BATCH_SIZE`: URLs to process per batch (default: 10)
- `WORKER_MAX_WORKERS`: Max concurrent workers (default: 3)

## Database Schema

### url_status
Main table tracking URL processing status

- `id`: Primary key
- `url`: URL to process (unique)
- `status`: pending, processing, completed, failed, retrying
- `content_type`: html, pdf, video, image, document, other
- `depth`: Crawl depth
- `parent_url_id`: Foreign key to parent URL
- `created_at`, `updated_at`, `started_at`, `completed_at`
- `error_message`, `retry_count`, `max_retries`
- `processing_time_seconds`

### scraped_content
Stores scraped content and metadata

- `url_status_id`: Foreign key
- `title`, `raw_html`, `cleaned_text`
- `metadata`: JSON field
- `internal_links`, `external_links`: JSON arrays
- `images`, `videos`, `documents`: JSON arrays
- `content_length`, `word_count`, `language`

### embedding_records
Stores text embeddings

- `url_status_id`: Foreign key
- `chunk_index`, `chunk_text`
- `embedding_vector`: JSON array
- `embedding_model`, `embedding_provider`

### llm_processing_results
Stores LLM processing results

- `url_status_id`: Foreign key
- `model_name`, `prompt`, `response`
- `summary`, `key_points`, `entities`, `categories`, `sentiment`
- `tokens_used`, `processing_time_seconds`

## Development

### Run tests

```bash
pytest
```

### Code formatting

```bash
black .
```

### Linting

```bash
flake8 .
```

## Logging

Logs are stored in `logs/worker.log` with automatic rotation (10MB per file, 5 backups).

Log levels: DEBUG, INFO, WARNING, ERROR

Configure via `LOG_LEVEL` environment variable.

## Error Handling

- Automatic retries for failed URLs (configurable)
- Graceful shutdown on SIGINT/SIGTERM
- Database transaction rollback on errors
- Comprehensive error logging
- Status tracking for each URL

## Extending

### Add a new scraper

1. Create a new scraper class inheriting from `BaseScraper`
2. Implement `can_handle()`, `scrape()`, and `extract_links()` methods
3. Add to `RecursiveCrawler.scrapers` list

### Add a new embedding provider

1. Create a new embedding class inheriting from `BaseEmbedding`
2. Implement `generate_embeddings()`, `model_name`, and `provider_name`
3. Register in `EmbeddingFactory.create()`

## License

MIT License

## Support

For issues and questions, please open an issue on GitHub.
