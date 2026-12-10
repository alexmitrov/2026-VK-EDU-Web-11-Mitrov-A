import re
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Sum, Case, When, Value, IntegerField
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Question, Answer, Tag

VALID_TAG_RE = re.compile(r'^[a-zA-Zа-яА-ЯёЁ0-9_\-]+$')


def paginate(objects_list, request, per_page=5):
    paginator = Paginator(objects_list, per_page)
    page_number = request.GET.get('page', 1)
    try:
        page = paginator.page(page_number)
    except PageNotAnInteger:
        page = paginator.page(1)
    except EmptyPage:
        page = paginator.page(1)
    return page


def index(request):
    questions = Question.objects.new().with_tags().with_ratings(request.user)
    page_obj = paginate(questions, request, per_page=5)
    return render(request, 'questions/index.html', {
        'questions': page_obj.object_list,
        'page_obj': page_obj,
    })


def hot(request):
    questions = Question.objects.best().with_tags().with_ratings(request.user)
    page_obj = paginate(questions, request, per_page=5)
    return render(request, 'questions/hot.html', {
        'questions': page_obj.object_list,
        'page_obj': page_obj,
    })


def tag(request, tag_name):
    questions = Question.objects.by_tag(tag_name).with_tags().with_ratings(request.user)
    page_obj = paginate(questions, request, per_page=5)
    return render(request, 'questions/tag.html', {
        'questions': page_obj.object_list,
        'page_obj': page_obj,
        'tag_name': tag_name,
    })


def question(request, question_id):
    q = get_object_or_404(Question.objects.with_tags().with_ratings(request.user), id=question_id)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        text = request.POST.get('text', '').strip()
        if text:
            Answer.objects.create(question=q, author=request.user, text=text)
        return redirect('question', question_id=question_id)
    answers_qs = q.answers.select_related('author', 'author__profile').annotate(
        rating=Sum('likes__value', default=0)
    )
    if request.user.is_authenticated:
        answers_qs = answers_qs.annotate(
            vote=Case(
                When(likes__user=request.user, then='likes__value'),
                default=Value(0),
                output_field=IntegerField(),
            )
        )
    else:
        answers_qs = answers_qs.annotate(vote=Value(0, output_field=IntegerField()))
    answers_page = paginate(answers_qs, request, per_page=5)
    return render(request, 'questions/question.html', {
        'question': q,
        'answers': answers_page.object_list,
        'page_obj': answers_page,
    })


@login_required
def ask(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        text = request.POST.get('text', '').strip()
        tags_raw = request.POST.get('tags', '')
        if not title:
            return render(request, 'questions/ask.html', {'error': 'Заголовок не может быть пустым.'})
        q = Question.objects.create(title=title, text=text, author=request.user)
        raw_tags = [t.strip() for t in tags_raw.split(',') if t.strip()]
        valid_tags = [t for t in raw_tags if VALID_TAG_RE.match(t)][:3]
        for name in valid_tags:
            tag_obj, _ = Tag.objects.get_or_create(name=name)
            q.tags.add(tag_obj)
        return redirect('question', question_id=q.id)
    return render(request, 'questions/ask.html')