"""Video scraper with transcription support."""
import logging
import re
from typing import Optional, Dict, Any
from urllib.parse import urlparse, parse_qs

try:
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound
    YOUTUBE_TRANSCRIPT_AVAILABLE = True
except ImportError:
    YOUTUBE_TRANSCRIPT_AVAILABLE = False
    logging.warning("youtube-transcript-api not available. Video transcription disabled.")

from src.scrapers.base import BaseScraper, ScrapedData, ScraperContentType

logger = logging.getLogger(__name__)


class VideoScraper(BaseScraper):
    """Scraper for video content with transcription support."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize video scraper."""
        super().__init__(config)
        
        if not YOUTUBE_TRANSCRIPT_AVAILABLE:
            self.logger.warning("Video transcription is disabled. Install youtube-transcript-api to enable.")
    
    def can_handle(self, url: str, content_type: Optional[str] = None) -> bool:
        """Check if this scraper can handle video content."""
        if not YOUTUBE_TRANSCRIPT_AVAILABLE:
            return False
        
        # Check for YouTube URLs
        return self._is_youtube_url(url)
    
    def _is_youtube_url(self, url: str) -> bool:
        """Check if URL is a YouTube video."""
        youtube_patterns = [
            r'(https?://)?(www\.)?(youtube\.com/watch\?v=)',
            r'(https?://)?(www\.)?(youtube\.com/embed/)',
            r'(https?://)?(www\.)?(youtu\.be/)',
            r'(https?://)?(www\.)?(youtube\.com/v/)',
        ]
        return any(re.search(pattern, url, re.IGNORECASE) for pattern in youtube_patterns)
    
    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract YouTube video ID from URL."""
        # Pattern 1: youtube.com/watch?v=VIDEO_ID
        match = re.search(r'[?&]v=([^&]+)', url)
        if match:
            return match.group(1)
        
        # Pattern 2: youtu.be/VIDEO_ID
        match = re.search(r'youtu\.be/([^?&]+)', url)
        if match:
            return match.group(1)
        
        # Pattern 3: youtube.com/embed/VIDEO_ID
        match = re.search(r'/embed/([^?&]+)', url)
        if match:
            return match.group(1)
        
        # Pattern 4: youtube.com/v/VIDEO_ID
        match = re.search(r'/v/([^?&]+)', url)
        if match:
            return match.group(1)
        
        return None
    
    def scrape(self, url: str) -> ScrapedData:
        """
        Scrape video and get transcription.
        
        Args:
            url: Video URL
            
        Returns:
            ScrapedData: Scraped video data with transcript as text
        """
        self.logger.info(f"Scraping video: {url}")
        
        if not YOUTUBE_TRANSCRIPT_AVAILABLE:
            return ScrapedData(
                url=url,
                success=False,
                error="Video transcription not available (youtube-transcript-api not installed)",
                content_type=ScraperContentType.VIDEO
            )
        
        try:
            # Extract video ID
            video_id = self._extract_video_id(url)
            if not video_id:
                return ScrapedData(
                    url=url,
                    success=False,
                    error="Could not extract video ID from URL",
                    content_type=ScraperContentType.VIDEO
                )
            
            # Get transcript
            self.logger.info(f"Fetching transcript for video ID: {video_id}")
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            
            # Try to get English transcript first, fallback to any available
            transcript = None
            try:
                transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
            except NoTranscriptFound:
                # Get first available transcript
                available = list(transcript_list)
                if available:
                    transcript = available[0]
                    self.logger.info(f"Using transcript in language: {transcript.language_code}")
            
            if not transcript:
                return ScrapedData(
                    url=url,
                    success=False,
                    error="No transcripts available for this video",
                    content_type=ScraperContentType.VIDEO
                )
            
            # Fetch and format transcript
            transcript_data = transcript.fetch()
            
            # Combine all transcript segments into text
            full_text = ' '.join([entry['text'] for entry in transcript_data])
            
            # Get video metadata if available
            title = f"YouTube Video {video_id}"
            
            metadata = {
                'video_id': video_id,
                'transcript_language': transcript.language_code,
                'transcript_source': 'youtube',
                'is_generated': transcript.is_generated,
                'is_translatable': transcript.is_translatable,
            }
            
            return ScrapedData(
                url=url,
                title=title,
                text_content=full_text,
                success=True,
                content_type=ScraperContentType.VIDEO,
                metadata=metadata,
                language=transcript.language_code,
            )
            
        except TranscriptsDisabled:
            self.logger.warning(f"Transcripts are disabled for video: {url}")
            return ScrapedData(
                url=url,
                success=False,
                error="Transcripts are disabled for this video",
                content_type=ScraperContentType.VIDEO
            )
        
        except Exception as e:
            self.logger.error(f"Error scraping video {url}: {e}")
            return ScrapedData(
                url=url,
                success=False,
                error=str(e),
                content_type=ScraperContentType.VIDEO
            )
    
    def extract_links(self, scraped_data: ScrapedData) -> list:
        """Extract links from video (not applicable)."""
        return []
