import re

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Answer, Question, Tag
from .utils import get_pagination_query, paginate

VALID_TAG_RE = re.compile(r'^[a-zA-Zа-яА-ЯёЁ0-9_-]+$')


def get_question_detail(question_id, user):
    return get_object_or_404(
        Question.objects.with_tags().with_ratings(user).with_counts(),
        pk=question_id,
    )


def render_question_detail(request, current_question):
    answers_page = paginate(
        current_question.answers.select_related('author').with_ratings(request.user),
        request,
    )
    return render(request, 'questions/question.html', {
        'question': current_question,
        'answers': answers_page.object_list,
        'page_obj': answers_page,
        'query_params': get_pagination_query(request),
    })


def submit_answer(request, current_question):
    if not request.user.is_authenticated:
        return redirect('login')
    answer_text = request.POST.get('text', '').strip()
    if answer_text and len(answer_text) <= 3000:
        Answer.objects.create(question=current_question, author=request.user, text=answer_text)
    return redirect(current_question.get_absolute_url())


def handle_ask(request):
    if request.method != 'POST':
        return render(request, 'questions/ask.html')
    title = request.POST.get('title', '').strip()
    text = request.POST.get('text', '').strip()
    if not title:
        return render(request, 'questions/ask.html', {'error': 'Заголовок не может быть пустым.'})
    if len(title) > 150 or len(text) > 3000:
        return render(request, 'questions/ask.html', {'error': 'Заголовок или текст превышает допустимую длину.'})
    current_question = Question.objects.create(title=title, text=text, author=request.user)
    names = request.POST.get('tags', '').split(',')
    valid_names = list(dict.fromkeys(
        name.strip() for name in names
        if name.strip() and len(name.strip()) <= 50 and VALID_TAG_RE.fullmatch(name.strip())
    ))[:3]
    tags = [Tag.objects.get_or_create(name=name)[0] for name in valid_names]
    current_question.tags.add(*tags)
    return redirect(current_question.get_absolute_url())
