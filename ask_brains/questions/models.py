from django.conf import settings
from django.db import models
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.contrib.postgres.indexes import GinIndex


class Tag(models.Model):
    name = models.CharField('Название', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        ordering = ['name']

    def __str__(self):
        return self.name


class QuestionLike(models.Model):
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [(LIKE, 'Лайк'), (DISLIKE, 'Дизлайк')]

    question = models.ForeignKey(
        'Question',
        on_delete=models.CASCADE,
        related_name='likes',
        verbose_name='Вопрос',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='question_likes',
        verbose_name='Пользователь',
    )
    value = models.SmallIntegerField('Оценка', choices=VALUE_CHOICES)

    class Meta:
        verbose_name = 'Лайк вопроса'
        verbose_name_plural = 'Оценки вопросов'
        unique_together = ('question', 'user')

    def __str__(self):
        return f'{self.user} — {self.question_id}: {self.value}'


class AnswerLike(models.Model):
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [(LIKE, 'Лайк'), (DISLIKE, 'Дизлайк')]

    answer = models.ForeignKey(
        'Answer',
        on_delete=models.CASCADE,
        related_name='likes',
        verbose_name='Ответ',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='answer_likes',
        verbose_name='Пользователь',
    )
    value = models.SmallIntegerField('Оценка', choices=VALUE_CHOICES)

    class Meta:
        verbose_name = 'Лайк ответа'
        verbose_name_plural = 'Оценки ответов'
        unique_together = ('answer', 'user')

    def __str__(self):
        return f'{self.user} — {self.answer_id}: {self.value}'


class QuestionQuerySet(models.QuerySet):
    def new(self):
        return self.order_by('-created_at', '-pk')

    def best(self, user=None):
        return self.with_ratings(user).order_by('-rating', '-created_at', '-pk')

    def by_tag(self, tag_name):
        return self.filter(tags__name=tag_name)

    def search(self, query):
        vector = SearchVector('title', weight='A', config='russian') + SearchVector('text', weight='B', config='russian')
        search_query = SearchQuery(query, config='russian', search_type='websearch')
        return self.annotate(search=vector, rank=SearchRank(vector, search_query)).filter(
            search=search_query
        ).order_by('-rank', '-created_at')

    def with_tags(self):
        return self.prefetch_related('tags')

    def with_counts(self):
        answer_count_query = (
            Answer.objects.filter(question_id=OuterRef('pk'))
            .order_by()
            .values('question_id')
            .annotate(total=Count('pk'))
            .values('total')[:1]
        )
        return self.annotate(
            answers_count=Coalesce(
                Subquery(answer_count_query, output_field=IntegerField()),
                Value(0),
                output_field=IntegerField(),
            )
        )

    def with_ratings(self, user=None):
        rating_query = (
            QuestionLike.objects.filter(question_id=OuterRef('pk'))
            .order_by()
            .values('question_id')
            .annotate(total=Sum('value'))
            .values('total')[:1]
        )
        queryset = self.annotate(
            rating=Coalesce(
                Subquery(rating_query, output_field=IntegerField()),
                Value(0),
                output_field=IntegerField(),
            )
        )
        if user is not None and user.is_authenticated:
            vote_query = QuestionLike.objects.filter(
                question_id=OuterRef('pk'),
                user_id=user.pk,
            ).values('value')[:1]
            queryset = queryset.annotate(
                vote=Coalesce(
                    Subquery(vote_query, output_field=IntegerField()),
                    Value(0),
                    output_field=IntegerField(),
                )
            )
        else:
            queryset = queryset.annotate(vote=Value(0, output_field=IntegerField()))
        return queryset


class QuestionManager(models.Manager.from_queryset(QuestionQuerySet)):
    pass


class AnswerQuerySet(models.QuerySet):
    def with_ratings(self, user=None):
        rating_query = (
            AnswerLike.objects.filter(answer_id=OuterRef('pk'))
            .order_by()
            .values('answer_id')
            .annotate(total=Sum('value'))
            .values('total')[:1]
        )
        queryset = self.annotate(
            rating=Coalesce(
                Subquery(rating_query, output_field=IntegerField()),
                Value(0),
                output_field=IntegerField(),
            )
        )
        if user is not None and user.is_authenticated:
            vote_query = AnswerLike.objects.filter(
                answer_id=OuterRef('pk'),
                user_id=user.pk,
            ).values('value')[:1]
            queryset = queryset.annotate(
                vote=Coalesce(
                    Subquery(vote_query, output_field=IntegerField()),
                    Value(0),
                    output_field=IntegerField(),
                )
            )
        else:
            queryset = queryset.annotate(vote=Value(0, output_field=IntegerField()))
        return queryset


class Question(models.Model):
    title = models.CharField('Заголовок', max_length=150)
    text = models.TextField('Текст вопроса', max_length=3000)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='questions',
        verbose_name='Автор',
    )
    tags = models.ManyToManyField(Tag, related_name='questions', blank=True, verbose_name='Теги')
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    objects = QuestionManager()

    class Meta:
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'
        ordering = ['-created_at', '-pk']
        indexes = [
            GinIndex(
                SearchVector('title', weight='A', config='russian') +
                SearchVector('text', weight='B', config='russian'),
                name='question_search_gin',
            ),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('question', kwargs={'question_id': self.pk})


class Answer(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='answers',
        verbose_name='Вопрос',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='answers',
        verbose_name='Автор',
    )
    text = models.TextField('Текст ответа', max_length=3000)
    is_correct = models.BooleanField('Правильный ответ', default=False)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    objects = AnswerQuerySet.as_manager()

    class Meta:
        verbose_name = 'Ответ'
        verbose_name_plural = 'Ответы'
        ordering = ['-is_correct', '-created_at', '-pk']

    def __str__(self):
        return f'Ответ {self.pk} на вопрос {self.question_id}'
