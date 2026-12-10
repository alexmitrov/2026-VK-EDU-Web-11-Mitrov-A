from django.contrib import admin
from .models import Question, Answer, Tag, QuestionLike, AnswerLike


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    raw_id_fields = ('author',)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'author', 'created_at')
    search_fields = ('title', 'text')
    list_filter = ('created_at', 'author')
    inlines = [AnswerInline]
    raw_id_fields = ('author',)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('tags')


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'author', 'created_at', 'is_correct')
    search_fields = ('text',)
    list_filter = ('is_correct', 'created_at')
    raw_id_fields = ('question', 'author')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(QuestionLike)
class QuestionLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'user', 'value')
    list_filter = ('value',)
    raw_id_fields = ('question', 'user')


@admin.register(AnswerLike)
class AnswerLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'answer', 'user', 'value')
    list_filter = ('value',)
    raw_id_fields = ('answer', 'user')