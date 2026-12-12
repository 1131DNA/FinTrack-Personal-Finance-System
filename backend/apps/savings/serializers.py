from rest_framework import serializers

from apps.savings.models import SavingsGoal, SavingsRecord


class SavingsRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavingsRecord
        fields = ['id', 'amount', 'saved_at', 'note']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('储蓄金额必须大于 0')
        return value


class SavingsGoalSerializer(serializers.ModelSerializer):
    records = SavingsRecordSerializer(many=True, read_only=True)
    progress = serializers.SerializerMethodField()

    class Meta:
        model = SavingsGoal
        fields = [
            'id',
            'name',
            'target_amount',
            'saved_amount',
            'target_date',
            'status',
            'progress',
            'records',
            'created_at',
        ]
        read_only_fields = ['id', 'saved_amount', 'progress', 'created_at']

    def get_progress(self, obj):
        return obj.progress

    def validate_target_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError('目标金额必须大于 0')
        return value

    def validate(self, attrs):
        status_value = attrs.get('status', getattr(self.instance, 'status', None))
        target_amount = attrs.get('target_amount', getattr(self.instance, 'target_amount', None))
        saved_amount = getattr(self.instance, 'saved_amount', 0)
        if status_value == SavingsGoal.STATUS_CANCELLED and saved_amount > 0:
            raise serializers.ValidationError('已储蓄的目标不能取消,请先删除储蓄记录')
        if target_amount and saved_amount > target_amount:
            raise serializers.ValidationError('已储蓄金额不能超过目标金额')
        return attrs
