import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Profile

User = get_user_model()
USERNAME_RE = re.compile(r'^[A-Za-z0-9._-]{3,30}$')


class SignupForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control border-dark'}), label='Пароль')
    password_rep = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control border-dark'}), label='Повторите пароль')

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control border-dark'}),
            'email': forms.EmailInput(attrs={'class': 'form-control border-dark'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control border-dark'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control border-dark'}),
        }
        labels = {
            'username': 'Логин',
            'email': 'Email',
            'first_name': 'Имя',
            'last_name': 'Фамилия',
        }

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if not USERNAME_RE.fullmatch(username):
            raise ValidationError('Логин должен содержать от 3 до 30 символов: английские буквы, цифры, точку, дефис или подчёркивание.')
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('Данный логин уже занят.')
        return username

    def clean_first_name(self):
        first_name = self.cleaned_data['first_name'].strip()
        if not first_name:
            raise ValidationError('Имя не может быть пустым.')
        return first_name

    def clean_last_name(self):
        return self.cleaned_data['last_name'].strip()

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('Данный email уже используется.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_rep = cleaned_data.get('password_rep')
        if password:
            try:
                validate_password(password, self.instance)
            except ValidationError as error:
                self.add_error('password', error)
        if password and password_rep and password != password_rep:
            self.add_error('password_rep', 'Пароли не совпадают.')
        return cleaned_data

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            self.save_m2m()
        return user


class ProfileForm(forms.ModelForm):
    username = forms.CharField(label='Логин', max_length=30, widget=forms.TextInput(attrs={'class': 'form-control border-dark'}))
    email = forms.EmailField(label='Email', widget=forms.EmailInput(attrs={'class': 'form-control border-dark'}))
    first_name = forms.CharField(label='Имя', max_length=150, widget=forms.TextInput(attrs={'class': 'form-control border-dark'}))
    last_name = forms.CharField(label='Фамилия', max_length=150, required=False, widget=forms.TextInput(attrs={'class': 'form-control border-dark'}))

    class Meta:
        model = Profile
        fields = ('avatar',)
        widgets = {
            'avatar': forms.FileInput(
                attrs={
                    'class': 'form-control border-dark',
                    'accept': 'image/*',
                }
            ),
        }
        labels = {'avatar': 'Аватар'}

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.fields['username'].initial = self.user.username
        self.fields['email'].initial = self.user.email
        self.fields['first_name'].initial = self.user.first_name or self.user.username
        self.fields['last_name'].initial = self.user.last_name

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if not USERNAME_RE.fullmatch(username):
            raise ValidationError('Логин должен содержать от 3 до 30 символов: английские буквы, цифры, точку, дефис или подчёркивание.')
        if User.objects.filter(username__iexact=username).exclude(pk=self.user.pk).exists():
            raise ValidationError('Данный логин уже занят.')
        return username

    def clean_first_name(self):
        first_name = self.cleaned_data['first_name'].strip()
        if not first_name:
            raise ValidationError('Имя не может быть пустым.')
        return first_name

    def clean_last_name(self):
        return self.cleaned_data['last_name'].strip()

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise ValidationError('Данный email уже используется.')
        return email

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=False)
        self.user.username = self.cleaned_data['username']
        self.user.email = self.cleaned_data['email']
        self.user.first_name = self.cleaned_data['first_name']
        self.user.last_name = self.cleaned_data['last_name']
        if commit:
            self.user.save(update_fields=('username', 'email', 'first_name', 'last_name'))
            profile.user = self.user
            profile.save()
        return profile
