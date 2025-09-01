from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework import status, permissions, viewsets
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count
from django.utils import timezone
from django.contrib.auth import logout

from .models import CustomUser, KnowledgeSource, Article, UserArticleInteraction
from .serializers import (
    CustomUserSerializer, CustomUserUpdateSerializer,
    KnowledgeSourceSerializer, KnowledgeSourceUpdateSerializer,
    ArticleSerializer, ArticleUpdateSerializer, ArticleStatusUpdateSerializer,
    UserArticleInteractionSerializer, ArticleListSerializer,
    KnowledgeSourceListSerializer, RegisterSerializer, LoginSerializer
)

class RegisterView(APIView):
    """View for user registration"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'user': CustomUserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    """View for user login"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            return Response(serializer.validated_data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    """View for user logout"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        logout(request)
        return Response({'message': 'Successfully logged out'}, status=status.HTTP_200_OK)

class CustomUserViewSet(viewsets.ModelViewSet):
    """ViewSet for CustomUser CRUD operations"""
    queryset = CustomUser.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action in ['create']:
            return CustomUserSerializer
        elif self.action in ['update', 'partial_update']:
            return CustomUserUpdateSerializer
        return CustomUserSerializer
    
    def get_permissions(self):
        if self.action in ['create']:
            return [permissions.AllowAny()]
        elif self.action in ['destroy', 'list']:
            return [IsAdminUser()]
        return [IsAuthenticated()]
    
    @action(detail=False, methods=['get'])
    def profile(self, request):
        """Get current user's profile"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['put', 'patch'])
    def update_profile(self, request):
        """Update current user's profile"""
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class KnowledgeSourceViewSet(viewsets.ModelViewSet):
    """ViewSet for KnowledgeSource CRUD operations"""
    queryset = KnowledgeSource.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action in ['list']:
            return KnowledgeSourceListSerializer
        elif self.action in ['update', 'partial_update']:
            return KnowledgeSourceUpdateSerializer
        return KnowledgeSourceSerializer
    
    def get_queryset(self):
        """Filter sources based on user permissions"""
        queryset = super().get_queryset()
        
        # Admin users can see all sources
        if self.request.user.is_staff:
            return queryset
        
        # Regular users can see active sources they created
        return queryset.filter(
            Q(created_by=self.request.user) | Q(is_active=True)
        )
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def test_scraping(self, request, pk=None):
        """Test scraping configuration for a source"""
        source = self.get_object()
        # TODO: Implement actual scraping test
        return Response({
            'message': f'Scraping test initiated for {source.name}',
            'status': 'pending'
        })
    
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle source active status"""
        source = self.get_object()
        source.is_active = not source.is_active
        source.save()
        return Response({
            'message': f'Source {source.name} is now {"active" if source.is_active else "inactive"}',
            'is_active': source.is_active
        })

class ArticleViewSet(viewsets.ModelViewSet):
    """ViewSet for Article CRUD operations"""
    queryset = Article.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action in ['list']:
            return ArticleListSerializer
        elif self.action in ['update', 'partial_update']:
            return ArticleUpdateSerializer
        elif self.action in ['update_status']:
            return ArticleStatusUpdateSerializer
        return ArticleSerializer
    
    def get_queryset(self):
        """Filter articles based on user permissions and query params"""
        queryset = super().get_queryset()
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by source
        source_filter = self.request.query_params.get('source')
        if source_filter:
            queryset = queryset.filter(source_id=source_filter)
        
        # Filter by category
        category_filter = self.request.query_params.get('category')
        if category_filter:
            queryset = queryset.filter(categories__contains=[category_filter])
        
        # Filter by tags
        tag_filter = self.request.query_params.get('tag')
        if tag_filter:
            queryset = queryset.filter(tags__contains=[tag_filter])
        
        # Search by title or content
        search_query = self.request.query_params.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) | 
                Q(content__icontains=search_query) |
                Q(summary__icontains=search_query)
            )
        
        # Admin users can see all articles
        if self.request.user.is_staff:
            return queryset
        
        # Regular users see approved articles and their interactions
        return queryset.filter(
            Q(status='approved') | 
            Q(userarticleinteraction__user=self.request.user)
        ).distinct()
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update article status (approve, reject, archive)"""
        article = self.get_object()
        serializer = self.get_serializer(article, data=request.data)
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': f'Article status updated to {article.status}',
                'status': article.status
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve an article"""
        article = self.get_object()
        article.approve(request.user)
        return Response({
            'message': 'Article approved successfully',
            'status': article.status
        })
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject an article"""
        article = self.get_object()
        article.reject()
        return Response({
            'message': 'Article rejected successfully',
            'status': article.status
        })
    
    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """Archive an article"""
        article = self.get_object()
        article.archive()
        return Response({
            'message': 'Article archived successfully',
            'status': article.status
        })
    
    @action(detail=False, methods=['get'])
    def pending_review(self, request):
        """Get articles pending review (admin only)"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        pending_articles = self.get_queryset().filter(status='pending')
        serializer = ArticleListSerializer(pending_articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get article statistics"""
        total_articles = Article.objects.count()
        approved_articles = Article.objects.filter(status='approved').count()
        pending_articles = Article.objects.filter(status='pending').count()
        rejected_articles = Article.objects.filter(status='rejected').count()
        
        return Response({
            'total_articles': total_articles,
            'approved_articles': approved_articles,
            'pending_articles': pending_articles,
            'rejected_articles': rejected_articles,
            'approval_rate': (approved_articles / total_articles * 100) if total_articles > 0 else 0
        })
    
    @action(detail=True, methods=['post', 'delete'])
    def bookmark(self, request, pk=None):
        """Bookmark or remove bookmark from an article"""
        article = self.get_object()
        user = request.user
        
        if request.method == 'POST':
            # Create bookmark interaction
            interaction, created = UserArticleInteraction.objects.get_or_create(
                user=user,
                article=article,
                defaults={'interaction_type': 'bookmarked'}
            )
            
            if not created:
                interaction.interaction_type = 'bookmarked'
                interaction.save()
                
            return Response({'status': 'bookmarked', 'message': 'Article bookmarked successfully'})
        
        elif request.method == 'DELETE':
            # Remove bookmark
            try:
                interaction = UserArticleInteraction.objects.get(
                    user=user,
                    article=article,
                    interaction_type='bookmarked'
                )
                interaction.delete()
                return Response({'status': 'removed', 'message': 'Bookmark removed successfully'})
            except UserArticleInteraction.DoesNotExist:
                return Response({'error': 'Bookmark not found'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'])
    def read_later(self, request, pk=None):
        """Add article to read later list"""
        article = self.get_object()
        user = request.user
        
        interaction, created = UserArticleInteraction.objects.get_or_create(
            user=user,
            article=article,
            defaults={'interaction_type': 'read_later'}
        )
        
        if not created:
            interaction.interaction_type = 'read_later'
            interaction.save()
            
        return Response({'status': 'added', 'message': 'Added to read later successfully'})
    
    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """Mark article as read"""
        article = self.get_object()
        user = request.user
        
        interaction, created = UserArticleInteraction.objects.get_or_create(
            user=user,
            article=article,
            defaults={'interaction_type': 'read', 'read_at': timezone.now()}
        )
        
        if not created:
            interaction.interaction_type = 'read'
            interaction.read_at = timezone.now()
            interaction.save()
            
        return Response({'status': 'read', 'message': 'Article marked as read'})
    
    @action(detail=True, methods=['get'])
    def view(self, request, pk=None):
        """View article content and track reading progress"""
        article = self.get_object()
        
        # Track view interaction
        interaction, created = UserArticleInteraction.objects.get_or_create(
            user=request.user,
            article=article,
            defaults={'interaction_type': 'viewed'}
        )
        
        if not created and interaction.interaction_type != 'viewed':
            interaction.interaction_type = 'viewed'
            interaction.save()
            
        # Return article content
        serializer = ArticleSerializer(article)
        return Response(serializer.data)

class UserArticleInteractionViewSet(viewsets.ModelViewSet):
    """ViewSet for UserArticleInteraction CRUD operations"""
    queryset = UserArticleInteraction.objects.all()
    serializer_class = UserArticleInteractionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Users can only see their own interactions"""
        return super().get_queryset().filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Set user to current user"""
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def saved_articles(self, request):
        """Get user's saved articles"""
        saved_interactions = self.get_queryset().filter(interaction_type='saved')
        articles = [interaction.article for interaction in saved_interactions]
        serializer = ArticleListSerializer(articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def read_later(self, request):
        """Get user's read later articles"""
        read_later_interactions = self.get_queryset().filter(interaction_type='read_later')
        articles = [interaction.article for interaction in read_later_interactions]
        serializer = ArticleListSerializer(articles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def bookmarked(self, request):
        """Get user's bookmarked articles"""
        bookmarked_interactions = self.get_queryset().filter(interaction_type='bookmarked')
        articles = [interaction.article for interaction in bookmarked_interactions]
        serializer = ArticleListSerializer(articles, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_note(self, request, pk=None):
        """Add or update notes for an interaction"""
        interaction = self.get_object()
        notes = request.data.get('notes', '')
        interaction.notes = notes
        interaction.save()
        
        return Response({
            'message': 'Notes updated successfully',
            'notes': interaction.notes
        })
