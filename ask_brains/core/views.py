from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import ProfileForm, SignupForm
from .models import Profile


def login_view(request):
    next_url = request.POST.get('next', request.GET.get('next', ''))
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect('index')
    return render(request, 'core/login.html', {'form': form, 'next': next_url})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('index')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('index')
    return render(request, 'core/signup.html', {'form': form})


@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    changing_password = request.method == 'POST' and 'change_password' in request.POST
    form = ProfileForm(
        request.POST if request.method == 'POST' and not changing_password else None,
        request.FILES if request.method == 'POST' and not changing_password else None,
        instance=profile,
        user=request.user,
    )
    password_form = PasswordChangeForm(
        request.user,
        request.POST if changing_password else None,
    )
    password_form.fields['old_password'].widget.attrs.pop('autofocus', None)
    if changing_password:
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            return redirect('profile')
    elif request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('profile')
    return render(request, 'core/profile.html', {'form': form, 'password_form': password_form})


def logout_view(request):
    if request.method == 'POST':
        next_url = request.POST.get('next', '')
        logout(request)
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
    return redirect('index')
