import requests
import time
import logging
from typing import Dict, List, Optional, Tuple
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from django.conf import settings
import nltk
import textstat
from datetime import datetime

logger = logging.getLogger(__name__)

class BaseScraper:
    """Base class for all scrapers"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': settings.USER_AGENT
        })
        self.timeout = settings.SCRAPING_TIMEOUT
        self.delay = settings.SCRAPING_DELAY
        self.max_retries = settings.MAX_RETRIES
    
    def _make_request(self, url: str, retries: int = 0) -> Optional[requests.Response]:
        """Make HTTP request with retry logic"""
        try:
            time.sleep(self.delay)  # Respect rate limiting
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            if retries < self.max_retries:
                logger.warning(f"Request failed for {url}, retrying... ({retries + 1}/{self.max_retries})")
                time.sleep(2 ** retries)  # Exponential backoff
                return self._make_request(url, retries + 1)
            else:
                logger.error(f"Failed to fetch {url} after {self.max_retries} retries: {e}")
                return None
    
    def _extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict:
        """Extract common metadata from HTML"""
        metadata = {
            'url': url,
            'title': '',
            'description': '',
            'keywords': [],
            'author': '',
            'published_date': None,
            'language': 'en'
        }
        
        # Title
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = title_tag.get_text().strip()
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            metadata['description'] = meta_desc.get('content', '').strip()
        
        # Meta keywords
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            keywords = meta_keywords.get('content', '').split(',')
            metadata['keywords'] = [k.strip() for k in keywords if k.strip()]
        
        # Author
        author_meta = soup.find('meta', attrs={'name': 'author'})
        if author_meta:
            metadata['author'] = author_meta.get('content', '').strip()
        
        # Published date
        date_meta = soup.find('meta', attrs={'property': 'article:published_time'})
        if date_meta:
            try:
                metadata['published_date'] = datetime.fromisoformat(
                    date_meta.get('content', '').replace('Z', '+00:00')
                )
            except ValueError:
                pass
        
        return metadata

class BeautifulSoupScraper(BaseScraper):
    """Beautiful Soup based scraper for static content"""
    
    def scrape(self, url: str, content_selector: str = None, link_selector: str = None) -> Optional[Dict]:
        """Scrape content using Beautiful Soup"""
        try:
            response = self._make_request(url)
            if not response:
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract metadata
            metadata = self._extract_metadata(soup, url)
            
            # Extract main content
            content = self._extract_main_content(soup, content_selector)
            
            # Extract links
            links = self._extract_links(soup, url, link_selector)
            
            return {
                'metadata': metadata,
                'content': content,
                'links': links,
                'raw_html': str(soup),
                'scraped_at': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Error scraping {url} with BeautifulSoup: {e}")
            return None
    
    def _extract_main_content(self, soup: BeautifulSoup, content_selector: str = None) -> str:
        """Extract main content from HTML"""
        # Use custom selector if provided
        if content_selector:
            content_elem = soup.select_one(content_selector)
            if content_elem:
                # Remove script and style elements
                for script in content_elem(["script", "style"]):
                    script.decompose()
                
                # Get text content
                text = content_elem.get_text(separator=' ', strip=True)
                if len(text) > 100:  # Minimum content length
                    return text
        
        # Common content selectors as fallback
        content_selectors = [
            'article',
            '[role="main"]',
            '.content',
            '.post-content',
            '.entry-content',
            'main',
            '.main-content'
        ]
        
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Remove script and style elements
                for script in content_elem(["script", "style"]):
                    script.decompose()
                
                # Get text content
                text = content_elem.get_text(separator=' ', strip=True)
                if len(text) > 100:  # Minimum content length
                    return text
        
        # Fallback: get body text
        body = soup.find('body')
        if body:
            for script in body(["script", "style", "nav", "header", "footer"]):
                script.decompose()
            return body.get_text(separator=' ', strip=True)
        
        return ""
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str, link_selector: str = None) -> List[Dict]:
        """Extract relevant links from the page"""
        links = []
        
        # Use custom selector if provided
        if link_selector:
            link_elems = soup.select(link_selector)
        else:
            link_elems = soup.find_all('a', href=True)
        
        for link in link_elems:
            href = link.get('href')
            if href:
                # Convert relative URLs to absolute
                if href.startswith('/'):
                    from urllib.parse import urljoin
                    href = urljoin(base_url, href)
                
                # Only include HTTP/HTTPS links
                if href.startswith(('http://', 'https://')):
                    links.append({
                        'url': href,
                        'text': link.get_text().strip(),
                        'title': link.get('title', '')
                    })
        
        return links

class SeleniumScraper(BaseScraper):
    """Selenium based scraper for dynamic JavaScript content"""
    
    def __init__(self):
        super().__init__()
        self.driver = None
    
    def _setup_driver(self):
        """Setup Chrome driver with options"""
        if self.driver is None:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument(f'--user-agent={settings.USER_AGENT}')
            
            try:
                self.driver = webdriver.Chrome(options=chrome_options)
                self.driver.set_page_load_timeout(self.timeout)
            except Exception as e:
                logger.error(f"Failed to setup Chrome driver: {e}")
                return False
        
        return True
    
    def scrape(self, url: str, content_selector: str = None, link_selector: str = None) -> Optional[Dict]:
        """Scrape content using Selenium"""
        try:
            if not self._setup_driver():
                return None
            
            # Navigate to URL
            self.driver.get(url)
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            time.sleep(3)
            
            # Get page source
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Extract metadata
            metadata = self._extract_metadata(soup, url)
            
            # Extract main content
            content = self._extract_main_content(soup, content_selector)
            
            # Extract links
            links = self._extract_links(soup, url, link_selector)
            
            return {
                'metadata': metadata,
                'content': content,
                'links': links,
                'raw_html': page_source,
                'scraped_at': datetime.now()
            }
            
        except TimeoutException:
            logger.error(f"Timeout while scraping {url}")
            return None
        except Exception as e:
            logger.error(f"Error scraping {url} with Selenium: {e}")
            return None
    
    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """Extract main content from HTML (same as BeautifulSoup scraper)"""
        # Common content selectors
        content_selectors = [
            'article',
            '[role="main"]',
            '.content',
            '.post-content',
            '.entry-content',
            'main',
            '.main-content'
        ]
        
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Remove script and style elements
                for script in content_elem(["script", "style"]):
                    script.decompose()
                
                # Get text content
                text = content_elem.get_text(separator=' ', strip=True)
                if len(text) > 100:  # Minimum content length
                    return text
        
        # Fallback: get body text
        body = soup.find('body')
        if body:
            for script in body(["script", "style", "nav", "header", "footer"]):
                script.decompose()
            return body.get_text(separator=' ', strip=True)
        
        return ""
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Extract relevant links from the page (same as BeautifulSoup scraper)"""
        links = []
        for link in soup.find_all('a', href=True):
            href = link.get('href')
            if href:
                # Convert relative URLs to absolute
                if href.startswith('/'):
                    from urllib.parse import urljoin
                    href = urljoin(base_url, href)
                
                # Only include HTTP/HTTPS links
                if href.startswith(('http://', 'https://')):
                    links.append({
                        'url': href,
                        'text': link.get_text().strip(),
                        'title': link.get('title', '')
                    })
        
        return links
    
    def close(self):
        """Close the browser driver"""
        if self.driver:
            self.driver.quit()
            self.driver = None

class ContentProcessor:
    """Process and analyze scraped content"""
    
    def __init__(self):
        # Download required NLTK data
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt')
    
    def process_content(self, content: str) -> Dict:
        """Process and analyze content"""
        if not content:
            return {}
        
        # Basic text analysis
        words = content.split()
        sentences = content.split('.')
        
        # Calculate reading time (average 200 words per minute)
        reading_time_minutes = len(words) / 200
        reading_time_display = f"{int(reading_time_minutes)} min read"
        
        # Calculate readability scores
        flesch_reading_ease = textstat.flesch_reading_ease(content)
        flesch_kincaid_grade = textstat.flesch_kincaid_grade(content)
        
        # Extract potential tags (simple keyword extraction)
        tags = self._extract_tags(content)
        
        # Categorize content
        categories = self._categorize_content(content)
        
        return {
            'word_count': len(words),
            'sentence_count': len(sentences),
            'reading_time_minutes': reading_time_minutes,
            'reading_time_display': reading_time_display,
            'flesch_reading_ease': flesch_reading_ease,
            'flesch_kincaid_grade': flesch_kincaid_grade,
            'tags': tags,
            'categories': categories,
            'summary': self._generate_summary(content)
        }
    
    def _extract_tags(self, content: str) -> List[str]:
        """Extract potential tags from content"""
        # Simple keyword extraction (can be enhanced with ML)
        common_tech_keywords = [
            'python', 'javascript', 'react', 'vue', 'angular', 'nodejs',
            'django', 'flask', 'fastapi', 'docker', 'kubernetes', 'aws',
            'machine learning', 'ai', 'data science', 'devops', 'git',
            'sql', 'nosql', 'mongodb', 'postgresql', 'redis', 'celery'
        ]
        
        content_lower = content.lower()
        found_tags = []
        
        for keyword in common_tech_keywords:
            if keyword in content_lower:
                found_tags.append(keyword.title())
        
        return found_tags[:10]  # Limit to 10 tags
    
    def _categorize_content(self, content: str) -> List[str]:
        """Categorize content based on keywords"""
        content_lower = content.lower()
        categories = []
        
        # Programming languages
        if any(lang in content_lower for lang in ['python', 'javascript', 'java', 'go', 'rust']):
            categories.append('Programming')
        
        # Web development
        if any(tech in content_lower for tech in ['react', 'vue', 'angular', 'html', 'css']):
            categories.append('Web Development')
        
        # DevOps
        if any(tech in content_lower for tech in ['docker', 'kubernetes', 'ci/cd', 'devops']):
            categories.append('DevOps')
        
        # AI/ML
        if any(tech in content_lower for tech in ['machine learning', 'ai', 'neural network', 'tensorflow']):
            categories.append('AI/ML')
        
        # Cloud
        if any(tech in content_lower for tech in ['aws', 'azure', 'gcp', 'cloud']):
            categories.append('Cloud Computing')
        
        return categories if categories else ['Technology']
    
    def _generate_summary(self, content: str, max_length: int = 200) -> str:
        """Generate a summary of the content"""
        if len(content) <= max_length:
            return content
        
        # Simple summary: take first few sentences
        sentences = content.split('.')
        summary = ""
        
        for sentence in sentences:
            if len(summary + sentence) < max_length:
                summary += sentence + "."
            else:
                break
        
        return summary.strip()

class ScrapingManager:
    """Manages scraping operations and content processing"""
    
    def __init__(self):
        self.bs_scraper = BeautifulSoupScraper()
        self.selenium_scraper = SeleniumScraper()
        self.content_processor = ContentProcessor()
    
    def scrape_url(self, url: str, use_selenium: bool = False,
                   content_selector: str = None, link_selector: str = None) -> Optional[Dict]:
        """Scrape a URL and process the content"""
        try:
            # Choose scraper based on requirements
            if use_selenium:
                scraped_data = self.selenium_scraper.scrape(url, content_selector, link_selector)
            else:
                scraped_data = self.bs_scraper.scrape(url, content_selector, link_selector)
            
            if not scraped_data:
                return None
            
            # Process the content
            processed_content = self.content_processor.process_content(
                scraped_data['content']
            )
            
            # Combine scraped data with processed content
            result = {
                **scraped_data,
                'processed_content': processed_content
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in scraping manager for {url}: {e}")
            return None
    
    def cleanup(self):
        """Cleanup resources"""
        self.selenium_scraper.close()
