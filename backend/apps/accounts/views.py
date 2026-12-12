from decimal import Decimal

from django.db import transaction as db_transaction
from django.db.models import Q, Sum
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.models import Account
from apps.accounts.serializers import AccountSerializer
from apps.transactions.models import Transaction
from config.money import fmt


class AccountViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = AccountSerializer
    pagination_class = None  # 账户数量少,返回完整列表供前端下拉选择

    def get_queryset(self):
        return Account.objects.filter(user=self.request.user).order_by('id')

    def perform_create(self, serializer):
        initial = serializer.validated_data.get('initial_balance', Decimal('0'))
        serializer.save(user=self.request.user, balance=initial)

    def perform_update(self, serializer):
        """修改初始余额时同步调整当前余额;已有交易的账户不允许改初始余额(避免流水错乱)。"""
        account = self.get_object()
        new_initial = serializer.validated_data.get('initial_balance')
        if new_initial is not None and new_initial != account.initial_balance:
            has_transactions = Transaction.objects.filter(
                Q(account=account) | Q(transfer_to_account=account)
            ).exists()
            if has_transactions:
                raise serializers.ValidationError('该账户已有交易流水,不能修改初始余额')
            serializer.save(user=self.request.user, balance=new_initial)
        else:
            serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'], url_path='check-balance')
    def check_balance(self, request):
        """余额一致性校验:流水聚合 vs 账户余额,返回漂移账户并可重算。"""
        user = request.user
        accounts = list(Account.objects.filter(user=user))
        out_agg = dict(
            Transaction.objects.filter(user=user, account__user=user)
            .values('account')
            .annotate(total=Sum('amount'))
            .values_list('account', 'total')
        )
        in_agg = dict(
            Transaction.objects.filter(user=user, transfer_to_account__isnull=False)
            .values('transfer_to_account')
            .annotate(total=Sum('amount'))
            .values_list('transfer_to_account', 'total')
        )
        # 按类型拆分转出/支出/收入
        out_by_type = {}
        for row in (
            Transaction.objects.filter(user=user, account__user=user)
            .values('account', 'type')
            .annotate(total=Sum('amount'))
        ):
            out_by_type[(row['account'], row['type'])] = row['total']

        drift = []
        for acc in accounts:
            initial = acc.initial_balance
            income = out_by_type.get((acc.id, 'income'), Decimal('0'))
            expense = out_by_type.get((acc.id, 'expense'), Decimal('0'))
            transfer_out = out_by_type.get((acc.id, 'transfer'), Decimal('0'))
            transfer_in = in_agg.get(acc.id, Decimal('0'))
            computed = initial + income - expense - transfer_out + transfer_in
            if computed != acc.balance:
                drift.append(
                    {
                        'id': acc.id,
                        'name': acc.name,
                        'balance': fmt(acc.balance),
                        'computed': fmt(computed),
                        'diff': fmt(computed - acc.balance),
                    }
                )
        return Response({'drift_count': len(drift), 'drift': drift})

    @action(detail=False, methods=['post'], url_path='recalculate')
    def recalculate(self, request):
        """重算所有账户余额(修复漂移)。事务内执行。"""
        user = request.user
        with db_transaction.atomic():
            accounts = list(Account.objects.select_for_update().filter(user=user))
            out_by_type = {}
            for row in (
                Transaction.objects.filter(user=user, account__user=user)
                .values('account', 'type')
                .annotate(total=Sum('amount'))
            ):
                out_by_type[(row['account'], row['type'])] = row['total']
            in_agg = dict(
                Transaction.objects.filter(user=user, transfer_to_account__isnull=False)
                .values('transfer_to_account')
                .annotate(total=Sum('amount'))
                .values_list('transfer_to_account', 'total')
            )
            for acc in accounts:
                computed = (
                    acc.initial_balance
                    + out_by_type.get((acc.id, 'income'), Decimal('0'))
                    - out_by_type.get((acc.id, 'expense'), Decimal('0'))
                    - out_by_type.get((acc.id, 'transfer'), Decimal('0'))
                    + in_agg.get(acc.id, Decimal('0'))
                )
                acc.balance = computed
                acc.save(update_fields=['balance'])
        return Response({'message': f'已重算 {len(accounts)} 个账户的余额'})
