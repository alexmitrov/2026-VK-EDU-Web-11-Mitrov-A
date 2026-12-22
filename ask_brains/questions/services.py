from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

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
    return render(request, 'questions/question.html', {
        'question': current_question,
        'answers': answers_page.object_list,
        'page_obj': answers_page,
        'query_params': get_pagination_query(request),
        'answer_form': form or AnswerForm(),
    })


def submit_answer(request, current_question):
    form = AnswerForm(request.POST)
    if form.is_valid():
        answer = form.save(question=current_question, author=request.user)
        return redirect(f'{current_question.get_absolute_url()}?page=1#answer-{answer.pk}')
    return render_question_detail(request, current_question, form)


def handle_ask(request):
    form = QuestionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        question = form.save(author=request.user)
        return redirect(question.get_absolute_url())
    return render(request, 'questions/ask.html', {'form': form})
