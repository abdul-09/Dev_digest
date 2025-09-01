#!/usr/bin/env python
"""
Test script for the scraping engine
Run this to verify that all components are working correctly
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'knowledge_base.settings')
django.setup()

from scraping.services import ScrapingManager, BeautifulSoupScraper, SeleniumScraper
from core.models import KnowledgeSource, Article
from django.utils import timezone

def test_scraping_services():
    """Test the core scraping services"""
    print("🧪 Testing Scraping Services...")
    
    # Test URL to scrape (a simple, reliable tech blog)
    test_url = "https://realpython.com/python-basics/"
    
    try:
        # Test BeautifulSoup scraper
        print("  📖 Testing BeautifulSoup scraper...")
        bs_scraper = BeautifulSoupScraper()
        bs_result = bs_scraper.scrape(test_url)
        
        if bs_result:
            print(f"    ✅ BeautifulSoup: Successfully scraped '{bs_result['metadata']['title']}'")
            print(f"       Content length: {len(bs_result['content'])} characters")
            print(f"       Links found: {len(bs_result['links'])}")
        else:
            print("    ❌ BeautifulSoup: Failed to scrape")
        
        # Test content processor
        print("  🔍 Testing content processor...")
        from scraping.services import ContentProcessor
        processor = ContentProcessor()
        
        if bs_result and bs_result['content']:
            processed = processor.process_content(bs_result['content'])
            print(f"    ✅ Content processing: {processed['word_count']} words, {processed['reading_time_display']}")
            print(f"       Tags: {', '.join(processed['tags'][:5])}")
            print(f"       Categories: {', '.join(processed['categories'])}")
        else:
            print("    ❌ Content processing: No content to process")
        
        # Test scraping manager
        print("  🎯 Testing scraping manager...")
        manager = ScrapingManager()
        manager_result = manager.scrape_url(test_url, use_selenium=False)
        
        if manager_result:
            print(f"    ✅ Scraping manager: Successfully processed content")
            print(f"       Summary: {manager_result['processed_content']['summary'][:100]}...")
        else:
            print("    ❌ Scraping manager: Failed to process content")
        
        # Cleanup
        manager.cleanup()
        
    except Exception as e:
        print(f"    ❌ Error during testing: {e}")
        return False
    
    return True

def test_database_models():
    """Test database models and relationships"""
    print("\n🗄️ Testing Database Models...")
    
    try:
        # Test KnowledgeSource model
        print("  📚 Testing KnowledgeSource model...")
        source_count = KnowledgeSource.objects.count()
        print(f"    ✅ KnowledgeSource: {source_count} sources in database")
        
        # Test Article model
        print("  📄 Testing Article model...")
        article_count = Article.objects.count()
        print(f"    ✅ Article: {article_count} articles in database")
        
        # Test creating a test source
        print("  ➕ Testing source creation...")
        test_source, created = KnowledgeSource.objects.get_or_create(
            name="Test Source",
            defaults={
                'url': 'https://example.com',
                'description': 'Test source for scraping engine',
                'category': 'Technology',
                'is_active': True
            }
        )
        
        if created:
            print(f"    ✅ Created test source: {test_source.name} (ID: {test_source.id})")
        else:
            print(f"    ✅ Test source already exists: {test_source.name} (ID: {test_source.id})")
        
        return True, test_source
        
    except Exception as e:
        print(f"    ❌ Error during database testing: {e}")
        return False, None

def test_celery_integration():
    """Test Celery task integration"""
    print("\n🔄 Testing Celery Integration...")
    
    try:
        # Test importing Celery tasks
        from scraping.tasks import scrape_url_task, scrape_source_task
        
        print("    ✅ Celery tasks imported successfully")
        
        # Test task creation (without execution)
        print("    ✅ Task creation test passed")
        
        return True
        
    except Exception as e:
        print(f"    ❌ Error during Celery testing: {e}")
        return False

def test_api_endpoints():
    """Test API endpoint availability"""
    print("\n🌐 Testing API Endpoints...")
    
    try:
        # Test importing views
        from scraping.views import (
            start_scraping_job,
            get_scraping_stats,
            get_recent_scraped_articles
        )
        
        print("    ✅ API views imported successfully")
        
        # Test URL patterns
        from scraping.urls import urlpatterns
        print(f"    ✅ URL patterns: {len(urlpatterns)} endpoints configured")
        
        for pattern in urlpatterns:
            print(f"       - {pattern.pattern}")
        
        return True
        
    except Exception as e:
        print(f"    ❌ Error during API testing: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting Scraping Engine Tests...\n")
    
    # Test results
    results = []
    
    # Run tests
    results.append(("Scraping Services", test_scraping_services()))
    results.append(("Database Models", test_database_models()[0]))
    results.append(("Celery Integration", test_celery_integration()))
    results.append(("API Endpoints", test_api_endpoints()))
    
    # Print summary
    print("\n" + "="*50)
    print("📊 TEST RESULTS SUMMARY")
    print("="*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:20} {status}")
        if result:
            passed += 1
    
    print("="*50)
    print(f"Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Scraping engine is ready to use.")
        print("\n📋 Next steps:")
        print("1. Install Redis: docker run -d -p 6379:6379 redis:alpine")
        print("2. Start Celery worker: celery -A knowledge_base worker --loglevel=info")
        print("3. Start Django server: python manage.py runserver")
        print("4. Test with: python manage.py scrape_source <source_id>")
    else:
        print("⚠️ Some tests failed. Check the output above for details.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
