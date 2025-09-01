from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class CustomUser(AbstractUser):
    # Add custom fields for learning preferences
    email = models.EmailField(unique=True)
    technology_interests = models.JSONField(default=list)
    experience_level = models.CharField(max_length=20, choices=[
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced')
    ], default='intermediate')
    target_role = models.CharField(max_length=50, blank=True, null=True)
    email_preference = models.BooleanField(default=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']


    def __str__(self):
        return self.email

class KnowledgeSource(models.Model):
    """Model for managing knowledge sources (websites, RSS feeds, etc.)"""
    name = models.CharField(max_length=200)
    url = models.URLField(max_length=500)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=100, blank=True)
    tags = models.JSONField(default=list)
    
    # Scraping configuration
    is_active = models.BooleanField(default=True)
    scraping_frequency = models.CharField(max_length=20, choices=[
        ('hourly', 'Hourly'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('manual', 'Manual')
    ], default='daily')
    last_scraped = models.DateTimeField(null=True, blank=True)
    next_scrape = models.DateTimeField(null=True, blank=True)
    
    # Content selectors for scraping
    title_selector = models.CharField(max_length=200, blank=True)
    content_selector = models.CharField(max_length=200, blank=True)
    link_selector = models.CharField(max_length=200, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def update_scraping_schedule(self):
        """Update next scrape time based on frequency"""
        if self.scraping_frequency == 'hourly':
            self.next_scrape = timezone.now() + timezone.timedelta(hours=1)
        elif self.scraping_frequency == 'daily':
            self.next_scrape = timezone.now() + timezone.timedelta(days=1)
        elif self.scraping_frequency == 'weekly':
            self.next_scrape = timezone.now() + timezone.timedelta(weeks=1)

class Article(models.Model):
    """Model for storing scraped articles"""
    title = models.CharField(max_length=500)
    content = models.TextField()
    url = models.URLField(max_length=500)
    source = models.ForeignKey(KnowledgeSource, on_delete=models.CASCADE, related_name='articles')
    
    # Content metadata
    author = models.CharField(max_length=200, blank=True)
    published_date = models.DateTimeField(null=True, blank=True)
    reading_time = models.IntegerField(default=0)  # in minutes
    summary = models.TextField(blank=True)
    
    # Processing status
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('archived', 'Archived')
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Content analysis
    relevance_score = models.FloatField(default=0.0)
    quality_score = models.FloatField(default=0.0)
    tags = models.JSONField(default=list)
    categories = models.JSONField(default=list)
    
    # Change tracking
    is_updated = models.BooleanField(default=False)
    previous_version = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)
    change_summary = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.ForeignKey(CustomUser, null=True, blank=True, on_delete=models.SET_NULL)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['source', 'published_date']),
            models.Index(fields=['relevance_score', 'quality_score']),
        ]
    
    def __str__(self):
        return self.title
    
    def calculate_reading_time(self):
        """Calculate estimated reading time based on content length"""
        words_per_minute = 200
        word_count = len(self.content.split())
        self.reading_time = max(1, word_count // words_per_minute)
        return self.reading_time

    def check_for_updates(self, new_content: str) -> bool:
        """Check if article content has changed significantly"""
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        import numpy as np
        
        # Skip if content hasn't changed
        if self.content == new_content:
            return False
            
        # Calculate content similarity
        vectorizer = TfidfVectorizer()
        vectors = vectorizer.fit_transform([self.content, new_content])
        similarity = cosine_similarity(vectors[0], vectors[1])[0][0]
        
        # Mark as updated if similarity < 90%
        if similarity < 0.9:
            self.is_updated = True
            return True
            
        return False
    
    def approve(self, user):
        """Approve the article"""
        self.status = 'approved'
        self.approved_by = user
        self.approved_at = timezone.now()
        self.is_updated = False  # Reset update flag when approved
        self.save()
    
    def reject(self):
        """Reject the article"""
        self.status = 'rejected'
        self.save()
    
    def archive(self):
        """Archive the article"""
        self.status = 'archived'
        self.save()

class UserArticleInteraction(models.Model):
    """Model for tracking user interactions with articles"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    article = models.ForeignKey(Article, on_delete=models.CASCADE)
    
    # Interaction types
    INTERACTION_TYPES = [
        ('viewed', 'Viewed'),
        ('saved', 'Saved'),
        ('read_later', 'Read Later'),
        ('shared', 'Shared'),
        ('bookmarked', 'Bookmarked')
    ]
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_TYPES)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        unique_together = ['user', 'article', 'interaction_type']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.article.title} - {self.interaction_type}"
