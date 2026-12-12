from django.db import models

from apps.users.models import User


class SavingsGoal(models.Model):
    """储蓄目标。saved_amount 由储蓄记录在事务内累加维护。"""

    STATUS_ACTIVE = 'active'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, '进行中'),
        (STATUS_COMPLETED, '已完成'),
        (STATUS_CANCELLED, '已取消'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='savings_goals', verbose_name='所属用户')
    name = models.CharField('目标名称', max_length=50)
    target_amount = models.DecimalField('目标金额', max_digits=12, decimal_places=2)
    saved_amount = models.DecimalField('已储蓄金额', max_digits=12, decimal_places=2, default=0)
    target_date = models.DateField('目标日期', null=True, blank=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'savings_goals'
        verbose_name = '储蓄目标'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(target_amount__gt=0), name='chk_goal_target_gt0'),
            models.CheckConstraint(condition=models.Q(saved_amount__gte=0), name='chk_goal_saved_gte0'),
            models.CheckConstraint(condition=models.Q(saved_amount__lte=models.F('target_amount')), name='chk_goal_saved_lte_target'),
        ]
        indexes = [
            models.Index(fields=['user'], name='idx_goals_user'),
        ]

    @property
    def progress(self):
        return float(self.saved_amount / self.target_amount) if self.target_amount else 0

    def __str__(self):
        return self.name


class SavingsRecord(models.Model):
    """储蓄进度记录。新增时累加 goal.saved_amount(事务内)。"""

    goal = models.ForeignKey(SavingsGoal, on_delete=models.CASCADE, related_name='records', verbose_name='所属目标')
    amount = models.DecimalField('本次储蓄金额', max_digits=12, decimal_places=2)
    saved_at = models.DateTimeField('储蓄时间')
    note = models.CharField('备注', max_length=200, blank=True, default='')

    class Meta:
        db_table = 'savings_records'
        verbose_name = '储蓄记录'
        verbose_name_plural = verbose_name
        ordering = ['-saved_at']
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='chk_srecord_gt0'),
        ]
        indexes = [
            models.Index(fields=['goal', '-saved_at'], name='idx_srecords_goal'),
        ]

    def __str__(self):
        return f'{self.goal.name} +{self.amount}'
