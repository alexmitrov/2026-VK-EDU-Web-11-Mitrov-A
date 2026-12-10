from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import render, redirect

from django.core.exceptions import ValidationError
from django.core.validators import validate_email


def validate_signup_data(username, email, password, password_rep, nickname, user=None):
    errors = {}

    if not username:
        errors['username_error'] = 'Логин не может быть пустым.'
    elif len(username) > 50:
        errors['username_error'] = 'Логин не должен превышать 50 символов.'
    elif User.objects.filter(username=username).exclude(pk=user.pk if user else None).exists():
        errors['username_error'] = 'Данный логин занят.'

    if not email:
        errors['email_error'] = 'Email не может быть пустым.'
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors['email_error'] = 'Некорректный email.'
        else:
            if User.objects.filter(email=email).exclude(pk=user.pk if user else None).exists():
                errors['email_error'] = 'Данный email уже используется.'

    if not password:
        errors['password_error'] = 'Пароль не может быть пустым.'
    elif len(password) < 8:
        errors['password_error'] = 'Пароль должен содержать не менее 8 символов.'
    elif not any(c.isdigit() for c in password) or not any(c.isalpha() for c in password):
        errors['password_error'] = 'Пароль должен содержать буквы и цифры.'

    if password != password_rep:
        errors['password_rep_error'] = 'Пароли не совпадают.'

    if nickname and len(nickname) > 50:
        errors['nickname_error'] = 'Никнейм не должен превышать 50 символов.'

    return errors


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('index')

        return render(request, 'core/login.html', {
            'error': 'Неверное имя или пароль',
            'username': username,
        })

    return render(request, 'core/login.html')


def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        nickname = request.POST.get('nickname')
        password = request.POST.get('password')
        password_rep = request.POST.get('password_rep')
        avatar = request.FILES.get('avatar')

        errors = validate_signup_data(username, email, password, password_rep, nickname)
        if errors:
            context = {'username': username, 'email': email, 'nickname': nickname}
            context.update(errors)
            return render(request, 'core/signup.html', context)

        user = User.objects.create_user(username=username, email=email, password=password)
        user.profile.nickname = nickname
        if avatar:
            user.profile.avatar = avatar
        user.profile.save()

        return redirect('login')

    return render(request, 'core/signup.html')


def profile_view(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user

    if request.method == 'POST':
        username = request.POST.get('username', user.username)
        email = request.POST.get('email', user.email)
        nickname = request.POST.get('nickname', user.profile.nickname)

        errors = validate_signup_data(
            username, email,
            password=None, password_rep=None,
            nickname=nickname,
            user=user,
        )

        errors.pop('password_error', None)
        errors.pop('password_rep_error', None)

        if errors:
            context = {'user': user}
            context.update(errors)
            return render(request, 'core/profile.html', context)

        user.username = username
        user.email = email
        user.save()

        user.profile.nickname = nickname
        avatar = request.FILES.get('avatar')
        if avatar:
            user.profile.avatar = avatar
        user.profile.save()

        return redirect('profile')

    return render(request, 'core/profile.html', {'user': user})


def logout_view(request):
    logout(request)
    return redirect('index')
