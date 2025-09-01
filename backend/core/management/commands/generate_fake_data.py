from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
import random
from datetime import timedelta

from core.models import CustomUser, KnowledgeSource, Article, UserArticleInteraction

User = get_user_model()

class Command(BaseCommand):
    help = 'Generate fake data for knowledge base system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=5,
            help='Number of users to create (default: 5)'
        )
        parser.add_argument(
            '--sources',
            type=int,
            default=15,
            help='Number of knowledge sources to create (default: 15)'
        )
        parser.add_argument(
            '--articles',
            type=int,
            default=50,
            help='Number of articles to create (default: 50)'
        )

    def handle(self, *args, **options):
        self.stdout.write('Starting to generate fake data...')
        
        with transaction.atomic():
            # Create users
            users = self.create_users(options['users'])
            
            # Create knowledge sources
            sources = self.create_knowledge_sources(options['sources'], users)
            
            # Create articles
            articles = self.create_articles(options['articles'], sources, users)
            
            # Create user interactions
            self.create_user_interactions(users, articles)
            
            # Create a specific junior developer user
            junior_dev = self.create_junior_developer()
            
            # Create interactions for junior developer
            self.create_junior_dev_interactions(junior_dev, articles)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully generated:\n'
                f'- {len(users)} users\n'
                f'- {len(sources)} knowledge sources\n'
                f'- {len(articles)} articles\n'
                f'- 1 junior developer with specific interests\n'
                f'- User interactions and engagement data'
            )
        )

    def create_users(self, count):
        """Create sample users with different experience levels"""
        users = []
        experience_levels = ['beginner', 'intermediate', 'advanced']
        target_roles = [
            'Full Stack Developer', 'Backend Developer', 'Frontend Developer',
            'DevOps Engineer', 'Data Scientist', 'Machine Learning Engineer'
        ]
        
        for i in range(count):
            user = CustomUser.objects.create_user(
                username=f'user{i+1}',
                email=f'user{i+1}@example.com',
                password='password123',
                first_name=f'User{i+1}',
                last_name='Example',
                experience_level=random.choice(experience_levels),
                target_role=random.choice(target_roles),
                technology_interests=random.sample([
                    'Python', 'JavaScript', 'Go', 'Java', 'C++', 'Rust',
                    'React', 'Vue.js', 'Angular', 'Django', 'Flask', 'FastAPI',
                    'Docker', 'Kubernetes', 'AWS', 'Azure', 'GCP'
                ], random.randint(3, 6)),
                email_preference=random.choice([True, False])
            )
            users.append(user)
            self.stdout.write(f'Created user: {user.username}')
        
        return users

    def create_knowledge_sources(self, count, users):
        """Create knowledge sources based on junior dev interests"""
        sources = []
        
        # Define source categories and their URLs
        source_data = [
            # Go Language
            {'name': 'Go Blog', 'url': 'https://go.dev/blog/', 'category': 'Go', 'tags': ['go', 'golang', 'programming']},
            {'name': 'Go by Example', 'url': 'https://gobyexample.com/', 'category': 'Go', 'tags': ['go', 'tutorials', 'examples']},
            {'name': 'GopherCon Blog', 'url': 'https://blog.gophercon.com/', 'category': 'Go', 'tags': ['go', 'conferences', 'community']},
            
            # JavaScript
            {'name': 'JavaScript.info', 'url': 'https://javascript.info/', 'category': 'JavaScript', 'tags': ['javascript', 'es6', 'tutorials']},
            {'name': 'MDN Web Docs', 'url': 'https://developer.mozilla.org/en-US/docs/Web/JavaScript', 'category': 'JavaScript', 'tags': ['javascript', 'docs', 'web']},
            {'name': 'Node.js Blog', 'url': 'https://nodejs.org/en/blog/', 'category': 'JavaScript', 'tags': ['nodejs', 'javascript', 'backend']},
            
            # Python
            {'name': 'Real Python', 'url': 'https://realpython.com/', 'category': 'Python', 'tags': ['python', 'tutorials', 'best-practices']},
            {'name': 'Python.org News', 'url': 'https://www.python.org/blogs/', 'category': 'Python', 'tags': ['python', 'news', 'updates']},
            {'name': 'PyCoder\'s Weekly', 'url': 'https://pycoders.com/', 'category': 'Python', 'tags': ['python', 'newsletter', 'community']},
            
            # AI & ML
            {'name': 'Towards Data Science', 'url': 'https://towardsdatascience.com/', 'category': 'AI/ML', 'tags': ['ai', 'ml', 'data-science', 'python']},
            {'name': 'Machine Learning Mastery', 'url': 'https://machinelearningmastery.com/', 'category': 'AI/ML', 'tags': ['ml', 'tutorials', 'algorithms']},
            {'name': 'Papers With Code', 'url': 'https://paperswithcode.com/', 'category': 'AI/ML', 'tags': ['research', 'papers', 'implementations']},
            
            # Cloud Solutions
            {'name': 'AWS News Blog', 'url': 'https://aws.amazon.com/blogs/', 'category': 'Cloud', 'tags': ['aws', 'cloud', 'devops']},
            {'name': 'Google Cloud Blog', 'url': 'https://cloud.google.com/blog/', 'category': 'Cloud', 'tags': ['gcp', 'cloud', 'google']},
            {'name': 'Azure Blog', 'url': 'https://azure.microsoft.com/en-us/blog/', 'category': 'Cloud', 'tags': ['azure', 'cloud', 'microsoft']},
            
            # Linux
            {'name': 'Linux Journal', 'url': 'https://www.linuxjournal.com/', 'category': 'Linux', 'tags': ['linux', 'sysadmin', 'opensource']},
            {'name': 'Ubuntu Blog', 'url': 'https://ubuntu.com/blog', 'category': 'Linux', 'tags': ['ubuntu', 'linux', 'distro']},
            {'name': 'Red Hat Blog', 'url': 'https://www.redhat.com/en/blog', 'category': 'Linux', 'tags': ['redhat', 'enterprise', 'linux']},
            
            # Documentation & Updates
            {'name': 'GitHub Blog', 'url': 'https://github.blog/', 'category': 'Updates', 'tags': ['github', 'git', 'collaboration']},
            {'name': 'Stack Overflow Blog', 'url': 'https://stackoverflow.blog/', 'category': 'Community', 'tags': ['stackoverflow', 'q&a', 'community']},
            {'name': 'Dev.to', 'url': 'https://dev.to/', 'category': 'Community', 'tags': ['dev', 'community', 'articles']},
        ]
        
        # Create sources from the predefined data
        for i, data in enumerate(source_data[:count]):
            source = KnowledgeSource.objects.create(
                name=data['name'],
                url=data['url'],
                description=f"Official blog and documentation for {data['name']}",
                category=data['category'],
                tags=data['tags'],
                is_active=random.choice([True, True, True, False]),  # Mostly active
                scraping_frequency=random.choice(['daily', 'weekly', 'daily', 'weekly']),
                created_by=random.choice(users),
                title_selector='h1, h2, .title, .post-title',
                content_selector='.content, .post-content, article',
                link_selector='a[href*="/blog"], a[href*="/post"]'
            )
            sources.append(source)
            self.stdout.write(f'Created source: {source.name} ({source.category})')
        
        return sources

    def create_articles(self, count, sources, users):
        """Create realistic articles based on the sources"""
        articles = []
        
        # Article templates for different categories
        article_templates = {
            'Go': [
                'Getting Started with Go Modules',
                'Building REST APIs with Gin Framework',
                'Concurrency Patterns in Go',
                'Testing Go Applications with Testify',
                'Deploying Go Applications with Docker',
                'Go Performance Optimization Tips',
                'Working with JSON in Go',
                'Go Error Handling Best Practices'
            ],
            'JavaScript': [
                'Modern JavaScript ES6+ Features',
                'Async/Await vs Promises',
                'React Hooks Deep Dive',
                'Vue.js 3 Composition API',
                'Node.js Performance Optimization',
                'JavaScript Testing with Jest',
                'TypeScript for JavaScript Developers',
                'Webpack 5 Configuration Guide'
            ],
            'Python': [
                'Python Type Hints Tutorial',
                'FastAPI vs Django vs Flask',
                'Python Virtual Environments',
                'Pandas Data Manipulation',
                'Python Testing with Pytest',
                'Django REST Framework Tips',
                'Python Async Programming',
                'Machine Learning with Scikit-learn'
            ],
            'AI/ML': [
                'Introduction to Neural Networks',
                'Natural Language Processing Basics',
                'Computer Vision with OpenCV',
                'Deep Learning with TensorFlow',
                'Machine Learning Model Deployment',
                'Data Preprocessing Techniques',
                'Feature Engineering Best Practices',
                'Model Evaluation Metrics'
            ],
            'Cloud': [
                'Getting Started with AWS Lambda',
                'Docker and Kubernetes Basics',
                'Serverless Architecture Patterns',
                'Cloud Security Best Practices',
                'CI/CD with GitHub Actions',
                'Monitoring and Logging in Cloud',
                'Cost Optimization Strategies',
                'Multi-Cloud Deployment'
            ],
            'Linux': [
                'Linux Command Line Basics',
                'Shell Scripting Tutorial',
                'Linux System Administration',
                'Package Management with apt/yum',
                'Linux Security Hardening',
                'Network Configuration in Linux',
                'Linux Performance Monitoring',
                'Containerization with LXC'
            ],
            'Updates': [
                'Latest Framework Updates',
                'Security Patches and Updates',
                'New Language Features',
                'Tool and Library Releases',
                'Breaking Changes Guide',
                'Migration Strategies',
                'Performance Improvements',
                'Community Updates'
            ]
        }
        
        # Sample content snippets
        content_snippets = [
            "This comprehensive guide covers everything you need to know about getting started with this technology. We'll explore the fundamentals, best practices, and real-world examples.",
            "In this tutorial, we'll walk through the step-by-step process of building a complete application. You'll learn about architecture decisions, implementation details, and deployment strategies.",
            "Performance optimization is crucial for production applications. This article provides practical tips and techniques to improve your application's speed and efficiency.",
            "Security should always be a top priority. Learn about common vulnerabilities and how to protect your applications against various attack vectors.",
            "Testing is essential for maintaining code quality. Discover different testing strategies and tools that will help you build more reliable software.",
            "Deployment and DevOps practices can make or break your development workflow. This guide covers modern deployment strategies and tools.",
            "Community and ecosystem are important aspects of any technology. Learn about the latest developments, conferences, and resources available to developers.",
            "Best practices evolve over time. Stay up-to-date with current recommendations and patterns used by experienced developers in the field."
        ]
        
        for i in range(count):
            source = random.choice(sources)
            category = source.category
            
            # Get appropriate title for the category
            if category in article_templates:
                title = random.choice(article_templates[category])
            else:
                title = f"Article {i+1} about {category}"
            
            # Generate realistic content
            content = random.choice(content_snippets)
            content += f"\n\nThis article focuses on {category.lower()} and provides practical insights for developers at all levels. "
            content += f"The content is sourced from {source.name} and includes real-world examples and code snippets."
            
            # Generate realistic metadata
            author = random.choice(['John Doe', 'Jane Smith', 'Alex Johnson', 'Sam Wilson', 'Taylor Brown'])
            published_date = timezone.now() - timedelta(days=random.randint(0, 365))
            
            # Generate tags based on category
            if category == 'Go':
                tags = ['go', 'golang', 'programming', 'backend', 'concurrency']
            elif category == 'JavaScript':
                tags = ['javascript', 'js', 'web', 'frontend', 'nodejs']
            elif category == 'Python':
                tags = ['python', 'programming', 'backend', 'data-science']
            elif category == 'AI/ML':
                tags = ['ai', 'ml', 'machine-learning', 'data-science', 'python']
            elif category == 'Cloud':
                tags = ['cloud', 'aws', 'azure', 'gcp', 'devops']
            elif category == 'Linux':
                tags = ['linux', 'sysadmin', 'opensource', 'server']
            else:
                tags = ['technology', 'programming', 'development']
            
            # Add some random additional tags
            additional_tags = ['tutorial', 'guide', 'best-practices', 'examples', 'tips']
            tags.extend(random.sample(additional_tags, random.randint(1, 3)))
            
            article = Article.objects.create(
                title=title,
                content=content,
                url=f"https://example.com/article-{i+1}",
                source=source,
                author=author,
                published_date=published_date,
                summary=f"A comprehensive guide about {title.lower()} with practical examples and best practices.",
                status=random.choice(['approved', 'approved', 'approved', 'pending', 'rejected']),
                relevance_score=round(random.uniform(0.6, 1.0), 2),
                quality_score=round(random.uniform(0.7, 1.0), 2),
                tags=tags,
                categories=[category],
                is_updated=random.choice([True, False]),
                approved_by=random.choice(users) if random.choice([True, False]) else None,
                approved_at=timezone.now() if random.choice([True, False]) else None
            )
            
            # Calculate reading time
            article.calculate_reading_time()
            article.save()
            
            articles.append(article)
            self.stdout.write(f'Created article: {title[:50]}...')
        
        return articles

    def create_user_interactions(self, users, articles):
        """Create realistic user interactions with articles"""
        interaction_types = ['viewed', 'saved', 'read_later', 'bookmarked', 'shared']
        
        for user in users:
            # Each user interacts with 5-15 random articles
            user_articles = random.sample(articles, random.randint(5, 15))
            
            for article in user_articles:
                # Create multiple interactions per article
                interactions = random.sample(interaction_types, random.randint(1, 3))
                
                for interaction_type in interactions:
                    UserArticleInteraction.objects.create(
                        user=user,
                        article=article,
                        interaction_type=interaction_type,
                        notes=random.choice([
                            "Great article, very helpful!",
                            "Need to implement this soon",
                            "Bookmarking for future reference",
                            "Interesting approach",
                            "Will share with the team",
                            ""
                        ])
                    )
        
        self.stdout.write(f'Created user interactions for {len(users)} users')

    def create_junior_developer(self):
        """Create a specific junior developer user with defined interests"""
        junior_dev = CustomUser.objects.create_user(
            username='junior_dev_alex',
            email='alex.junior@example.com',
            password='password123',
            first_name='Alex',
            last_name='Junior',
            experience_level='beginner',
            target_role='Full Stack Developer',
            technology_interests=[
                'Go', 'JavaScript', 'Python', 'AI/ML', 'Cloud Solutions',
                'Releases & Updates', 'Documentation', 'Linux'
            ],
            email_preference=True
        )
        
        self.stdout.write(f'Created junior developer: {junior_dev.username}')
        return junior_dev

    def create_junior_dev_interactions(self, junior_dev, articles):
        """Create specific interactions for the junior developer"""
        # Focus on articles related to their interests
        relevant_articles = []
        
        for article in articles:
            # Check if article matches junior dev interests
            if any(interest.lower() in article.title.lower() or 
                   any(interest.lower() in tag.lower() for tag in article.tags)
                   for interest in ['go', 'javascript', 'python', 'ai', 'ml', 'cloud', 'linux']):
                relevant_articles.append(article)
        
        # Junior dev interacts more with relevant articles
        for article in relevant_articles[:20]:  # Top 20 relevant articles
            # Higher engagement with relevant content
            if random.random() < 0.8:  # 80% chance of interaction
                interaction_types = random.sample(['viewed', 'saved', 'read_later', 'bookmarked'], 
                                               random.randint(1, 3))
                
                for interaction_type in interaction_types:
                    UserArticleInteraction.objects.create(
                        user=junior_dev,
                        article=article,
                        interaction_type=interaction_type,
                        notes=random.choice([
                            "Perfect for my learning path!",
                            "Exactly what I needed to understand this concept",
                            "Great beginner-friendly explanation",
                            "Will practice this with my side project",
                            "Bookmarking for interview prep",
                            "This aligns with my career goals"
                        ])
                    )
        
        self.stdout.write(f'Created {len(relevant_articles)} relevant interactions for junior developer') 