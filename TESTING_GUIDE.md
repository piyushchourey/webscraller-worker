# Testing Guide - Scraping Phase

## Current Status

🟡 **Phase 1: Testing Scraping Only** (Current)
- ✅ Web scraping enabled
- ✅ Database storage enabled
- ❌ Embedding generation disabled
- ❌ LLM processing disabled

## Why This Approach?

Testing in phases ensures:
1. Scraping works correctly first
2. Data is properly stored in database
3. No dependency on external services (OpenAI/Ollama)
4. Faster testing and debugging

## What to Verify

### ✅ Scraping Functionality
- Pages are being fetched
- HTML is parsed correctly
- Text is extracted
- Links are discovered
- Metadata is captured

### ✅ Database Storage
- URL status tracked correctly
- Scraped content stored
- Timestamps recorded
- Error handling works

## Testing Steps

### 1. Setup Database

```powershell
# Initialize database
python cli.py init
```

### 2. Add Test URLs

```powershell
# Add a simple test URL
python cli.py add "https://example.com"

# Add more URLs for testing
python cli.py add "https://en.wikipedia.org/wiki/Web_scraping"
python cli.py add "https://www.python.org"

# Check they were added
python cli.py list
python cli.py stats
```

### 3. Start Worker

```powershell
# Start the worker service
python main.py

# You should see:
# - "Starting Web Scraper Worker Service"
# - "Checking for pending URLs..."
# - "Found X pending URLs to process"
# - For each URL:
#   - "Step 1: Scraping <url>"
#   - "Step 2: Generating embeddings - SKIPPED (disabled for testing)"
#   - "Step 3: LLM processing - SKIPPED (disabled for testing)"
#   - "✓ Scraping completed successfully"
#   - Title and content length displayed
```

### 4. Monitor Logs

```powershell
# In another terminal, tail the logs
Get-Content logs\worker.log -Wait -Tail 20
```

### 5. Check Database

```powershell
# View statistics
python cli.py stats

# Expected output:
# Total URLs:     3
# Pending:        0
# Processing:     0
# Completed:      3
# Failed:         0
```

### 6. Verify Scraped Content

Connect to database and check:

```sql
-- Check URL status
SELECT id, url, status, content_type, created_at, completed_at 
FROM url_status 
ORDER BY id DESC;

-- Check scraped content
SELECT 
    us.url,
    sc.title,
    LENGTH(sc.cleaned_text) as text_length,
    sc.word_count,
    CARDINALITY(sc.internal_links) as internal_links_count,
    CARDINALITY(sc.external_links) as external_links_count
FROM url_status us
JOIN scraped_content sc ON us.id = sc.url_status_id
ORDER BY us.id DESC;

-- View full scraped content for a URL
SELECT 
    title,
    cleaned_text,
    metadata
FROM scraped_content
WHERE url_status_id = 1;
```

## What to Look For

### ✅ Success Indicators

1. **Worker Logs:**
   ```
   ✓ Successfully processed: https://example.com
   - Title: Example Domain
   - Content length: 1234 chars
   ```

2. **Database Records:**
   - `url_status.status` = 'completed'
   - `scraped_content` has data
   - `completed_at` timestamp is set

3. **No Errors:**
   - No failed URLs
   - No error messages in logs
   - No database connection issues

### ❌ Failure Indicators

1. **Status = 'failed':**
   - Check `error_message` column
   - Look in logs for stack traces
   - Common issues:
     - Timeout errors
     - Connection refused
     - Invalid URLs
     - Rate limiting

2. **Empty Content:**
   - Check if website blocks scrapers
   - Verify timeout settings
   - Check robots.txt compliance

3. **Database Errors:**
   - Connection issues
   - Schema problems
   - Transaction failures

## Testing Different Content Types

### HTML Pages
```powershell
python cli.py add "https://example.com"
python cli.py add "https://en.wikipedia.org/wiki/Python"
```

### PDF Documents
```powershell
python cli.py add "https://example.com/sample.pdf"
```

### Different Domains
```powershell
python cli.py add "https://github.com/python"
python cli.py add "https://docs.python.org"
```

## Expected Output

### Console Output
```
==========================================
Checking for pending URLs...
Found 3 pending URLs to process
Processing URL: https://example.com
Step 1: Scraping https://example.com
Step 2: Generating embeddings - SKIPPED (disabled for testing)
Step 3: LLM processing - SKIPPED (disabled for testing)
✓ Scraping completed successfully for https://example.com
  - Title: Example Domain
  - Content length: 1256 chars
✓ Successfully processed: https://example.com
Processing URL: https://python.org
...
Sleeping for 300 seconds...
```

### Log File (logs/worker.log)
```
2025-12-12 10:00:00 - WorkerService - INFO - Checking for pending URLs...
2025-12-12 10:00:00 - WorkerService - INFO - Found 3 pending URLs to process
2025-12-12 10:00:01 - URLProcessor - INFO - Processing URL: https://example.com
2025-12-12 10:00:01 - HTMLScraper - INFO - Scraping HTML: https://example.com
2025-12-12 10:00:02 - URLProcessor - INFO - ✓ Scraping completed successfully
```

## Common Issues & Solutions

### Issue 1: No URLs Being Processed
**Symptom:** "No pending URLs found"
**Solution:**
```powershell
# Check if URLs were added
python cli.py list

# Add test URLs
python cli.py add "https://example.com"
```

### Issue 2: All URLs Fail
**Symptom:** All status = 'failed'
**Solution:**
- Check internet connection
- Verify firewall settings
- Check timeout settings in .env
- Look at error messages in database

### Issue 3: Database Connection Failed
**Symptom:** "Database health check failed"
**Solution:**
```powershell
# Check PostgreSQL is running
psql -U postgres -l

# Verify credentials in .env
# Reinitialize database
python cli.py init
```

### Issue 4: Worker Stops Immediately
**Symptom:** Worker exits after one check
**Solution:**
- Check for exceptions in logs
- Ensure graceful shutdown not triggered
- Verify database connectivity

## Performance Metrics

Track these metrics during testing:

1. **Processing Time:**
   - Check `processing_time_seconds` in database
   - Typical: 2-10 seconds per URL

2. **Success Rate:**
   - Should be > 95% for valid URLs
   - Failed URLs should have clear error messages

3. **Memory Usage:**
   - Monitor with Task Manager
   - Should remain stable over time

4. **Database Growth:**
   - Check table sizes
   - Ensure no memory leaks

## After Successful Testing

Once scraping is working well:

1. ✅ Verify 10+ URLs scraped successfully
2. ✅ Check database has correct data
3. ✅ Review logs for any warnings
4. ✅ Confirm no memory leaks

Then proceed to:
- **Phase 2:** Enable embeddings
- **Phase 3:** Enable LLM processing

See `LLAMA_SETUP.md` for enabling Llama LLM.

## Testing Checklist

- [ ] Database initialized
- [ ] Test URLs added
- [ ] Worker starts without errors
- [ ] URLs being processed
- [ ] Scraped content in database
- [ ] Titles extracted correctly
- [ ] Text content reasonable length
- [ ] Links discovered (if applicable)
- [ ] Status updated to 'completed'
- [ ] No memory leaks
- [ ] Logs show success messages
- [ ] Can stop worker gracefully (Ctrl+C)

## Next Steps

After verifying scraping works:

1. Document any issues found
2. Add more test URLs
3. Test error handling (invalid URLs)
4. Test retry mechanism
5. Ready to enable embeddings and LLM

## Need Help?

Check these files:
- `README.md` - Full documentation
- `QUICKSTART.md` - Setup guide
- `LLAMA_SETUP.md` - Llama installation
- Logs in `logs/worker.log`

Run diagnostics:
```powershell
python cli.py stats
python cli.py list --limit 5
```
