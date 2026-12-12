from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.budgets.models import Budget
from apps.budgets.serializers import BudgetSerializer
from apps.transactions.models import Transaction
from config.money import fmt


class BudgetViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BudgetSerializer
    pagination_class = None  # 预算按月创建,数量少,返回完整列表

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user).prefetch_related('details__category').order_by('-month')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['get'])
    def progress(self, request, pk=None):
        """预算使用进度:总支出、分类支出、超支分类。"""
        budget = self.get_object()
        year, month = map(int, budget.month.split('-'))
        expenses = (
            Transaction.objects.filter(
                user=request.user,
                type=Transaction.TYPE_EXPENSE,
                transacted_at__year=year,
                transacted_at__month=month,
            )
        )
        total_spent = expenses.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        by_category = {
            row['category']: row['total']
            for row in expenses.values('category').annotate(total=Sum('amount'))
        }
        details = []
        for detail in budget.details.select_related('category').all():
            spent = by_category.get(detail.category_id, Decimal('0'))
            details.append(
                {
                    'id': detail.id,
                    'category': detail.category_id,
                    'category_name': detail.category.name,
                    'category_icon': detail.category.icon,
                    'budget_amount': fmt(detail.amount),
                    'spent': fmt(spent),
                    'remaining': fmt(detail.amount - spent),
                    'ratio': float(spent / detail.amount) if detail.amount else 0,
                    'over': spent > detail.amount,
                }
            )
        total_budget = budget.total_amount
        return Response(
            {
                'month': budget.month,
                'total_budget': fmt(total_budget),
                'total_spent': fmt(total_spent),
                'total_remaining': fmt(total_budget - total_spent),
                'total_ratio': float(total_spent / total_budget) if total_budget else 0,
                'total_over': total_spent > total_budget if total_budget else False,
                'details': details,
                'over_count': sum(1 for d in details if d['over']),
            }
        )
