import requests
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .cache_data import (
    POPULAR_TAGS_CACHE_KEY,
    TOP_USERS_CACHE_KEY,
    calculate_popular_tags,
    calculate_top_users,
)
from .models import Answer


@shared_task
def refresh_popular_tags_cache():
    from django.core.cache import cache

    data = calculate_popular_tags()
    cache.set(POPULAR_TAGS_CACHE_KEY, data, 60 * 15)
    return len(data)


@shared_task
def refresh_top_users_cache():
    from django.core.cache import cache

    data = calculate_top_users()
    cache.set(TOP_USERS_CACHE_KEY, data, 60 * 10)
    return len(data)


@shared_task
def send_answer_email(answer_id):
    answer = (
        Answer.objects.select_related('question', 'question__author', 'author')
        .filter(pk=answer_id)
        .first()
    )
    if answer is None or answer.question.author is None:
        return False

    recipient = answer.question.author.email
    if not recipient:
        return False

    author_name = (answer.author.get_full_name() or answer.author.username) if answer.author else 'Пользователь'
    question_url = f'{settings.SITE_URL.rstrip("/")}{answer.question.get_absolute_url()}'
    send_mail(
        subject=f'Новый ответ на ваш вопрос: {answer.question.title}',
        message=(
            f'{author_name} ответил на ваш вопрос "{answer.question.title}".\n\n'
            f'{answer.text}\n\n'
            f'Открыть вопрос: {question_url}'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient],
        fail_silently=False,
    )
    return True


@shared_task(autoretry_for=(requests.RequestException,), retry_backoff=True, max_retries=5)
def publish_answer_created(answer_id):
    answer = (
        Answer.objects.select_related('question', 'author', 'author__profile')
        .filter(pk=answer_id)
        .first()
    )
    if answer is None:
        return False

    payload = {
        'answer_id': answer.pk,
        'question_id': answer.question_id,
    }
    response = requests.post(
        f'{settings.CENTRIFUGO_API_URL.rstrip("/")}/publish',
        json={'channel': f'question:{answer.question_id}', 'data': payload},
        headers={'X-API-Key': settings.CENTRIFUGO_API_KEY},
        timeout=5,
    )
    response.raise_for_status()
    result = response.json()
    if result.get('error'):
        raise RuntimeError(f"Centrifugo API error: {result['error']}")
    return True
