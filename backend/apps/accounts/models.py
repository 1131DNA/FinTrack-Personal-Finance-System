from django.db import models

from apps.users.models import User


class Account(models.Model):
    """资金账户。balance 由交易流水在事务内同步维护,初始为 initial_balance。"""

    TYPE_CASH = 'cash'
    TYPE_WECHAT = 'wechat'
    TYPE_ALIPAY = 'alipay'
    TYPE_BANK_CARD = 'bank_card'
    TYPE_OTHER = 'other'
    TYPE_CHOICES = [
        (TYPE_CASH, '现金'),
        (TYPE_WECHAT, '微信'),
        (TYPE_ALIPAY, '支付宝'),
        (TYPE_BANK_CARD, '银行卡'),
        (TYPE_OTHER, '其他'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='accounts', verbose_name='所属用户')
    name = models.CharField('账户名称', max_length=50)
    type = models.CharField('账户类型', max_length=20, choices=TYPE_CHOICES)
    initial_balance = models.DecimalField('初始余额', max_digits=12, decimal_places=2, default=0)
    balance = models.DecimalField('当前余额', max_digits=12, decimal_places=2, default=0)
    note = models.CharField('备注', max_length=200, blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'accounts'
        verbose_name = '账户'
        verbose_name_plural = verbose_name
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'name'], name='uniq_user_account_name'),
            models.CheckConstraint(condition=models.Q(initial_balance__gte=0), name='chk_account_initial_gte0'),
            models.CheckConstraint(condition=models.Q(balance__gte=0), name='chk_account_balance_gte0'),
        ]
        indexes = [
            models.Index(fields=['user'], name='idx_accounts_user'),
        ]

    def __str__(self):
        return self.name
