from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    extra = 1
    max_num = 1
    can_delete = True


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'nickname')
    search_fields = ('user__username', 'user__email', 'nickname')
    list_filter = ('user__is_staff',)
    raw_id_fields = ('user',)
    list_select_related = ('user',)


class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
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
