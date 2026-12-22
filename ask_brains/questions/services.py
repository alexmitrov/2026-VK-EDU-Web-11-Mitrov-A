import time

import jwt
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction

from .forms import AnswerForm, QuestionForm
from .models import Question
from .utils import get_pagination_query, paginate


def get_question_detail(question_id, user):
    return get_object_or_404(
        Question.objects.select_related('author__profile').with_tags().with_ratings(user).with_counts(),
        pk=question_id,
    )


def render_question_detail(request, current_question, form=None):
    answers_page = paginate(
        current_question.answers.select_related('author__profile').with_ratings(request.user),
        request,
    )
    if not settings.CENTRIFUGO_TOKEN_SECRET:
        raise ImproperlyConfigured('Укажите CENTRIFUGO_TOKEN_SECRET в переменных окружения.')
    centrifugo_token = jwt.encode(
        {'sub': str(request.user.pk) if request.user.is_authenticated else 'anonymous',
         'exp': int(time.time()) + 3600},
        settings.CENTRIFUGO_TOKEN_SECRET,
        algorithm='HS256',
    )
    return render(request, 'questions/question.html', {
        'question': current_question,
        'answers': answers_page.object_list,
        'page_obj': answers_page,
        'query_params': get_pagination_query(request),
        'answer_form': form or AnswerForm(),
        'centrifugo_token': centrifugo_token,
        'centrifugo_ws_url': settings.CENTRIFUGO_WS_URL,
    })


def submit_answer(request, current_question):
    form = AnswerForm(request.POST)
    if form.is_valid():
        answer = form.save(question=current_question, author=request.user)
        from .tasks import publish_answer_created, send_answer_email
        transaction.on_commit(lambda: publish_answer_created.delay(answer.pk))
        transaction.on_commit(lambda: send_answer_email.delay(answer.pk))
        return redirect(f'{current_question.get_absolute_url()}?page=1#answer-{answer.pk}')
    return render_question_detail(request, current_question, form)


def handle_ask(request):
    form = QuestionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        question = form.save(author=request.user)
        return redirect(question.get_absolute_url())
    return render(request, 'questions/ask.html', {'form': form})
