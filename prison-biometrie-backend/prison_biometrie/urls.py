from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),
    path('api/dashboard/', include('dashboard.urls')),

    path('api/', include('users.urls')),              # 👈 CHANGEZ CECI (suppression de "users/")

    path('api/auth-audit/', include('authentication_audit.urls')),
    path('api/', include('biometrie.urls')),
    path('api/ai/', include('ai_reports.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)