from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_GET

from .models import Answer, AnswerLike, Question, QuestionLike
from django.template.loader import render_to_string
from .services import get_question_detail, handle_ask, render_question_detail, submit_answer
from .utils import get_pagination_query, paginate


def render_question_list(
    request,
    queryset,
    template_name,
    context=None,
    count_queryset=None,
    ratings_in_queryset=False,
):
    page_obj = paginate(queryset, request, count_queryset=count_queryset)
    questions = page_obj.object_list.select_related('author__profile').with_tags().with_counts()
    if not ratings_in_queryset:
        questions = questions.with_ratings(request.user)
    page_obj.object_list = questions
    data = {'questions': page_obj.object_list, 'page_obj': page_obj, 'query_params': get_pagination_query(request)}
    if context:
        data.update(context)
    return render(request, template_name, data)


def index(request):
    queryset = Question.objects.new()
    query = request.GET.get('q', '').strip()
    tag_name = request.GET.get('tag', '').strip()
    if query:
        queryset = queryset.search(query)
    if tag_name:
        queryset = queryset.by_tag(tag_name)
    return render_question_list(request, queryset, 'questions/index.html', {'tag_name': tag_name})


def hot(request):
    return render_question_list(
        request,
        Question.objects.best(request.user),
        'questions/hot.html',
        count_queryset=Question.objects.all(),
        ratings_in_queryset=True,
    )


def question(request, question_id):
    current_question = get_question_detail(question_id, request.user)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            from django.urls import reverse
            from urllib.parse import urlencode
            return redirect(f"{reverse('login')}?{urlencode({'next': request.get_full_path()})}")
        return submit_answer(request, current_question)
    return render_question_detail(request, current_question)


@login_required
def ask(request):
    return handle_ask(request)


def vote(request, model, object_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация.'}, status=403)
    value = request.POST.get('value')
    if value not in ('1', '-1'):
        return JsonResponse({'error': 'Некорректный тип оценки.'}, status=400)
    obj = model.objects.filter(pk=object_id).first()
    if obj is None:
        return JsonResponse({'error': 'Запись не найдена.'}, status=404)
    like_model = QuestionLike if model is Question else AnswerLike
    relation = 'question' if model is Question else 'answer'
    like, created = like_model.objects.get_or_create(
        **{f'{relation}_id': obj.pk, 'user_id': request.user.pk},
        defaults={'value': int(value)},
    )
    if not created:
        if like.value == int(value):
            like.delete()
            current_vote = 0
        else:
            like.value = int(value)
            like.save(update_fields=('value',))
            current_vote = like.value
    else:
        current_vote = like.value
    rating = like_model.objects.filter(**{f'{relation}_id': obj.pk}).aggregate(total=Sum('value'))['total'] or 0
    return JsonResponse({'rating': rating, 'vote': current_vote})


@require_POST
def vote_question(request, question_id):
    return vote(request, Question, question_id)


@require_POST
def vote_answer(request, answer_id):
    return vote(request, Answer, answer_id)


@require_POST
def mark_correct(request, question_id, answer_id):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Требуется авторизация.'}, status=403)
    current_question = Question.objects.filter(pk=question_id).first()
    if current_question is None:
        return JsonResponse({'error': 'Вопрос не найден.'}, status=404)
    if current_question.author_id != request.user.pk:
        return JsonResponse({'error': 'Только автор вопроса может выбрать правильный ответ.'}, status=403)
    answer = Answer.objects.filter(pk=answer_id, question=current_question).first()
    if answer is None:
        return JsonResponse({'error': 'Ответ не найден.'}, status=404)
    with transaction.atomic():
        Answer.objects.filter(question=current_question).exclude(pk=answer.pk).update(is_correct=False)
        answer.is_correct = not answer.is_correct
        answer.save(update_fields=('is_correct',))
    return JsonResponse({'is_correct': answer.is_correct})


@require_GET
def answer_fragment(request, question_id, answer_id):
    answer = get_object_or_404(
        Answer.objects.select_related('question', 'question__author', 'author', 'author__profile').with_ratings(request.user),
        pk=answer_id,
        question_id=question_id,
    )
    html = render_to_string(
        'questions/partials/answer.html',
        {'answer': answer, 'question': answer.question, 'user': request.user},
        request=request,
    )
    return JsonResponse({'html': html})


@require_GET
def search_suggest(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'results': []})
    results = Question.objects.search(query)[:8]
    return JsonResponse({
        'results': [
            {'title': item.title, 'url': item.get_absolute_url()}
            for item in results
        ]
    })
