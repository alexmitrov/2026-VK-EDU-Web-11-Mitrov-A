from django.conf import settings
from django.db import models
from django.db.models import Sum, Case, When, Value, IntegerField


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'

    def __str__(self):
        return self.name


class QuestionQuerySet(models.QuerySet):
    def with_tags(self):
        return self.prefetch_related('tags')

    def with_ratings(self, user=None):
        qs = self.annotate(rating=Sum('likes__value', default=0))
        if user and user.is_authenticated:
            qs = qs.annotate(
                vote=Case(
                    When(likes__user=user, then='likes__value'),
                    default=Value(0),
                    output_field=IntegerField(),
                )
            )
        else:
            qs = qs.annotate(vote=Value(0, output_field=IntegerField()))
        return qs


class QuestionManager(models.Manager):
    def get_queryset(self):
        return QuestionQuerySet(self.model, using=self._db)

    def new(self):
        return self.get_queryset().order_by('-created_at')

    def best(self):
        return self.get_queryset().annotate(rating=Sum('likes__value', default=0)).order_by('-rating', '-created_at')

    def by_tag(self, tag_name):
        return self.get_queryset().filter(tags__name=tag_name)


class Question(models.Model):
    title = models.CharField(max_length=150)
    text = models.TextField(max_length=3000)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='questions',
    )
    tags = models.ManyToManyField(Tag, related_name='questions', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = QuestionManager()

    class Meta:
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'
        ordering = ['-created_at']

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
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='answers',
    )
    text = models.TextField(max_length=3000)
    is_correct = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Ответ'
        verbose_name_plural = 'Ответы'
        ordering = ['-is_correct', '-created_at']

    def __str__(self):
        return f'Ответ: {self.pk} на вопрос {self.question_id}'


class QuestionLike(models.Model):
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [(LIKE, 'Лайк'), (DISLIKE, 'Дизлайк')]

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='likes',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='question_likes',
    )
    value = models.SmallIntegerField(choices=VALUE_CHOICES)

    class Meta:
        verbose_name = 'Лайк вопроса'
        verbose_name_plural = 'Лайки вопросов'
        unique_together = ('question', 'user')


class AnswerLike(models.Model):
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [(LIKE, 'Лайк'), (DISLIKE, 'Дизлайк')]

    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        related_name='likes',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='answer_likes',
    )
    value = models.SmallIntegerField(choices=VALUE_CHOICES)

    class Meta:
        verbose_name = 'Лайк ответа'
        verbose_name_plural = 'Лайки ответов'
        unique_together = ('answer', 'user')