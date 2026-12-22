from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Count
from django.utils import timezone

from .models import Tag


def sidebar_data(request):
    User = get_user_model()
    month_ago = timezone.now() - timedelta(days=30)
    popular_tags = Tag.objects.annotate(question_count=Count('questions')).filter(
        question_count__gt=0
    ).order_by('-question_count', 'name')[:5]
    top_users = User.objects.filter(
        questions__created_at__gte=month_ago
    ).annotate(
        question_count=Count('questions', distinct=True)
    ).order_by('-question_count', 'username')[:5]
    return {'popular_tags': popular_tags, 'top_users': top_users}
