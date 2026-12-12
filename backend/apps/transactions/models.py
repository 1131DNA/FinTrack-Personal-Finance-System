from django.db import models

from apps.accounts.models import Account
from apps.categories.models import Category
from apps.users.models import User


class Transaction(models.Model):
    """收支交易。转账(transfer)不产生收支:仅影响两个账户余额。

    balance 维护规则(事务内):
    - income:   account.balance += amount
    - expense:  account.balance -= amount
    - transfer: account.balance -= amount;transfer_to_account.balance += amount
    """

    TYPE_INCOME = 'income'
    TYPE_EXPENSE = 'expense'
    TYPE_TRANSFER = 'transfer'
    TYPE_CHOICES = [
        (TYPE_INCOME, '收入'),
        (TYPE_EXPENSE, '支出'),
        (TYPE_TRANSFER, '转账'),
    ]

    SOURCE_MANUAL = 'manual'
    SOURCE_IMPORT = 'import'
    SOURCE_CHOICES = [(SOURCE_MANUAL, '手动'), (SOURCE_IMPORT, '导入')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions', verbose_name='所属用户')
    account = models.ForeignKey(
        Account, on_delete=models.CASCADE, related_name='transactions', verbose_name='账户(转账时为转出账户)'
    )
    transfer_to_account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name='transfer_in_transactions',
        null=True,
        blank=True,
        verbose_name='转入账户(仅转账)',
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='transactions', null=True, blank=True, verbose_name='分类'
    )
    type = models.CharField('交易类型', max_length=10, choices=TYPE_CHOICES)
    amount = models.DecimalField('金额', max_digits=12, decimal_places=2)
    transacted_at = models.DateTimeField('交易时间')
    note = models.CharField('备注', max_length=200, blank=True, default='')
    source = models.CharField('来源', max_length=20, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)
    import_batch = models.ForeignKey(
        'imports.ImportBatch',
        on_delete=models.SET_NULL,
        related_name='transactions',
        null=True,
        blank=True,
        verbose_name='导入批次',
    )
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'finance_transactions'
        verbose_name = '交易'
        verbose_name_plural = verbose_name
        ordering = ['-transacted_at', '-id']
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='chk_tx_amount_gt0'),
            # 类型与字段一致性:转账必有转入账户且无分类;收支必有分类且无转入账户
            models.CheckConstraint(
                condition=(
                    models.Q(type='transfer', transfer_to_account__isnull=False, category__isnull=True)
                    | models.Q(type__in=['income', 'expense'], transfer_to_account__isnull=True, category__isnull=False)
                ),
                name='chk_tx_type_fields_consistency',
            ),
        ]
        indexes = [
            models.Index(fields=['user', '-transacted_at'], name='idx_tx_user_time'),
            models.Index(fields=['user', 'type'], name='idx_tx_user_type'),
            models.Index(fields=['user', 'category'], name='idx_tx_user_cat'),
            models.Index(fields=['account'], name='idx_tx_account'),
            models.Index(fields=['transfer_to_account'], name='idx_tx_transfer_to'),
            models.Index(fields=['import_batch'], name='idx_tx_batch'),
        ]

    def __str__(self):
        return f'{self.get_type_display()} {self.amount}'

    def apply_balance_change(self, sign):
        """sign=+1 应用本交易对余额的影响;sign=-1 回滚。"""
        if self.type == self.TYPE_INCOME:
            self.account.balance += sign * self.amount
            self.account.save(update_fields=['balance'])
        elif self.type == self.TYPE_EXPENSE:
            self.account.balance -= sign * self.amount
            self.account.save(update_fields=['balance'])
        else:  # transfer
            self.account.balance -= sign * self.amount
            self.account.save(update_fields=['balance'])
            self.transfer_to_account.balance += sign * self.amount
            self.transfer_to_account.save(update_fields=['balance'])
