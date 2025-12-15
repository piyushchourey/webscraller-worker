"""Example of using the scraper directly without the worker."""
from src.scrapers.html_scraper import HTMLScraper
from src.scrapers.pdf_scraper import PDFScraper
from src.scrapers.crawler import RecursiveCrawler

# Example 1: Scrape a single HTML page
print("Example 1: Scraping HTML page")
config = {
    'timeout': 30,
    'max_retries': 3,
    'delay_between_requests': 1.0,
    'user_agent': 'Mozilla/5.0'
}

html_scraper = HTMLScraper(config)
result = html_scraper.scrape("https://example.com")

if result.success:
    print(f"Title: {result.title}")
    print(f"Text length: {len(result.text_content or '')}")
    print(f"Internal links: {len(result.internal_links or [])}")
    print(f"External links: {len(result.external_links or [])}")
else:
    print(f"Error: {result.error}")

# Example 2: Recursive crawling
print("\nExample 2: Recursive crawling")
crawler_config = {
    'max_depth': 2,
    'timeout': 30,
    'max_retries': 3,
    'delay_between_requests': 1.0,
    'same_domain_only': True,
}

crawler = RecursiveCrawler(crawler_config)
results = crawler.crawl("https://example.com", max_depth=1)

print(f"Crawled {len(results)} pages")
for result in results:
    status = "✓" if result.scraped_data.success else "✗"
    print(f"{status} [{result.depth}] {result.url}")

# Example 3: PDF scraping
print("\nExample 3: Scraping PDF")
pdf_scraper = PDFScraper(config)
pdf_result = pdf_scraper.scrape("https://example.com/document.pdf")

if pdf_result.success:
    print(f"PDF Title: {pdf_result.title}")
    print(f"Text length: {len(pdf_result.text_content or '')}")
else:
    print(f"Error: {pdf_result.error}")
