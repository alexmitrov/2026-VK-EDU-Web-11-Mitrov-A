from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render


def validate_signup_data(username, email, password, password_rep):
    errors = {}
    username = (username or '').strip()
    email = (email or '').strip()

    if not username:
        errors['username_error'] = 'Логин не может быть пустым.'
    elif len(username) > 50:
        errors['username_error'] = 'Логин не должен превышать 50 символов.'
    elif User.objects.filter(username=username).exists():
        errors['username_error'] = 'Данный логин занят.'

    if not email:
        errors['email_error'] = 'Email не может быть пустым.'
    elif len(email) > 254:
        errors['email_error'] = 'Email не должен превышать 254 символа.'
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors['email_error'] = 'Некорректный email.'
        else:
            if User.objects.filter(email=email).exists():
                errors['email_error'] = 'Данный email уже используется.'

    if not password:
        errors['password_error'] = 'Пароль не может быть пустым.'
    elif len(password) < 8:
        errors['password_error'] = 'Пароль должен содержать не менее 8 символов.'
    elif not any(char.isdigit() for char in password) or not any(char.isalpha() for char in password):
        errors['password_error'] = 'Пароль должен содержать буквы и цифры.'

    if password != password_rep:
        errors['password_rep_error'] = 'Пароли не совпадают.'

    return errors


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        user = authenticate(request, username=username, password=request.POST.get('password'))
        if user is not None:
            login(request, user)
            return redirect('index')
        return render(request, 'core/login.html', {'error': 'Неверное имя или пароль', 'username': username})
    return render(request, 'core/login.html')


def signup_view(request):
    if request.method != 'POST':
        return render(request, 'core/signup.html')
    username = request.POST.get('username', '').strip()
    email = request.POST.get('email', '').strip()
    password = request.POST.get('password', '')
    password_rep = request.POST.get('password_rep', '')
    errors = validate_signup_data(username, email, password, password_rep)
    if errors:
        return render(request, 'core/signup.html', {'username': username, 'email': email, **errors})
    User.objects.create_user(username=username, email=email, password=password)
    return redirect('login')


def profile_view(request):
    return redirect('index')


def logout_view(request):
    logout(request)
    return redirect('index')
