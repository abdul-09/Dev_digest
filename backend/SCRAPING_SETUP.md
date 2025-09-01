# 🕷️ Knowledge Base Scraping Engine Setup Guide

## 🚀 **Overview**
This guide will help you set up and test the scraping engine for your knowledge base application. The engine includes:
- **Beautiful Soup Scraper** - For static HTML content
- **Selenium Scraper** - For JavaScript-heavy dynamic content
- **Celery Background Tasks** - For asynchronous scraping operations
- **Content Processing** - Automatic tagging, categorization, and analysis
- **API Management** - REST endpoints for controlling scraping operations

## 📋 **Prerequisites**

### 1. Install Python Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Install System Dependencies

#### For Windows:
- **Chrome Browser** - Required for Selenium scraping
- **ChromeDriver** - Download from [ChromeDriver Downloads](https://chromedriver.chromium.org/)
  - Extract and add to your PATH or place in the same directory as your Python executable

#### For Linux/macOS:
```bash
# Install Chrome
sudo apt-get install google-chrome-stable  # Ubuntu/Debian
brew install --cask google-chrome          # macOS

# Install ChromeDriver
sudo apt-get install chromium-chromedriver  # Ubuntu/Debian
brew install chromedriver                   # macOS
```

### 3. Install Redis (Required for Celery)
```bash
# Windows (using WSL or Docker)
# Option 1: Use Docker
docker run -d -p 6379:6379 redis:alpine

# Option 2: Use WSL and install Redis
sudo apt-get install redis-server

# macOS
brew install redis
brew services start redis

# Linux
sudo apt-get install redis-server
sudo systemctl start redis-server
```

## ⚙️ **Configuration**

### 1. Environment Variables
Create a `.env` file in the `backend` directory:
```bash
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True

# Database
DATABASE_URL=sqlite:///db.sqlite3

# Redis (Celery)
REDIS_URL=redis://localhost:6379/0

# Scraping Settings
SCRAPING_TIMEOUT=30
SCRAPING_DELAY=2
MAX_RETRIES=3
```

### 2. Update Django Settings
The scraping configuration is already added to `settings.py`:
- Celery broker and result backend
- Scraping timeouts and delays
- User agent configuration

## 🚀 **Starting the Services**

### 1. Start Redis
```bash
# If using Docker
docker run -d -p 6379:6379 redis:alpine

# If installed locally
redis-server
```

### 2. Start Celery Worker
```bash
cd backend
celery -A knowledge_base worker --loglevel=info
```

### 3. Start Celery Beat (for scheduled tasks)
```bash
cd backend
celery -A knowledge_base beat --loglevel=info
```

### 4. Start Django Server
```bash
cd backend
python manage.py runserver
```

## 🧪 **Testing the Scraping Engine**

### 1. Create a Test Knowledge Source
First, create a superuser and add a knowledge source through Django admin:
```bash
python manage.py createsuperuser
```

Then visit `http://localhost:8000/admin/` and add a knowledge source.

### 2. Test Manual Scraping
Use the Django management command to test scraping:
```bash
# Scrape a specific source
python manage.py scrape_source <source_id>

# Scrape a specific URL
python manage.py scrape_source <source_id> --url "https://example.com/article"

# Use Selenium for JavaScript-heavy pages
python manage.py scrape_source <source_id> --url "https://example.com/article" --use-selenium

# Force scrape inactive sources
python manage.py scrape_source <source_id> --force
```

### 3. Test API Endpoints
Use the REST API endpoints to control scraping:

#### Start Scraping Jobs
```bash
# Start scraping for a specific source
curl -X POST http://localhost:8000/api/scraping/start-source-job/ \
  -H "Authorization: Bearer <your-jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{"source_id": 1}'

# Start scraping all sources
curl -X POST http://localhost:8000/api/scraping/start-all-sources/ \
  -H "Authorization: Bearer <your-jwt-token>"

# Scrape a specific URL
curl -X POST http://localhost:8000/api/scraping/scrape-url/ \
  -H "Authorization: Bearer <your-jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article", "source_id": 1, "use_selenium": false}'
```

#### Monitor Scraping Progress
```bash
# Get scraping statistics
curl -X GET http://localhost:8000/api/scraping/stats/ \
  -H "Authorization: Bearer <your-jwt-token>"

# Get recent scraped articles
curl -X GET http://localhost:8000/api/scraping/recent-articles/ \
  -H "Authorization: Bearer <your-jwt-token>"

# Check task status
curl -X GET http://localhost:8000/api/scraping/task-status/<task_id>/ \
  -H "Authorization: Bearer <your-jwt-token>"
```

## 🔧 **Troubleshooting**

### Common Issues:

#### 1. ChromeDriver Not Found
**Error**: `selenium.common.exceptions.WebDriverException: Message: unknown error: cannot find Chrome binary`
**Solution**: Ensure Chrome is installed and ChromeDriver is in your PATH

#### 2. Redis Connection Failed
**Error**: `redis.exceptions.ConnectionError: Error 111 connecting to localhost:6379`
**Solution**: Start Redis server or check if it's running on the correct port

#### 3. Celery Worker Not Starting
**Error**: `ModuleNotFoundError: No module named 'scraping'`
**Solution**: Ensure the scraping app is added to `INSTALLED_APPS` in Django settings

#### 4. Permission Denied for Scraping
**Error**: `403 Forbidden` when calling scraping endpoints
**Solution**: Ensure you're using an admin user account or have proper permissions

### Debug Mode
Enable debug logging in Django settings:
```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'scraping': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```

## 📊 **Monitoring & Maintenance**

### 1. Celery Monitoring
Monitor Celery tasks using Flower (optional):
```bash
pip install flower
celery -A knowledge_base flower
```
Visit `http://localhost:5555` to monitor tasks.

### 2. Log Analysis
Check logs for scraping errors and performance:
```bash
# View Django logs
tail -f backend/logs/django.log

# View Celery worker logs
tail -f backend/logs/celery.log
```

### 3. Performance Tuning
Adjust scraping settings in `settings.py`:
```python
# Increase timeout for slow sites
SCRAPING_TIMEOUT = 60

# Reduce delay between requests
SCRAPING_DELAY = 1

# Increase retry attempts
MAX_RETRIES = 5
```

## 🎯 **Next Steps**

### 1. Implement URL Discovery
The current implementation includes placeholder functions for:
- `discover_article_urls()` - Finding new articles on source sites
- `find_relevant_articles()` - Content recommendation engine

### 2. Add More Scrapers
Extend the system with:
- RSS feed scrapers
- API-based content fetchers
- Social media scrapers

### 3. Enhanced Content Processing
Improve content analysis with:
- Machine learning-based tagging
- Sentiment analysis
- Content quality scoring

### 4. Scheduling & Automation
Set up automated scraping:
- Daily content updates
- Source health monitoring
- Content deduplication

## 🎉 **Success!**
Your scraping engine is now ready to automatically collect and process content from the web! The system will:
- Respect rate limits and be polite to websites
- Handle both static and dynamic content
- Process and categorize articles automatically
- Provide a robust API for management
- Scale with background task processing

Happy scraping! 🕷️✨
