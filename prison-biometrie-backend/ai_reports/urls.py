from django.urls import path
from .views import MonthlyAIReportView, verify_official_report

urlpatterns = [
    path('generer-rapport/', MonthlyAIReportView.as_view(), name='generer-rapport-ia'),
    path('verifier-rapport/<uuid:audit_id>/', verify_official_report, name='verify-official-report'),
]