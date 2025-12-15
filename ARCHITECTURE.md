# Architecture Diagram

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     WEB SCRAPER WORKER SERVICE                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  MAIN WORKER LOOP (runs forever)                                │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Every 5 minutes (configurable):                          │  │
│  │                                                            │  │
│  │  1. Check PostgreSQL database for pending URLs           │  │
│  │  2. Fetch batch of URLs (default: 10)                     │  │
│  │  3. Process each URL through pipeline                     │  │
│  │  4. Update status in database                             │  │
│  │  5. Sleep until next check                                │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  PROCESSING PIPELINE (for each URL)                             │
│                                                                  │
│  Step 1: SCRAPING                                               │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  RecursiveCrawler                                         │  │
│  │  ├─→ HTML Scraper (BeautifulSoup)                        │  │
│  │  │   ├─ Extract title, text, metadata                    │  │
│  │  │   ├─ Find internal/external links                     │  │
│  │  │   └─ Detect images, videos, documents                 │  │
│  │  │                                                         │  │
│  │  ├─→ PDF Scraper (PyPDF2)                                │  │
│  │  │   ├─ Extract text from all pages                      │  │
│  │  │   └─ Extract PDF metadata                             │  │
│  │  │                                                         │  │
│  │  └─→ Video/Image Detection                               │  │
│  │      └─ Identify media URLs for separate processing      │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  Store in: scraped_content table                                │
│                              ↓                                   │
│  Step 2: EMBEDDINGS                                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  EmbeddingService                                         │  │
│  │  ├─ Chunk text (512 chars, 50 overlap)                   │  │
│  │  ├─ Generate embeddings per chunk                        │  │
│  │  │                                                         │  │
│  │  ├─→ OpenAI Provider                                     │  │
│  │  │   └─ text-embedding-ada-002                           │  │
│  │  │                                                         │  │
│  │  └─→ HuggingFace Provider                                │  │
│  │      └─ sentence-transformers (local)                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  Store in: embedding_records table                               │
│                              ↓                                   │
│  Step 3: LLM PROCESSING                                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  GeminiLLM (Google Gemini)                                │  │
│  │  ├─ Summarization                                         │  │
│  │  ├─ Key Point Extraction (5 points)                      │  │
│  │  ├─ Named Entity Recognition                             │  │
│  │  │   └─ PERSON, ORG, LOCATION, DATE, OTHER              │  │
│  │  ├─ Content Categorization                               │  │
│  │  └─ Sentiment Analysis                                   │  │
│  │      └─ positive / negative / neutral                    │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  Store in: llm_processing_results table                         │
│                              ↓                                   │
│  Step 4: UPDATE STATUS                                           │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Update url_status table:                                 │  │
│  │  ├─ status = 'completed' (success)                       │  │
│  │  ├─ status = 'failed' (error)                            │  │
│  │  ├─ status = 'retrying' (retry < max_retries)           │  │
│  │  ├─ completed_at timestamp                               │  │
│  │  └─ processing_time_seconds                              │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  DATA STORAGE (PostgreSQL)                                      │
│                                                                  │
│  url_status (main table)                                         │
│  ├─ id, url, status, content_type                               │
│  ├─ depth, parent_url_id                                         │
│  ├─ created_at, updated_at, started_at, completed_at            │
│  └─ error_message, retry_count, processing_time_seconds         │
│                                                                  │
│  scraped_content                                                 │
│  ├─ url_status_id (FK)                                          │
│  ├─ title, cleaned_text, raw_html                               │
│  ├─ internal_links, external_links                              │
│  └─ images, videos, documents, metadata                         │
│                                                                  │
│  embedding_records                                               │
│  ├─ url_status_id (FK)                                          │
│  ├─ chunk_index, chunk_text                                     │
│  ├─ embedding_vector (JSON array)                               │
│  └─ embedding_model, embedding_provider                         │
│                                                                  │
│  llm_processing_results                                          │
│  ├─ url_status_id (FK)                                          │
│  ├─ summary, key_points, entities, categories, sentiment        │
│  └─ model_name, tokens_used, processing_time_seconds            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  EXTERNAL SERVICES                                               │
│                                                                  │
│  ┌────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │  Websites  │  │   OpenAI     │  │    Google    │           │
│  │  (Target)  │  │  Embeddings  │  │    Gemini    │           │
│  └────────────┘  └──────────────┘  └──────────────┘           │
│        ↑                ↑                   ↑                    │
│        │                │                   │                    │
│     HTTP            REST API            REST API                │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  MANAGEMENT INTERFACES                                           │
│                                                                  │
│  CLI Tool (cli.py)                                               │
│  ├─ init         → Initialize database                          │
│  ├─ add          → Add single URL                               │
│  ├─ add-many     → Add URLs from file                           │
│  ├─ stats        → Show statistics                              │
│  ├─ list         → List pending URLs                            │
│  └─ reset-failed → Reset failed URLs                            │
│                                                                  │
│  Direct Database Access (SQL)                                    │
│  └─ INSERT INTO url_status (url, status) VALUES (?, 'pending')  │
│                                                                  │
│  Programmatic (Python)                                           │
│  └─ Use DatabaseManager and utility functions                   │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  CONFIGURATION                                                   │
│                                                                  │
│  Environment Variables (.env)                                    │
│  ├─ Database: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD  │
│  ├─ Scraper: MAX_DEPTH, TIMEOUT, DELAY, MAX_RETRIES            │
│  ├─ Embeddings: PROVIDER, MODEL, API_KEY, CHUNK_SIZE           │
│  ├─ LLM: API_KEY, MODEL, TEMPERATURE, MAX_TOKENS               │
│  └─ Worker: CHECK_INTERVAL, BATCH_SIZE, MAX_WORKERS            │
│                                                                  │
│  Pydantic Settings (config/settings.py)                         │
│  └─ Type-safe, validated configuration management               │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  MONITORING & LOGGING                                            │
│                                                                  │
│  Logging System                                                  │
│  ├─ logs/worker.log (rotating, 10MB, 5 backups)                │
│  ├─ Console output                                               │
│  └─ Configurable log level (DEBUG, INFO, WARNING, ERROR)        │
│                                                                  │
│  Error Handling                                                  │
│  ├─ Automatic retries (max 3 attempts)                          │
│  ├─ Error messages stored in database                           │
│  ├─ Graceful shutdown (SIGINT/SIGTERM)                         │
│  └─ Database transaction rollback on errors                     │
└─────────────────────────────────────────────────────────────────┘
```

## Component Interactions

```
┌──────────┐
│   CLI    │ ─────→ Add URLs to Database
└──────────┘
     
┌──────────┐        ┌──────────┐        ┌──────────┐
│  Worker  │ ───→   │   URL    │ ───→   │ Scraper  │
│ Service  │ Check  │ Processor│ Scrape │ Factory  │
└──────────┘        └──────────┘        └──────────┘
     ↓                   ↓                     ↓
     ↓                   ↓              ┌─────────────┐
     ↓                   ↓              │HTML Scraper │
     ↓                   ↓              │PDF Scraper  │
     ↓                   ↓              └─────────────┘
     ↓                   ↓
     ↓              ┌──────────┐        ┌──────────┐
     ↓              │Embedding │ ───→   │ OpenAI/  │
     ↓              │ Service  │ Generate│HuggingFace│
     ↓              └──────────┘        └──────────┘
     ↓                   ↓
     ↓              ┌──────────┐        ┌──────────┐
     ↓              │   LLM    │ ───→   │  Gemini  │
     ↓              │ Service  │ Process│   API    │
     ↓              └──────────┘        └──────────┘
     ↓                   ↓
     ↓              ┌──────────┐
     └──────────→   │ Database │
         Update     │PostgreSQL│
         Status     └──────────┘
```

## Data Flow

```
URL Input
    ↓
[Database: url_status] status = 'pending'
    ↓
Worker picks up URL
    ↓
[Database: url_status] status = 'processing'
    ↓
Scraping Phase
    ↓
[Database: scraped_content] ← Store raw content
    ↓
Embedding Phase
    ↓
[Database: embedding_records] ← Store vectors
    ↓
LLM Processing Phase
    ↓
[Database: llm_processing_results] ← Store analysis
    ↓
[Database: url_status] status = 'completed'
    ↓
Done ✓
```

## Status State Machine

```
        ┌─────────┐
        │ PENDING │ ←──────────────┐
        └─────────┘                │
             ↓                     │
        ┌────────────┐             │
        │ PROCESSING │             │
        └────────────┘             │
             ↓                     │
        ┌─────┴──────┐             │
        ↓            ↓             │
   ┌──────────┐  ┌────────┐       │
   │COMPLETED │  │ FAILED │       │
   └──────────┘  └────────┘       │
                     ↓             │
                ┌──────────┐      │
                │ RETRYING │ ─────┘
                └──────────┘
             (if retry < max)
```

This architecture provides:
✓ Scalability - Easy to add multiple workers
✓ Reliability - Error handling and retries
✓ Extensibility - Modular design for new components
✓ Maintainability - Clear separation of concerns
✓ Observability - Comprehensive logging
