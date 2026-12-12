from rest_framework import serializers

from apps.categories.models import Category


class CategorySerializer(serializers.ModelSerializer):
    transaction_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'kind', 'icon', 'is_default', 'created_at', 'transaction_count']
        read_only_fields = ['id', 'is_default', 'created_at']

    def validate(self, attrs):
        # 更新时校验同名冲突(同用户同方向)
        user = self.context['request'].user
        name = attrs.get('name', getattr(self.instance, 'name', None))
        kind = attrs.get('kind', getattr(self.instance, 'kind', None))
        qs = Category.objects.filter(user=user, name=name, kind=kind)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('已存在同名分类')
        return attrs
