from django.db.models import Count, OuterRef, Subquery
from django.db.models.functions import Coalesce
from rest_framework import mixins, serializers, viewsets
from rest_framework.response import Response

from apps.categories.models import Category
from apps.categories.serializers import CategorySerializer


class CategoryViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """分类管理:仅当前用户;系统默认分类(is_default)不可删除;被交易引用的分类不可删除(PROTECT)。"""

    serializer_class = CategorySerializer
    pagination_class = None  # 分类数量少,返回完整列表供前端下拉选择

    def get_queryset(self):
        # 统计每个分类的交易数(只统计本人收支)
        from apps.transactions.models import Transaction

        count_subquery = (
            Transaction.objects.filter(category=OuterRef('pk'), user=self.request.user)
            .values('category')
            .annotate(c=Count('id'))
            .values('c')
        )
        return (
            Category.objects.filter(user=self.request.user)
            .annotate(transaction_count=Coalesce(Subquery(count_subquery), 0))
            .order_by('kind', 'id')
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.is_default:
            raise serializers.ValidationError('系统默认分类不可删除')
        return super().destroy(request, *args, **kwargs)
