# 📚 Knowledge Base Synchronization System

A full-stack knowledge management application that automatically scrapes, processes, and organizes content from various sources. Built with Django REST Framework backend and Next.js frontend.

## 🚧 Development Status

**Current Phase**: **Advanced Processing** - Content deduplication, change detection **IN DEVELOPMENT**

### ✅ Implemented Features

#### Backend (Django)
- **Authentication System**: JWT-based auth with custom user model
- **User Management**: Registration, login, profile management
- **Knowledge Sources**: CRUD operations for content sources
- **Articles Management**: Full article lifecycle management
- **User Interactions**: Bookmark, read later, reading progress tracking
- **Scraping Engine**: Beautiful Soup + Selenium scrapers with Celery tasks
- **Content Processing**: NLP-based tagging, categorization, and summarization
- **API Endpoints**: RESTful APIs for all core functionality

#### Frontend (Next.js)
- **Authentication Flow**: Login, registration, protected routes
- **Dashboard**: Personalized analytics and quick actions
- **Article Management**: Advanced search, filtering, and sorting
- **Source Management**: Source configuration and scraping controls
- **Bookmark System**: Save, organize, and manage bookmarked content
- **Read Later**: Queue articles for future reading
- **Settings**: User preferences and notification management
- **Responsive Design**: Mobile-first, modern UI with Tailwind CSS

### 🚧 In Development

- **Advanced Processing**: Content deduplication, change detection
- **Integration Features**: SharePoint API, M365 authentication
- **Analytics & Intelligence**: ML classification, trend analysis
- **Performance Optimization**: Caching, query optimization

### 📋 Planned Features

- **ML-based Content Classification**
- **Trend Analysis & Job Market Intelligence**
- **Advanced Dashboard Charts**
- **Recommendation Engine**
- **Comprehensive Testing Suite**
- **Production Deployment**

## 🛠️ Tech Stack

### Backend
- **Framework**: Django 4.2.7 + Django REST Framework
- **Database**: SQLite (development) / PostgreSQL (production)
- **Authentication**: JWT (Simple JWT)
- **Task Queue**: Celery + Redis
- **Web Scraping**: Beautiful Soup 4, Selenium
- **NLP**: NLTK, TextStat
- **Other**: Requests, LXML, Pillow

### Frontend
- **Framework**: Next.js 14
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **State Management**: React Context API
- **HTTP Client**: Fetch API
- **Icons**: Heroicons

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- Redis (for Celery tasks)
- Chrome/Chromium (for Selenium scraping)

### Backend Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd knowledge_base
   ```

2. **Navigate to backend directory**
   ```bash
   cd backend
   ```

3. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Apply database migrations**
   ```bash
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Generate sample data (optional)**
   ```bash
   python manage.py generate_fake_data
   ```

8. **Start Redis server**
   ```bash
   # Windows (if installed via Chocolatey)
   redis-server
   # macOS (if installed via Homebrew)
   brew services start redis
   # Linux
   sudo systemctl start redis
   ```

9. **Start Celery worker (in a new terminal)**
   ```bash
   cd backend
   celery -A knowledge_base worker --loglevel=info
   ```

10. **Start Celery beat (in another terminal)**
    ```bash
    cd backend
    celery -A knowledge_base beat --loglevel=info
    ```

11. **Run the Django server**
    ```bash
    python manage.py runserver
    ```

### Frontend Setup

1. **Navigate to frontend directory**
   ```bash
   cd frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Run the development server**
   ```bash
   npm run dev
   ```

## 🌐 Access Points

- **Frontend Application**: http://localhost:3000
- **Backend API**: http://localhost:8000/api/
- **Django Admin**: http://localhost:8000/admin/
- **API Documentation**: http://localhost:8000/api/docs/ (if implemented)

## 📁 Project Structure

```
knowledge_base/
├── backend/
│   ├── core/                    # Main Django app
│   │   ├── models.py           # User, Article, Source models
│   │   ├── views.py            # API views and ViewSets
│   │   ├── serializers.py      # DRF serializers
│   │   └── admin.py            # Django admin configuration
│   ├── scraping/               # Scraping engine
│   │   ├── services.py         # Scraping logic
│   │   ├── tasks.py            # Celery tasks
│   │   └── views.py            # Scraping API endpoints
│   ├── knowledge_base/         # Django project settings
│   └── requirements.txt        # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── app/                # Next.js app directory
│   │   │   ├── auth/           # Authentication pages
│   │   │   ├── dashboard/      # Dashboard pages
│   │   │   └── layout.tsx      # Root layout
│   │   ├── components/         # Reusable components
│   │   └── context/            # React context providers
│   └── package.json            # Node.js dependencies
└── README.md
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (optional - defaults to SQLite)
DATABASE_URL=postgresql://user:password@localhost:5432/knowledge_base

# Redis (for Celery)
REDIS_URL=redis://localhost:6379/0

# Scraping Configuration
SCRAPING_TIMEOUT=30
SCRAPING_DELAY=2
MAX_RETRIES=3
```

## 🧪 Testing

### Backend Testing
```bash
cd backend
python manage.py test
```

### Frontend Testing
```bash
cd frontend
npm test
```

### Scraping Engine Testing
```bash
cd backend
python test_scraping.py
```

## 📊 Features Overview

### User Management
- JWT-based authentication
- User profiles with technology interests
- Role-based access control
- Email preferences and notifications

### Content Management
- Automated web scraping from multiple sources
- Content deduplication and change detection
- NLP-based tagging and categorization
- Reading progress tracking

### User Experience
- Modern, responsive dashboard
- Advanced search and filtering
- Bookmark and read-later functionality
- Personalized content recommendations

## 🤝 Contributing

This project is currently in active development. Contributions are welcome!

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 Development Roadmap

- [x]  Project setup and basic models
- [x]  CRUD operations and authentication
- [x]  Scraping engine implementation
- [x]  User interface development
- [ ]  Advanced processing features
- [ ]  Integration features
- [ ]  Analytics and intelligence
- [ ]  Polish and deployment

## 🐛 Known Issues

- Some API endpoints may return mock data during development
- Scraping engine requires Chrome/ChromeDriver installation
- Performance optimization pending for large datasets
- Mobile responsiveness needs refinement

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Django and Django REST Framework communities
- Next.js and React teams
- Tailwind CSS for the design system
- All open-source contributors

---

**Note**: This application is under active development. Some features may not be fully implemented or tested. Please report any issues or contribute to help improve the project!