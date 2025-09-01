from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, KnowledgeSource, Article, UserArticleInteraction
from django.utils import timezone

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Admin interface for CustomUser"""
    list_display = ['username', 'email', 'first_name', 'last_name', 'experience_level', 'target_role', 'is_staff', 'date_joined']
    list_filter = ['experience_level', 'is_staff', 'is_active', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Learning Preferences', {
            'fields': ('technology_interests', 'experience_level', 'target_role', 'email_preference')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Learning Preferences', {
            'fields': ('technology_interests', 'experience_level', 'target_role', 'email_preference')
        }),
    )

@admin.register(KnowledgeSource)
class KnowledgeSourceAdmin(admin.ModelAdmin):
    """Admin interface for KnowledgeSource"""
    list_display = ['name', 'url', 'category', 'is_active', 'scraping_frequency', 'last_scraped', 'created_by', 'created_at']
    list_filter = ['is_active', 'scraping_frequency', 'category', 'created_at']
    search_fields = ['name', 'url', 'description', 'category']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'url', 'description', 'category', 'tags')
        }),
        ('Scraping Configuration', {
            'fields': ('is_active', 'scraping_frequency', 'title_selector', 'content_selector', 'link_selector')
        }),
        ('Timing', {
            'fields': ('last_scraped', 'next_scrape')
        }),
        ('Metadata', {
            'fields': ('created_by',)
        }),
    )
    
    readonly_fields = ['last_scraped', 'next_scrape', 'created_at', 'updated_at']
    
    def save_model(self, request, obj, form, change):
        if not change:  # Only on creation
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """Admin interface for Article"""
    list_display = ['title', 'source', 'status', 'author', 'published_date', 'reading_time', 'relevance_score', 'created_at']
    list_filter = ['status', 'source', 'categories', 'created_at', 'published_date']
    search_fields = ['title', 'content', 'author', 'summary']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Content', {
            'fields': ('title', 'content', 'url', 'summary', 'author', 'published_date')
        }),
        ('Source & Status', {
            'fields': ('source', 'status', 'approved_by', 'approved_at')
        }),
        ('Analysis', {
            'fields': ('relevance_score', 'quality_score', 'reading_time', 'tags', 'categories')
        }),
        ('Change Tracking', {
            'fields': ('is_updated', 'previous_version', 'change_summary')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'reading_time']
    
    actions = ['approve_articles', 'reject_articles', 'archive_articles']
    
    def approve_articles(self, request, queryset):
        """Bulk approve articles"""
        updated = queryset.update(status='approved', approved_by=request.user, approved_at=timezone.now())
        self.message_user(request, f'{updated} articles were successfully approved.')
    approve_articles.short_description = "Approve selected articles"
    
    def reject_articles(self, request, queryset):
        """Bulk reject articles"""
        updated = queryset.update(status='rejected')
        self.message_user(request, f'{updated} articles were successfully rejected.')
    reject_articles.short_description = "Reject selected articles"
    
    def archive_articles(self, request, queryset):
        """Bulk archive articles"""
        updated = queryset.update(status='archived')
        self.message_user(request, f'{updated} articles were successfully archived.')
    archive_articles.short_description = "Archive selected articles"

@admin.register(UserArticleInteraction)
class UserArticleInteractionAdmin(admin.ModelAdmin):
    """Admin interface for UserArticleInteraction"""
    list_display = ['user', 'article', 'interaction_type', 'created_at']
    list_filter = ['interaction_type', 'created_at']
    search_fields = ['user__username', 'user__email', 'article__title']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Interaction', {
            'fields': ('user', 'article', 'interaction_type')
        }),
        ('Details', {
            'fields': ('notes', 'created_at')
        }),
    )
    
    readonly_fields = ['created_at']
