from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from . import views

# Create router for ViewSets
router = DefaultRouter()
router.register(r'users', views.CustomUserViewSet, basename='user')
router.register(r'sources', views.KnowledgeSourceViewSet, basename='source')
router.register(r'articles', views.ArticleViewSet, basename='article')
router.register(r'interactions', views.UserArticleInteractionViewSet, basename='interaction')

# JWT authentication URLs
jwt_urls = [
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
]

urlpatterns = [
    # Authentication endpoints
    path('auth/register/', views.RegisterView.as_view(), name='register'),
    path('auth/login/', views.LoginView.as_view(), name='login'),
    path('auth/logout/', views.LogoutView.as_view(), name='logout'),
    
    # Include router URLs
    path('', include(router.urls)),
    
    # JWT authentication
    path('auth/', include(jwt_urls)),
    
    # Custom endpoints
    path('users/profile/', views.CustomUserViewSet.as_view({'get': 'profile'}), name='user-profile'),
    path('users/profile/update/', views.CustomUserViewSet.as_view({'put': 'update_profile', 'patch': 'update_profile'}), name='user-profile-update'),
    
    # Source management
    path('sources/<int:pk>/test-scraping/', views.KnowledgeSourceViewSet.as_view({'post': 'test_scraping'}), name='source-test-scraping'),
    path('sources/<int:pk>/toggle-active/', views.KnowledgeSourceViewSet.as_view({'post': 'toggle_active'}), name='source-toggle-active'),
    
    # Article management
    path('articles/<int:pk>/approve/', views.ArticleViewSet.as_view({'post': 'approve'}), name='article-approve'),
    path('articles/<int:pk>/reject/', views.ArticleViewSet.as_view({'post': 'reject'}), name='article-reject'),
    path('articles/<int:pk>/archive/', views.ArticleViewSet.as_view({'post': 'archive'}), name='article-archive'),
    path('articles/<int:pk>/update-status/', views.ArticleViewSet.as_view({'post': 'update_status'}), name='article-update-status'),
    path('articles/pending-review/', views.ArticleViewSet.as_view({'get': 'pending_review'}), name='articles-pending-review'),
    path('articles/statistics/', views.ArticleViewSet.as_view({'get': 'statistics'}), name='articles-statistics'),
    
    # User interactions
    path('interactions/saved-articles/', views.UserArticleInteractionViewSet.as_view({'get': 'saved_articles'}), name='saved-articles'),
    path('interactions/read-later/', views.UserArticleInteractionViewSet.as_view({'get': 'read_later'}), name='read-later'),
    path('interactions/bookmarked/', views.UserArticleInteractionViewSet.as_view({'get': 'bookmarked'}), name='bookmarked'),
    path('interactions/<int:pk>/add-note/', views.UserArticleInteractionViewSet.as_view({'post': 'add_note'}), name='add-note'),
] 