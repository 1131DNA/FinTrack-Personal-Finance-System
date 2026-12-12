from rest_framework import serializers

from apps.budgets.models import Budget, BudgetDetail
from apps.categories.models import Category


class BudgetDetailSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_icon = serializers.CharField(source='category.icon', read_only=True, default='')

    class Meta:
        model = BudgetDetail
        fields = ['id', 'category', 'category_name', 'category_icon', 'amount']
        read_only_fields = ['id']

    def validate_category(self, value):
        user = self.context['request'].user
        if value.user_id != user.id:
            raise serializers.ValidationError('分类不存在')
        if value.kind != Category.KIND_EXPENSE:
            raise serializers.ValidationError('预算仅支持支出分类')
        return value


class BudgetSerializer(serializers.ModelSerializer):
    details = BudgetDetailSerializer(many=True)

    class Meta:
        model = Budget
        fields = ['id', 'month', 'total_amount', 'details', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_month(self, value):
        import re

        if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', value):
            raise serializers.ValidationError('月份格式应为 YYYY-MM')
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        month = attrs.get('month', getattr(self.instance, 'month', None))
        qs = Budget.objects.filter(user=user, month=month)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(f'{month} 的预算已存在')
        return attrs

    def create(self, validated_data):
        details_data = validated_data.pop('details', [])
        budget = Budget.objects.create(**validated_data)
        for detail in details_data:
            BudgetDetail.objects.create(budget=budget, **detail)
        return budget

    def update(self, instance, validated_data):
        details_data = validated_data.pop('details', None)
        instance.month = validated_data.get('month', instance.month)
        instance.total_amount = validated_data.get('total_amount', instance.total_amount)
        instance.save()
        if details_data is not None:
            instance.details.all().delete()
            for detail in details_data:
                BudgetDetail.objects.create(budget=instance, **detail)
        return instance
