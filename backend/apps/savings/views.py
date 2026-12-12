from django.db import transaction as db_transaction
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.savings.models import SavingsGoal, SavingsRecord
from apps.savings.serializers import SavingsGoalSerializer, SavingsRecordSerializer


class SavingsGoalViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = SavingsGoalSerializer
    pagination_class = None  # 储蓄目标数量少,返回完整列表

    def get_queryset(self):
        return SavingsGoal.objects.filter(user=self.request.user).prefetch_related('records').order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'], url_path='records')
    def add_record(self, request, pk=None):
        """新增储蓄记录,事务内累加已储蓄金额并自动完成目标。"""
        goal = self.get_object()
        serializer = SavingsRecordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data['amount']
        if goal.status != SavingsGoal.STATUS_ACTIVE:
            raise serializers.ValidationError('该目标已结束,不能再添加记录')
        with db_transaction.atomic():
            goal = SavingsGoal.objects.select_for_update().get(pk=goal.pk)
            if goal.saved_amount + amount > goal.target_amount:
                raise serializers.ValidationError('超出目标金额,请检查储蓄金额')
            record = serializer.save(goal=goal)
            goal.saved_amount += amount
            if goal.saved_amount >= goal.target_amount:
                goal.status = SavingsGoal.STATUS_COMPLETED
            goal.save(update_fields=['saved_amount', 'status'])
        return Response(SavingsRecordSerializer(record).data)

    @action(detail=True, methods=['post'], url_path='records-delete')
    def delete_record(self, request, pk=None):
        """删除储蓄记录,回退已储蓄金额。"""
        goal = self.get_object()
        record_id = request.data.get('record_id')
        if not record_id:
            raise serializers.ValidationError('缺少 record_id')
        with db_transaction.atomic():
            goal = SavingsGoal.objects.select_for_update().get(pk=goal.pk)
            record = goal.records.filter(pk=record_id).first()
            if not record:
                raise serializers.ValidationError('储蓄记录不存在')
            goal.saved_amount -= record.amount
            if goal.status == SavingsGoal.STATUS_COMPLETED and goal.saved_amount < goal.target_amount:
                goal.status = SavingsGoal.STATUS_ACTIVE
            goal.save(update_fields=['saved_amount', 'status'])
            record.delete()
        return Response({'message': '记录已删除'})
