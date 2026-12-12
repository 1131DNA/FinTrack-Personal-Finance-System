from decimal import Decimal

from django.db import transaction as db_transaction
from django.db.models import Q
import django_filters
from django_filters.rest_framework import DjangoFilterBackend, FilterSet
from rest_framework import filters, mixins, serializers, viewsets

from apps.accounts.models import Account
from apps.transactions.models import Transaction
from apps.transactions.serializers import TransactionSerializer


class TransactionFilter(FilterSet):
    """日期/金额/账户/类别/类型筛选 + 关键词搜索。"""

    date_from = django_filters.DateTimeFilter(field_name='transacted_at', lookup_expr='gte')
    date_to = django_filters.DateTimeFilter(field_name='transacted_at', lookup_expr='lte')
    amount_min = django_filters.NumberFilter(field_name='amount', lookup_expr='gte')
    amount_max = django_filters.NumberFilter(field_name='amount', lookup_expr='lte')

    class Meta:
        model = Transaction
        fields = ['type', 'account', 'category', 'transfer_to_account']


class TransactionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = TransactionSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = TransactionFilter
    search_fields = ['note', 'category__name', 'account__name']
    ordering_fields = ['transacted_at', 'amount', 'created_at']
    ordering = ['-transacted_at', '-id']

    def get_queryset(self):
        return (
            Transaction.objects.filter(user=self.request.user)
            .select_related('account', 'transfer_to_account', 'category')
            .all()
        )

    def _check_balance(self, account, amount):
        if account.balance - amount < 0:
            raise serializers.ValidationError(f'账户「{account.name}」余额不足')

    @db_transaction.atomic
    def perform_create(self, serializer):
        attrs = serializer.validated_data
        user = self.request.user
        # 锁定账户行,防止并发余额错误
        account = Account.objects.select_for_update().get(pk=attrs['account'].pk, user=user)
        if attrs['type'] == Transaction.TYPE_TRANSFER:
            transfer_to = Account.objects.select_for_update().get(pk=attrs['transfer_to_account'].pk, user=user)
            self._check_balance(account, attrs['amount'])
            tx = serializer.save(user=user, account=account, transfer_to_account=transfer_to)
        else:
            if attrs['type'] == Transaction.TYPE_EXPENSE:
                self._check_balance(account, attrs['amount'])
            tx = serializer.save(user=user, account=account)
        tx.apply_balance_change(+1)
        return tx

    @db_transaction.atomic
    def perform_update(self, serializer):
        user = self.request.user
        old = self.get_object()
        old.apply_balance_change(-1)  # 先回滚旧流水
        attrs = serializer.validated_data
        # partial update:未提交的字段沿用旧值
        account = attrs.get('account', old.account)
        account = Account.objects.select_for_update().get(pk=account.pk, user=user)
        tx_type = attrs.get('type', old.type)
        amount = attrs.get('amount', old.amount)
        if tx_type == Transaction.TYPE_TRANSFER:
            transfer_to = attrs.get('transfer_to_account', old.transfer_to_account)
            transfer_to = Account.objects.select_for_update().get(pk=transfer_to.pk, user=user)
            self._check_balance(account, amount)
            tx = serializer.save(user=user, account=account, transfer_to_account=transfer_to)
        else:
            if tx_type == Transaction.TYPE_EXPENSE:
                self._check_balance(account, amount)
            tx = serializer.save(user=user, account=account)
        tx.apply_balance_change(+1)
        return tx

    @db_transaction.atomic
    def perform_destroy(self, instance):
        instance.apply_balance_change(-1)  # 回滚对余额的影响
        instance.delete()
