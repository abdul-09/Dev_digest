from django.urls import path
from . import views

app_name = 'scraping'

urlpatterns = [
    # Scraping job management
    path('start-source-job/', views.start_scraping_job, name='start_source_job'),
    path('start-all-sources/', views.start_scraping_all_sources, name='start_all_sources'),
    path('scrape-url/', views.scrape_specific_url, name='scrape_specific_url'),
    
    # Task monitoring
    path('task-status/<str:task_id>/', views.get_task_status, name='task_status'),
    
    # Statistics and monitoring
    path('stats/', views.get_scraping_stats, name='scraping_stats'),
    path('recent-articles/', views.get_recent_scraped_articles, name='recent_articles'),
    path('source-history/<int:source_id>/', views.get_source_scraping_history, name='source_history'),
    
    # User recommendations
    path('process-recommendations/', views.process_user_recommendations, name='process_recommendations'),
]
