from django.contrib import admin

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


class TagUsageFilter(admin.SimpleListFilter):
    title = 'Наличие вопросов'
    parameter_name = 'has_questions'

    def lookups(self, request, model_admin):
        return (('yes', 'Есть вопросы'), ('no', 'Нет вопросов'))

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(questions__isnull=False).distinct()
        if self.value() == 'no':
            return queryset.filter(questions__isnull=True)
        return queryset


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    fields = ('text', 'author', 'is_correct', 'created_at')
    readonly_fields = ('created_at',)
    raw_id_fields = ('author',)
    show_change_link = True


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'author', 'created_at', 'answer_count')
    list_display_links = ('id', 'title')
    search_fields = ('title', 'text', 'author__username')
    list_filter = ('created_at',)
    date_hierarchy = 'created_at'
    raw_id_fields = ('author',)
    inlines = (AnswerInline,)
    list_select_related = ('author',)

    def get_queryset(self, request):
        from django.db.models import Count
        return super().get_queryset(request).annotate(_answer_count=Count('answers', distinct=True))

    @admin.display(description='Количество ответов', ordering='_answer_count')
    def answer_count(self, obj):
        return obj._answer_count


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'author', 'created_at', 'is_correct')
    search_fields = ('text', 'question__title', 'author__username')
    list_filter = ('is_correct', 'created_at')
    date_hierarchy = 'created_at'
    raw_id_fields = ('question', 'author')
    list_select_related = ('question', 'author')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'question_count')
    search_fields = ('name',)
    list_filter = (TagUsageFilter,)
    ordering = ('name',)

    def get_queryset(self, request):
        from django.db.models import Count
        return super().get_queryset(request).annotate(_question_count=Count('questions', distinct=True))

    @admin.display(description='Количество вопросов', ordering='_question_count')
    def question_count(self, obj):
        return obj._question_count


@admin.register(QuestionLike)
class QuestionLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'user', 'value')
    search_fields = ('question__title', 'user__username')
    list_filter = ('value',)
    raw_id_fields = ('question', 'user')
    list_select_related = ('question', 'user')


@admin.register(AnswerLike)
class AnswerLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'answer', 'user', 'value')
    search_fields = ('answer__text', 'answer__question__title', 'user__username')
    list_filter = ('value',)
    raw_id_fields = ('answer', 'user')
    list_select_related = ('answer', 'user')
