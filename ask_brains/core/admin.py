from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
import re

from .models import Profile


USERNAME_RE = re.compile(r'^[A-Za-z0-9._-]{3,30}$')


class ProfileInline(admin.StackedInline):
    model = Profile
    extra = 0
    max_num = 1
    can_delete = True
    fields = ('avatar',)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    list_filter = ('user__is_staff',)
    raw_id_fields = ('user',)
    list_select_related = ('user',)


class UserChangeAdminForm(forms.ModelForm):
    class Meta:
        model = User
        fields = '__all__'

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if not USERNAME_RE.fullmatch(username):
            raise ValidationError('Логин должен содержать от 3 до 30 символов: английские буквы, цифры, точку, дефис или подчёркивание.')
        if User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists():
            raise ValidationError('Данный логин уже занят.')
        return username


class CustomUserAdmin(UserAdmin):
    form = UserChangeAdminForm
    inlines = (ProfileInline,)
    fieldsets = (
        (None, {'fields': ('username',)}),
        ('Персональная информация', {'fields': ('first_name', 'last_name', 'email')}),
        ('Права доступа', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Важные даты', {'fields': ('last_login', 'date_joined')}),
    )
    list_display = ('id', 'username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('groups')


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
admin.site.site_header = 'Администрирование AskBrains'
admin.site.site_title = 'AskBrains - администрирование'
admin.site.index_title = 'Управление приложением'
