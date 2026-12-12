from django.urls import path

from apps.analytics.views import (
    account_distribution,
    balance_trend,
    category_pie,
    category_ranking,
    dashboard,
    monthly_compare,
    trend,
)

urlpatterns = [
    path('dashboard/', dashboard, name='dashboard'),
    path('trend/', trend, name='trend'),
    path('category-pie/', category_pie, name='category-pie'),
    path('monthly-compare/', monthly_compare, name='monthly-compare'),
    path('account-distribution/', account_distribution, name='account-distribution'),
    path('category-ranking/', category_ranking, name='category-ranking'),
    path('balance-trend/', balance_trend, name='balance-trend'),
]
