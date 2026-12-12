from django.db import models

from apps.categories.models import Category
from apps.users.models import User


class Budget(models.Model):
    """月度预算。每用户每月一份(唯一约束),含总预算与分类明细。"""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets', verbose_name='所属用户')
    month = models.CharField('月份', max_length=7, help_text='格式 YYYY-MM')
    total_amount = models.DecimalField('月度总预算', max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'budgets'
        verbose_name = '预算'
        verbose_name_plural = verbose_name
        ordering = ['-month']
        constraints = [
            models.UniqueConstraint(fields=['user', 'month'], name='uniq_user_month'),
            models.CheckConstraint(condition=models.Q(total_amount__gte=0), name='chk_budget_total_gte0'),
        ]
        indexes = [
            models.Index(fields=['user'], name='idx_budgets_user'),
        ]

    def __str__(self):
        return f'{self.month} 预算'


class BudgetDetail(models.Model):
    """分类预算明细。同一预算内每分类至多一条。"""

    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name='details', verbose_name='所属预算')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='budget_details', verbose_name='分类')
    amount = models.DecimalField('预算金额', max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'budget_details'
        verbose_name = '分类预算明细'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['budget', 'category'], name='uniq_budget_category'),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='chk_budget_detail_gt0'),
        ]

    def __str__(self):
        return f'{self.category.name}: {self.amount}'
