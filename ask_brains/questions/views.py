from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Question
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
    questions = page_obj.object_list.with_tags().with_counts()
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
    return render_question_list(
        request,
        queryset,
        'questions/index.html',
        {'tag_name': tag_name},
    )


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
        return submit_answer(request, current_question)
    return render_question_detail(request, current_question)


@login_required
def ask(request):
    return handle_ask(request)
