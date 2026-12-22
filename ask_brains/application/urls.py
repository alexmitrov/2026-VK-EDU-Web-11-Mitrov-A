from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core import views as core_views
from questions import views as question_views


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', question_views.index, name='index'),
    path('hot/', question_views.hot, name='hot'),
    path('question/<int:question_id>/', question_views.question, name='question'),
    path('question/<int:question_id>/answer/<int:answer_id>/fragment/', question_views.answer_fragment, name='answer_fragment'),
    path('search/suggest/', question_views.search_suggest, name='search_suggest'),
    path('ask/', question_views.ask, name='ask'),
    path('question/<int:question_id>/vote/', question_views.vote_question, name='vote_question'),
    path('answer/<int:answer_id>/vote/', question_views.vote_answer, name='vote_answer'),
    path('question/<int:question_id>/answer/<int:answer_id>/correct/', question_views.mark_correct, name='mark_correct'),
    path('login/', core_views.login_view, name='login'),
    path('signup/', core_views.signup_view, name='signup'),
    path('profile/', core_views.profile_view, name='profile'),
    path('logout/', core_views.logout_view, name='logout'),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns
