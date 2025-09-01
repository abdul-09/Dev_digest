from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from scraping.services import ScrapingManager
from core.models import KnowledgeSource, Article
from django.db import transaction
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Manually scrape a knowledge source'

    def add_arguments(self, parser):
        parser.add_argument(
            'source_id',
            type=int,
            help='ID of the knowledge source to scrape'
        )
        parser.add_argument(
            '--url',
            type=str,
            help='Specific URL to scrape (optional)'
        )
        parser.add_argument(
            '--use-selenium',
            action='store_true',
            help='Use Selenium for JavaScript-heavy pages'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force scraping even if source is inactive'
        )

    def handle(self, *args, **options):
        source_id = options['source_id']
        specific_url = options.get('url')
        use_selenium = options.get('use_selenium', False)
        force = options.get('force', False)

        try:
            # Get the knowledge source
            try:
                source = KnowledgeSource.objects.get(id=source_id)
            except KnowledgeSource.DoesNotExist:
                raise CommandError(f'Knowledge source with ID {source_id} does not exist')

            # Check if source is active (unless forced)
            if not source.is_active and not force:
                raise CommandError(f'Source "{source.name}" is not active. Use --force to override.')

            self.stdout.write(
                self.style.SUCCESS(f'Starting to scrape source: {source.name}')
            )

            # Initialize scraping manager
            scraping_manager = ScrapingManager()

            try:
                if specific_url:
                    # Scrape specific URL
                    self.stdout.write(f'Scraping specific URL: {specific_url}')
                    scraped_data = scraping_manager.scrape_url(specific_url, use_selenium)
                    
                    if scraped_data:
                        self._save_article(scraped_data, source, specific_url)
                        self.stdout.write(
                            self.style.SUCCESS(f'Successfully scraped: {specific_url}')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'Failed to scrape: {specific_url}')
                        )
                else:
                    # Scrape the source's main URL
                    self.stdout.write(f'Scraping source URL: {source.url}')
                    scraped_data = scraping_manager.scrape_url(source.url, use_selenium)
                    
                    if scraped_data:
                        self._save_article(scraped_data, source, source.url)
                        self.stdout.write(
                            self.style.SUCCESS(f'Successfully scraped source: {source.name}')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'Failed to scrape source: {source.name}')
                        )

                # Update source last scraped time
                source.last_scraped = timezone.now()
                source.save()

                self.stdout.write(
                    self.style.SUCCESS('Scraping completed successfully!')
                )

            finally:
                # Cleanup resources
                scraping_manager.cleanup()

        except Exception as e:
            logger.error(f'Error in scrape_source command: {e}')
            raise CommandError(f'Scraping failed: {e}')

    def _save_article(self, scraped_data, source, url):
        """Save scraped article to database"""
        try:
            # Check if article already exists
            existing_article = Article.objects.filter(url=url).first()
            if existing_article:
                self.stdout.write(f'Updating existing article: {existing_article.title}')
                article = existing_article
            else:
                self.stdout.write('Creating new article')
                article = Article()

            # Update article with scraped data
            with transaction.atomic():
                article.title = scraped_data['metadata']['title'] or 'Untitled'
                article.url = url
                article.summary = scraped_data['processed_content'].get('summary', '')
                article.content = scraped_data['content']
                article.source = source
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

                # Save the article
                article.save()

                self.stdout.write(
                    self.style.SUCCESS(f'Article saved: {article.title}')
                )

        except Exception as e:
            logger.error(f'Error saving article: {e}')
            raise CommandError(f'Failed to save article: {e}')
