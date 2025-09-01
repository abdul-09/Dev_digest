import logging
import re
import requests
from celery import shared_task
from django.utils import timezone
from django.db import transaction
from typing import List, Dict, Optional
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from .services import ScrapingManager
from core.models import KnowledgeSource, Article, UserArticleInteraction
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()

@shared_task(bind=True, max_retries=3)
def scrape_url_task(self, url: str, source_id: int, use_selenium: bool = False):
    """Celery task to scrape a single URL"""
    try:
        logger.info(f"Starting to scrape URL: {url}")
        
        # Get the knowledge source
        try:
            source = KnowledgeSource.objects.get(id=source_id)
        except KnowledgeSource.DoesNotExist:
            logger.error(f"Knowledge source {source_id} not found")
            return None
        
        # Initialize scraping manager
        scraping_manager = ScrapingManager()
        
        try:
            # Get custom selectors if available
            content_selector = source.content_selector
            link_selector = source.link_selector
            
            # Scrape the URL with custom selectors
            scraped_data = scraping_manager.scrape_url(
                url,
                use_selenium,
                content_selector,
                link_selector
            )
            
            if not scraped_data:
                logger.warning(f"No data scraped from {url}")
                return None
            
            # Check if article already exists (avoid duplicates)
            existing_article = Article.objects.filter(url=url).first()
            if existing_article:
                logger.info(f"Article already exists for {url}, updating...")
                article = existing_article
            else:
                article = Article()
            
            # Update article with scraped data
            with transaction.atomic():
                # Check for content changes if updating existing article
                if existing_article:
                    content_changed = article.check_for_updates(scraped_data['content'])
                    if content_changed:
                        logger.info(f"Content changed for article: {article.title}")
                        article.change_summary = "Content updated automatically"
                
                article.title = scraped_data['metadata']['title'] or 'Untitled'
                article.url = url
                article.summary = scraped_data['processed_content'].get('summary', '')
                article.content = scraped_data['content']
                article.source = source
                
                # Only set status to published if new article
                if not existing_article:
                    article.status = 'published'
                
                # Set metadata
                if scraped_data['metadata']['published_date']:
                    article.published_date = scraped_data['metadata']['published_date']
                else:
                    article.published_date = timezone.now()
                
                # Set content analysis data
                processed = scraped_data['processed_content']
                article.word_count = processed.get('word_count', 0)
                article.reading_time_display = processed.get('reading_time_display', '')
                article.tags = processed.get('tags', [])
                article.categories = processed.get('categories', [])
                
                # Calculate reading time
                article.calculate_reading_time()
                
                # Save the article
                article.save()
                
                logger.info(f"Successfully scraped and saved article: {article.title}")
                
                # Update source last scraped time
                source.last_scraped = timezone.now()
                source.save()
                
                return {
                    'article_id': article.id,
                    'title': article.title,
                    'status': 'success',
                    'content_changed': content_changed if existing_article else False
                }
        
        finally:
            # Cleanup resources
            scraping_manager.cleanup()
    
    except Exception as exc:
        logger.error(f"Error scraping {url}: {exc}")
        
        # Retry the task
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task for {url} (attempt {self.request.retries + 1})")
            raise self.retry(countdown=60 * (2 ** self.request.retries), exc=exc)
        else:
            logger.error(f"Max retries reached for {url}")
            
            # Update source with error status
            try:
                source = KnowledgeSource.objects.get(id=source_id)
                source.last_error = str(exc)
                source.save()
            except:
                pass
            
            return None

@shared_task(bind=True)
def scrape_source_task(self, source_id: int):
    """Celery task to scrape all URLs from a knowledge source"""
    try:
        logger.info(f"Starting to scrape source {source_id}")
        
        # Get the knowledge source
        try:
            source = KnowledgeSource.objects.get(id=source_id)
        except KnowledgeSource.DoesNotExist:
            logger.error(f"Knowledge source {source_id} not found")
            return None
        
        if not source.is_active:
            logger.info(f"Source {source_id} is not active, skipping")
            return None
        
        # Get URLs to scrape (this would depend on your source structure)
        # For now, we'll assume the source has a base URL and we need to discover articles
        urls_to_scrape = discover_article_urls(source.url, source.category)
        
        if not urls_to_scrape:
            logger.info(f"No URLs discovered for source {source_id}")
            return None
        
        logger.info(f"Discovered {len(urls_to_scrape)} URLs for source {source_id}")
        
        # Create individual scraping tasks for each URL
        tasks = []
        for url in urls_to_scrape:
            # Check if we already have this article
            if not Article.objects.filter(url=url).exists():
                task = scrape_url_task.delay(url, source_id, source.requires_selenium)
                tasks.append(task)
        
        logger.info(f"Created {len(tasks)} scraping tasks for source {source_id}")
        
        return {
            'source_id': source_id,
            'urls_discovered': len(urls_to_scrape),
            'tasks_created': len(tasks),
            'status': 'success'
        }
    
    except Exception as exc:
        logger.error(f"Error in scrape_source_task for source {source_id}: {exc}")
        return None

@shared_task(bind=True)
def scrape_all_sources_task(self):
    """Celery task to scrape all active knowledge sources"""
    try:
        logger.info("Starting to scrape all active sources")
        
        # Get all active sources
        active_sources = KnowledgeSource.objects.filter(is_active=True)
        
        if not active_sources:
            logger.info("No active sources found")
            return None
        
        logger.info(f"Found {active_sources.count()} active sources")
        
        # Create individual source scraping tasks
        tasks = []
        for source in active_sources:
            # Check if it's time to scrape this source
            if should_scrape_source(source):
                task = scrape_source_task.delay(source.id)
                tasks.append(task)
        
        logger.info(f"Created {len(tasks)} source scraping tasks")
        
        return {
            'total_sources': active_sources.count(),
            'tasks_created': len(tasks),
            'status': 'success'
        }
    
    except Exception as exc:
        logger.error(f"Error in scrape_all_sources_task: {exc}")
        return None

@shared_task(bind=True)
def process_user_recommendations_task(self, user_id: int):
    """Celery task to process user recommendations based on scraped content"""
    try:
        logger.info(f"Processing recommendations for user {user_id}")
        
        # Get the user
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            logger.error(f"User {user_id} not found")
            return None
        
        # Get user's technology interests
        user_interests = user.technology_interests or []
        
        if not user_interests:
            logger.info(f"User {user_id} has no technology interests")
            return None
        
        # Find relevant articles based on user interests
        relevant_articles = find_relevant_articles(user_interests, user_id)
        
        logger.info(f"Found {len(relevant_articles)} relevant articles for user {user_id}")
        
        return {
            'user_id': user_id,
            'articles_found': len(relevant_articles),
            'status': 'success'
        }
    
    except Exception as exc:
        logger.error(f"Error in process_user_recommendations_task for user {user_id}: {exc}")
        return None

def discover_article_urls(base_url: str, category: str) -> List[str]:
    """Discover article URLs from a source"""
    try:
        logger.info(f"Discovering article URLs from {base_url}")
        response = requests.get(base_url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        article_links = []
        
        # Common patterns for article links
        patterns = [
            r'\/article\/',
            r'\/blog\/',
            r'\/news\/',
            r'\/post\/',
            r'\/\d{4}\/\d{2}\/\d{2}\/'  # Date-based URLs
        ]
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            if not href.startswith(('http://', 'https://')):
                # Convert relative URL to absolute
                href = urljoin(base_url, href)
            
            # Filter by category if specified
            if category and category.lower() not in href.lower():
                continue
                
            # Check if URL matches article patterns
            if any(re.search(pattern, href) for pattern in patterns):
                article_links.append(href)
        
        # Deduplicate links
        return list(set(article_links))
    
    except Exception as e:
        logger.error(f"Error discovering URLs from {base_url}: {e}")
        return []

def should_scrape_source(source: KnowledgeSource) -> bool:
    """Determine if a source should be scraped based on timing"""
    if not source.last_scraped:
        return True
    
    # Check if enough time has passed since last scrape
    time_since_last = timezone.now() - source.last_scraped
    
    # Default: scrape every 24 hours
    scrape_interval = getattr(source, 'scrape_interval_hours', 24)
    
    return time_since_last.total_seconds() >= (scrape_interval * 3600)

def find_relevant_articles(interests: List[str], user_id: int) -> List[Dict]:
    """Find articles relevant to user interests (placeholder implementation)"""
    # This is a placeholder - in a real implementation, you would:
    # 1. Query articles based on tags, categories, and content
    # 2. Apply relevance scoring
    # 3. Filter out already read/saved articles
    
    # For now, return an empty list
    # TODO: Implement article recommendation logic
    return []
