import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Answer, Question, Tag

VALID_TAG_RE = re.compile(r'^[a-zA-Zа-яА-ЯёЁ0-9_-]+$')


class QuestionForm(forms.ModelForm):
    tags_text = forms.CharField(label='Теги', required=False, max_length=200, widget=forms.TextInput(attrs={'class': 'form-control border-dark'}))

    class Meta:
        model = Question
        fields = ('title', 'text')
        labels = {
            'title': 'Заголовок',
            'text': 'Текст вопроса',
        }
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control border-dark', 'maxlength': 150}),
            'text': forms.Textarea(attrs={'class': 'form-control border-dark', 'rows': 6, 'maxlength': 3000}),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if not title:
            raise ValidationError('Заголовок не может быть пустым.')
        return title

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if not text:
            raise ValidationError('Текст вопроса не может быть пустым.')
        return text

    def clean_tags_text(self):
        raw_tags = self.cleaned_data['tags_text']
        names = list(dict.fromkeys(name.strip() for name in raw_tags.split(',') if name.strip()))
        if len(names) > 3:
            raise ValidationError('Можно указать не более трёх тегов.')
        for name in names:
            if len(name) > 50 or not VALID_TAG_RE.fullmatch(name):
                raise ValidationError('Теги должны содержать только буквы, цифры, дефис или подчёркивание и не превышать 50 символов.')
        return names

    def save(self, commit=True, author=None):
        question = super().save(commit=False)
        question.author = author
        if commit:
            question.save()
            tags = [Tag.objects.get_or_create(name=name)[0] for name in self.cleaned_data['tags_text']]
            question.tags.set(tags)
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ('text',)
        labels = {'text': 'Ваш ответ'}
        widgets = {'text': forms.Textarea(attrs={'class': 'form-control mb-3 border-dark', 'rows': 4, 'maxlength': 3000})}

    def clean_text(self):
        text = self.cleaned_data['text'].strip()
        if not text:
            raise ValidationError('Текст ответа не может быть пустым.')
        return text

    def save(self, commit=True, question=None, author=None):
        answer = super().save(commit=False)
        answer.question = question
        answer.author = author
        if commit:
            answer.save()
        return answer
