from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ReconnaissanceFacialeViewSet

router = DefaultRouter()
router.register(r'reconnaissance-faciale', ReconnaissanceFacialeViewSet)

urlpatterns = [
    path('', include(router.urls)),
]