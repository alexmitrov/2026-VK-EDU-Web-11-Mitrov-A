from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import Answer, AnswerLike, Question, QuestionLike, Tag

POPULAR_TAGS_CACHE_KEY = 'sidebar:popular_tags'
TOP_USERS_CACHE_KEY = 'sidebar:top_users'


def calculate_popular_tags():
    cutoff = timezone.now() - timedelta(days=90)
    tags = (
        Tag.objects.annotate(
            question_count=Count(
                'questions',
                filter=Q(questions__created_at__gte=cutoff),
                distinct=True,
            )
        )
        .filter(question_count__gt=0)
        .order_by('-question_count', 'name')[:10]
    )
    return [
        {'id': tag.pk, 'name': tag.name, 'question_count': tag.question_count}
        for tag in tags
    ]


def calculate_top_users():
    cutoff = timezone.now() - timedelta(days=7)
    question_scores = (
        Question.objects.filter(created_at__gte=cutoff, author__isnull=False)
        .values('author_id')
        .annotate(score=Sum('likes__value'))
    )
    answer_scores = (
        Answer.objects.filter(created_at__gte=cutoff, author__isnull=False)
        .values('author_id')
        .annotate(score=Sum('likes__value'))
    )

    scores = {}
    for row in question_scores:
        scores[row['author_id']] = scores.get(row['author_id'], 0) + (row['score'] or 0)
    for row in answer_scores:
        scores[row['author_id']] = scores.get(row['author_id'], 0) + (row['score'] or 0)

    ranked_ids = sorted(scores, key=lambda user_id: (-scores[user_id], user_id))[:10]
    users = get_user_model().objects.filter(pk__in=ranked_ids).in_bulk()
    result = []
    for user_id in ranked_ids:
        user = users.get(user_id)
        if user is not None:
            result.append({
                'id': user.pk,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'score': scores[user_id],
            })
    return result


def get_sidebar_data():
    popular_tags = cache.get(POPULAR_TAGS_CACHE_KEY)
    if popular_tags is None:
        popular_tags = calculate_popular_tags()
        cache.set(POPULAR_TAGS_CACHE_KEY, popular_tags, 60 * 15)

    top_users = cache.get(TOP_USERS_CACHE_KEY)
    if top_users is None:
        top_users = calculate_top_users()
        cache.set(TOP_USERS_CACHE_KEY, top_users, 60 * 10)

    return {'popular_tags': popular_tags, 'top_users': top_users}
