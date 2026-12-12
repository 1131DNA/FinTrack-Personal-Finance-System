from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.imports.views import ImportBatchViewSet, ImportConfirmView, ImportParseView

router = DefaultRouter()
router.register('batches', ImportBatchViewSet, basename='import-batch')

urlpatterns = [
    path('parse/', ImportParseView.as_view(), name='import-parse'),
    path('confirm/', ImportConfirmView.as_view(), name='import-confirm'),
] + router.urls
