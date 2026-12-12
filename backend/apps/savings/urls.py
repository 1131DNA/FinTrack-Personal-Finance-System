from rest_framework.routers import DefaultRouter

from apps.savings.views import SavingsGoalViewSet

router = DefaultRouter()
router.register('', SavingsGoalViewSet, basename='savings-goal')

urlpatterns = router.urls
