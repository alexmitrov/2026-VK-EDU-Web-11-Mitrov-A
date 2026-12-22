from django.core.paginator import Paginator


def paginate(objects_list, request, per_page=5, count_queryset=None):
    paginator = Paginator(objects_list, per_page)
    if count_queryset is not None:
        paginator.count = count_queryset.count()
    return paginator.get_page(request.GET.get('page'))


def get_pagination_query(request):
    query = request.GET.copy()
    query.pop('page', None)
    return query.urlencode()
