from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from celery.result import AsyncResult
from .tasks import (
    scrape_url_task, 
    scrape_source_task, 
    scrape_all_sources_task,
    process_user_recommendations_task
)
from core.models import KnowledgeSource, Article
from core.serializers import ArticleSerializer
import logging

logger = logging.getLogger(__name__)

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def start_scraping_job(request):
    """Start a scraping job for a specific source"""
    try:
        source_id = request.data.get('source_id')
        if not source_id:
            return Response(
                {'error': 'source_id is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get the source
        source = get_object_or_404(KnowledgeSource, id=source_id)
        
        # Check if source is active
        if not source.is_active:
            return Response(
                {'error': 'Source is not active'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Start the scraping task
        task = scrape_source_task.delay(source_id)
        
        logger.info(f"Started scraping job for source {source_id}, task ID: {task.id}")
        
        return Response({
            'message': 'Scraping job started successfully',
            'task_id': task.id,
            'source_id': source_id,
            'source_name': source.name
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error starting scraping job: {e}")
        return Response(
            {'error': 'Failed to start scraping job'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def start_scraping_all_sources(request):
    """Start scraping jobs for all active sources"""
    try:
        # Start the task
        task = scrape_all_sources_task.delay()
        
        logger.info(f"Started scraping all sources, task ID: {task.id}")
        
        return Response({
            'message': 'Scraping all sources job started successfully',
            'task_id': task.id
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error starting scraping all sources job: {e}")
        return Response(
            {'error': 'Failed to start scraping all sources job'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdminUser])
def scrape_specific_url(request):
    """Scrape a specific URL"""
    try:
        url = request.data.get('url')
        source_id = request.data.get('source_id')
        use_selenium = request.data.get('use_selenium', False)
        
        if not url:
            return Response(
                {'error': 'url is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not source_id:
            return Response(
                {'error': 'source_id is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get the source
        source = get_object_or_404(KnowledgeSource, id=source_id)
        
        # Start the scraping task
        task = scrape_url_task.delay(url, source_id, use_selenium)
        
        logger.info(f"Started scraping URL: {url}, task ID: {task.id}")
        
        return Response({
            'message': 'URL scraping job started successfully',
            'task_id': task.id,
            'url': url,
            'source_id': source_id
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error starting URL scraping job: {e}")
        return Response(
            {'error': 'Failed to start URL scraping job'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def get_task_status(request, task_id):
    """Get the status of a Celery task"""
    try:
        result = AsyncResult(task_id)
        
        response_data = {
            'task_id': task_id,
            'status': result.status,
            'ready': result.ready()
        }
        
        if result.ready():
            if result.successful():
                response_data['result'] = result.result
            else:
                response_data['error'] = str(result.info)
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error getting task status: {e}")
        return Response(
            {'error': 'Failed to get task status'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def get_scraping_stats(request):
    """Get scraping statistics"""
    try:
        # Get basic stats
        total_sources = KnowledgeSource.objects.count()
        active_sources = KnowledgeSource.objects.filter(is_active=True).count()
        total_articles = Article.objects.count()
        
        # Get recent scraping activity
        recent_articles = Article.objects.filter(
            created_at__gte=timezone.now() - timezone.timedelta(days=7)
        ).count()
        
        # Get sources that need scraping
        sources_needing_scrape = []
        for source in KnowledgeSource.objects.filter(is_active=True):
            if not source.last_scraped or (
                timezone.now() - source.last_scraped
            ).total_seconds() >= (getattr(source, 'scrape_interval_hours', 24) * 3600):
                sources_needing_scrape.append({
                    'id': source.id,
                    'name': source.name,
                    'last_scraped': source.last_scraped,
                    'next_scrape': source.last_scraped + timezone.timedelta(
                        hours=getattr(source, 'scrape_interval_hours', 24)
                    ) if source.last_scraped else None
                })
        
        return Response({
            'total_sources': total_sources,
            'active_sources': active_sources,
            'total_articles': total_articles,
            'recent_articles_7_days': recent_articles,
            'sources_needing_scrape': sources_needing_scrape,
            'sources_needing_scrape_count': len(sources_needing_scrape)
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error getting scraping stats: {e}")
        return Response(
            {'error': 'Failed to get scraping stats'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def process_user_recommendations(request):
    """Process recommendations for the current user"""
    try:
        user_id = request.user.id
        
        # Start the task
        task = process_user_recommendations_task.delay(user_id)
        
        logger.info(f"Started processing recommendations for user {user_id}, task ID: {task.id}")
        
        return Response({
            'message': 'Recommendations processing started successfully',
            'task_id': task.id
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error starting recommendations processing: {e}")
        return Response(
            {'error': 'Failed to start recommendations processing'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_recent_scraped_articles(request):
    """Get recently scraped articles"""
    try:
        # Get articles from the last 24 hours
        recent_articles = Article.objects.filter(
            created_at__gte=timezone.now() - timezone.timedelta(hours=24)
        ).order_by('-created_at')[:20]
        
        serializer = ArticleSerializer(recent_articles, many=True)
        
        return Response({
            'articles': serializer.data,
            'count': len(recent_articles)
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error getting recent scraped articles: {e}")
        return Response(
            {'error': 'Failed to get recent scraped articles'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def get_source_scraping_history(request, source_id):
    """Get scraping history for a specific source"""
    try:
        source = get_object_or_404(KnowledgeSource, id=source_id)
        
        # Get articles from this source
        articles = Article.objects.filter(source=source).order_by('-created_at')[:50]
        
        serializer = ArticleSerializer(articles, many=True)
        
        return Response({
            'source': {
                'id': source.id,
                'name': source.name,
                'url': source.url,
                'last_scraped': source.last_scraped,
                'last_error': source.last_error
            },
            'articles': serializer.data,
            'total_articles': articles.count()
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Error getting source scraping history: {e}")
        return Response(
            {'error': 'Failed to get source scraping history'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
