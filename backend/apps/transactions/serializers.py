from rest_framework import serializers

from apps.accounts.models import Account
from apps.categories.models import Category
from apps.transactions.models import Transaction


class TransactionSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source='account.name', read_only=True)
    transfer_to_account_name = serializers.CharField(source='transfer_to_account.name', read_only=True, default=None)
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)
    type_display = serializers.CharField(source='get_type_display', read_only=True)

    class Meta:
        model = Transaction
        fields = [
            'id',
            'account',
            'account_name',
            'transfer_to_account',
            'transfer_to_account_name',
            'category',
            'category_name',
            'type',
            'type_display',
            'amount',
            'transacted_at',
            'note',
            'source',
            'import_batch',
            'created_at',
        ]
        read_only_fields = ['id', 'source', 'import_batch', 'created_at']

    def validate(self, attrs):
        user = self.context['request'].user
        tx_type = attrs.get('type', getattr(self.instance, 'type', None))
        account = attrs.get('account', getattr(self.instance, 'account', None))
        transfer_to = attrs.get('transfer_to_account', getattr(self.instance, 'transfer_to_account', None))
        category = attrs.get('category', getattr(self.instance, 'category', None))

        if not tx_type:
            raise serializers.ValidationError('交易类型不能为空')

        if account and account.user_id != user.id:
            raise serializers.ValidationError('账户不存在')

        if tx_type == Transaction.TYPE_TRANSFER:
            if not transfer_to:
                raise serializers.ValidationError('转账必须选择转入账户')
            if transfer_to.user_id != user.id:
                raise serializers.ValidationError('转入账户不存在')
            if account and transfer_to and account.id == transfer_to.id:
                raise serializers.ValidationError('转出账户与转入账户不能相同')
            attrs['category'] = None
        else:
            attrs['transfer_to_account'] = None
            if not category:
                raise serializers.ValidationError('请选择交易分类')
            if category.user_id != user.id:
                raise serializers.ValidationError('分类不存在')
            if category.kind != tx_type:
                raise serializers.ValidationError(f'该分类不是{"收入" if tx_type == "income" else "支出"}分类')

        return attrs

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('金额必须大于 0')
        return value
