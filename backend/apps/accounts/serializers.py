from rest_framework import serializers

from apps.accounts.models import Account


class AccountSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_type_display', read_only=True)

    class Meta:
        model = Account
        fields = [
            'id',
            'name',
            'type',
            'type_display',
            'initial_balance',
            'balance',
            'note',
            'created_at',
        ]
        read_only_fields = ['id', 'balance', 'created_at']

    def validate_initial_balance(self, value):
        if value < 0:
            raise serializers.ValidationError('初始余额不能为负数')
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        name = attrs.get('name', getattr(self.instance, 'name', None))
        qs = Account.objects.filter(user=user, name=name)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('已存在同名账户')
        return attrs
