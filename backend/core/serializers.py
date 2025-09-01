from rest_framework import serializers
from django.contrib.auth import get_user_model, authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .models import CustomUser, KnowledgeSource, Article, UserArticleInteraction

User = get_user_model()

class CustomUserSerializer(serializers.ModelSerializer):
    """Serializer for CustomUser model"""
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'technology_interests', 'experience_level', 'target_role',
            'email_preference', 'password', 'password_confirm',
            'date_joined', 'last_login'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']
    
    def validate(self, data):
        """Validate password confirmation"""
        if data.get('password') != data.get('password_confirm'):
            raise serializers.ValidationError("Passwords don't match")
        return data
    
    def create(self, validated_data):
        """Create user with hashed password"""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = CustomUser.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

class CustomUserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating CustomUser (without password)"""
    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'technology_interests', 'experience_level', 'target_role',
            'email_preference'
        ]

class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, required=True)
    password_confirm = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = CustomUser
        fields = [
            'email', 'username', 'password', 'password_confirm',
            'technology_interests', 'experience_level', 'target_role', 'email_preference'
        ]
    
    def validate(self, data):
        """Validate password confirmation"""
        if data.get('password') != data.get('password_confirm'):
            raise serializers.ValidationError("Passwords don't match")
        return data

    def create(self, validated_data):
        """Create user with hashed password"""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = CustomUser.objects.create_user(
            email=validated_data['email'],
            username=validated_data['username'],
            password=password,
            technology_interests=validated_data.get('technology_interests', []),
            experience_level=validated_data.get('experience_level', 'intermediate'),
            target_role=validated_data.get('target_role', ''),
            email_preference=validated_data.get('email_preference', True)
        )
        return user

class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, data):
        user = authenticate(username=data['email'], password=data['password'])
        if user and user.is_active:
            refresh = RefreshToken.for_user(user)
            return {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': CustomUserSerializer(user).data
            }
        raise serializers.ValidationError("Incorrect credentials")

class KnowledgeSourceSerializer(serializers.ModelSerializer):
    """Serializer for KnowledgeSource model"""
    created_by = serializers.ReadOnlyField(source='created_by.username')
    article_count = serializers.SerializerMethodField()
    
    class Meta:
        model = KnowledgeSource
        fields = [
            'id', 'name', 'url', 'description', 'category', 'tags',
            'is_active', 'scraping_frequency', 'last_scraped', 'next_scrape',
            'title_selector', 'content_selector', 'link_selector',
            'created_at', 'updated_at', 'created_by', 'article_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by', 'last_scraped', 'next_scrape']
    
    def get_article_count(self, obj):
        """Get count of articles from this source"""
        return obj.articles.count()
    
    def create(self, validated_data):
        """Set created_by to current user and update scraping schedule"""
        validated_data['created_by'] = self.context['request'].user
        instance = super().create(validated_data)
        instance.update_scraping_schedule()
        instance.save()
        return instance

class KnowledgeSourceUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating KnowledgeSource"""
    class Meta:
        model = KnowledgeSource
        fields = [
            'name', 'url', 'description', 'category', 'tags',
            'is_active', 'scraping_frequency',
            'title_selector', 'content_selector', 'link_selector'
        ]

class ArticleSerializer(serializers.ModelSerializer):
    """Serializer for Article model"""
    source_name = serializers.ReadOnlyField(source='source.name')
    approved_by_username = serializers.ReadOnlyField(source='approved_by.username')
    reading_time_display = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    
    class Meta:
        model = Article
        fields = [
            'id', 'title', 'content', 'url', 'source', 'source_name',
            'author', 'published_date', 'reading_time', 'reading_time_display',
            'summary', 'status', 'relevance_score', 'quality_score',
            'tags', 'categories', 'is_updated', 'change_summary',
            'created_at', 'updated_at', 'approved_by', 'approved_by_username',
            'approved_at', 'is_bookmarked'
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'approved_by', 'approved_at',
            'relevance_score', 'quality_score', 'reading_time'
        ]
    
    def get_reading_time_display(self, obj):
        """Format reading time for display"""
        if obj.reading_time == 0:
            return "Quick read"
        elif obj.reading_time == 1:
            return "1 min read"
        else:
            return f"{obj.reading_time} min read"
        
    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserArticleInteraction.objects.filter(
                user=request.user,
                article=obj,
                interaction_type='bookmarked'
            ).exists()
        return False
    
    def create(self, validated_data):
        """Calculate reading time on creation"""
        instance = super().create(validated_data)
        instance.calculate_reading_time()
        instance.save()
        return instance

class ArticleUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating Article"""
    class Meta:
        model = Article
        fields = [
            'title', 'content', 'url', 'author', 'published_date',
            'summary', 'tags', 'categories', 'change_summary'
        ]

class ArticleStatusUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating article status"""
    class Meta:
        model = Article
        fields = ['status']
    
    def update(self, instance, validated_data):
        """Handle status updates with approval tracking"""
        new_status = validated_data.get('status')
        user = self.context['request'].user
        
        if new_status == 'approved':
            instance.approve(user)
        elif new_status == 'rejected':
            instance.reject()
        elif new_status == 'archived':
            instance.archive()
        else:
            instance.status = new_status
            instance.save()
        
        return instance

class UserArticleInteractionSerializer(serializers.ModelSerializer):
    """Serializer for UserArticleInteraction model"""
    article_title = serializers.ReadOnlyField(source='article.title')
    user_email = serializers.ReadOnlyField(source='user.email')
    
    class Meta:
        model = UserArticleInteraction
        fields = [
            'id', 'user', 'user_email', 'article', 'article_title',
            'interaction_type', 'created_at', 'notes'
        ]
        read_only_fields = ['id', 'created_at']
    
    def create(self, validated_data):
        """Set user to current user"""
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

class ArticleListSerializer(serializers.ModelSerializer):
    """Simplified serializer for article lists"""
    source_name = serializers.ReadOnlyField(source='source.name')
    reading_time_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Article
        fields = [
            'id', 'title', 'summary', 'url', 'source_name',
            'author', 'published_date', 'reading_time_display',
            'status', 'relevance_score', 'quality_score',
            'tags', 'categories', 'created_at'
        ]
    
    def get_reading_time_display(self, obj):
        """Format reading time for display"""
        if obj.reading_time == 0:
            return "Quick read"
        elif obj.reading_time == 1:
            return "1 min read"
        else:
            return f"{obj.reading_time} min read"

class KnowledgeSourceListSerializer(serializers.ModelSerializer):
    """Simplified serializer for knowledge source lists"""
    created_by = serializers.ReadOnlyField(source='created_by.username')
    article_count = serializers.SerializerMethodField()
    
    class Meta:
        model = KnowledgeSource
        fields = [
            'id', 'name', 'url', 'category', 'tags',
            'is_active', 'scraping_frequency', 'last_scraped',
            'created_at', 'created_by', 'article_count'
        ]
    
    def get_article_count(self, obj):
        """Get count of articles from this source"""
        return obj.articles.count()