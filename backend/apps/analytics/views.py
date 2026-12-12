"""消费分析与仪表盘统计。

所有统计均:1) 仅限当前用户;2) 排除转账(transfer 不计收支)。
"""

from datetime import datetime
from decimal import Decimal

from django.db.models import Case, DecimalField, Sum, When
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.accounts.models import Account
from apps.budgets.models import Budget
from apps.transactions.models import Transaction
from apps.transactions.serializers import TransactionSerializer
from config.money import fmt


def _month_range(month_str):
    """'YYYY-MM' → (start, end)。"""
    year, month = map(int, month_str.split('-'))
    start = timezone.make_aware(datetime(year, month, 1))
    if month == 12:
        end = timezone.make_aware(datetime(year + 1, 1, 1))
    else:
        end = timezone.make_aware(datetime(year, month + 1, 1))
    return start, end


def _month_start_offset(months):
    """当前月往前推 months-1 个月的月初。"""
    now = timezone.now()
    start_month = (now.year * 12 + now.month - 1) - (months - 1)
    return timezone.make_aware(datetime(start_month // 12, start_month % 12 + 1, 1))


def _fill_months(start, months, data, default):
    """按月份补齐缺失数据。data: {YYYY-MM: value}。"""
    result = []
    for i in range(months):
        m = (start.year * 12 + start.month - 1) + i
        key = f'{m // 12:04d}-{m % 12 + 1:02d}'
        result.append({'month': key, **data.get(key, default)})
    return result


@api_view(['GET'])
def dashboard(request):
    user = request.user
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    total_assets = Account.objects.filter(user=user).aggregate(total=Sum('balance'))['total'] or Decimal('0')

    month_agg = Transaction.objects.filter(
        user=user, type__in=['income', 'expense'], transacted_at__gte=month_start
    ).aggregate(
        income=Sum(Case(When(type='income', then='amount'), default=0, output_field=DecimalField(max_digits=12, decimal_places=2))),
        expense=Sum(Case(When(type='expense', then='amount'), default=0, output_field=DecimalField(max_digits=12, decimal_places=2))),
    )
    month_income = month_agg['income'] or Decimal('0')
    month_expense = month_agg['expense'] or Decimal('0')

    # 本月预算
    month_str = now.strftime('%Y-%m')
    budget_info = None
    budget = Budget.objects.filter(user=user, month=month_str).first()
    if budget:
        year, month = map(int, month_str.split('-'))
        spent = (
            Transaction.objects.filter(
                user=user, type='expense', transacted_at__year=year, transacted_at__month=month
            ).aggregate(total=Sum('amount'))['total']
            or Decimal('0')
        )
        budget_info = {
            'total': fmt(budget.total_amount),
            'spent': fmt(spent),
            'remaining': fmt(budget.total_amount - spent),
            'ratio': float(spent / budget.total_amount) if budget.total_amount else 0,
            'over': spent > budget.total_amount,
        }

    recent = Transaction.objects.filter(user=user).select_related('account', 'category')[:8]
    return Response(
        {
            'total_assets': fmt(total_assets),
            'month_income': fmt(month_income),
            'month_expense': fmt(month_expense),
            'month_balance': fmt(month_income - month_expense),
            'budget': budget_info,
            'recent_transactions': TransactionSerializer(recent, many=True).data,
        }
    )


@api_view(['GET'])
def trend(request):
    """近 N 个月收支趋势(排除转账)。"""
    user = request.user
    months = int(request.query_params.get('months', 6))
    start = _month_start_offset(months)

    rows = (
        Transaction.objects.filter(user=user, type__in=['income', 'expense'], transacted_at__gte=start)
        .annotate(month=TruncMonth('transacted_at'))
        .values('month', 'type')
        .annotate(total=Sum('amount'))
        .order_by('month')
    )
    data = {}
    for row in rows:
        key = row['month'].strftime('%Y-%m')
        data.setdefault(key, {'income': '0.00', 'expense': '0.00'})
        data[key][row['type']] = fmt(row['total'])
    result = _fill_months(start, months, data, {'income': '0.00', 'expense': '0.00'})
    return Response({'months': result})


@api_view(['GET'])
def category_pie(request):
    """支出类别占比。参数:month=YYYY-MM(可选)。"""
    user = request.user
    qs = Transaction.objects.filter(user=user, type='expense')
    month = request.query_params.get('month')
    if month:
        start, end = _month_range(month)
        qs = qs.filter(transacted_at__gte=start, transacted_at__lt=end)
    rows = qs.values('category__name').annotate(total=Sum('amount')).order_by('-total')
    return Response(
        {'data': [{'name': r['category__name'], 'value': fmt(r['total'])} for r in rows]}
    )


@api_view(['GET'])
def monthly_compare(request):
    """每月消费对比(近 N 月总支出)。"""
    user = request.user
    months = int(request.query_params.get('months', 6))
    start = _month_start_offset(months)
    rows = (
        Transaction.objects.filter(user=user, type='expense', transacted_at__gte=start)
        .annotate(month=TruncMonth('transacted_at'))
        .values('month')
        .annotate(total=Sum('amount'))
        .order_by('month')
    )
    data = {r['month'].strftime('%Y-%m'): {'total': fmt(r['total'])} for r in rows}
    return Response({'data': _fill_months(start, months, data, {'total': '0.00'})})


@api_view(['GET'])
def account_distribution(request):
    """账户余额分布。"""
    accounts = Account.objects.filter(user=request.user).order_by('-balance')
    return Response(
        {'data': [{'name': a.name, 'value': fmt(a.balance), 'type': a.type} for a in accounts]}
    )


@api_view(['GET'])
def category_ranking(request):
    """消费类别排行(支出金额降序)。参数:month 可选。"""
    user = request.user
    qs = Transaction.objects.filter(user=user, type='expense')
    month = request.query_params.get('month')
    if month:
        start, end = _month_range(month)
        qs = qs.filter(transacted_at__gte=start, transacted_at__lt=end)
    rows = qs.values('category__name').annotate(total=Sum('amount')).order_by('-total')[:10]
    return Response({'data': [{'name': r['category__name'], 'total': fmt(r['total'])} for r in rows]})


@api_view(['GET'])
def balance_trend(request):
    """收支结余趋势(近 N 月:收入-支出)。"""
    user = request.user
    months = int(request.query_params.get('months', 6))
    start = _month_start_offset(months)
    rows = (
        Transaction.objects.filter(user=user, type__in=['income', 'expense'], transacted_at__gte=start)
        .annotate(month=TruncMonth('transacted_at'))
        .values('month', 'type')
        .annotate(total=Sum('amount'))
    )
    data = {}
    for row in rows:
        key = row['month'].strftime('%Y-%m')
        data.setdefault(key, {'income': Decimal('0'), 'expense': Decimal('0')})
        data[key][row['type']] = row['total']
    result = []
    for i in range(months):
        m = (start.year * 12 + start.month - 1) + i
        key = f'{m // 12:04d}-{m % 12 + 1:02d}'
        item = data.get(key, {'income': Decimal('0'), 'expense': Decimal('0')})
        result.append({'month': key, 'balance': fmt(item['income'] - item['expense'])})
    return Response({'data': result})
