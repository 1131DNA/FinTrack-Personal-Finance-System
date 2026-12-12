from django.db import models

from apps.users.models import User


class Category(models.Model):
    """收支分类。默认分类在注册时复制到用户空间(is_default=True,不可删除)。"""

    KIND_INCOME = 'income'
    KIND_EXPENSE = 'expense'
    KIND_CHOICES = [(KIND_INCOME, '收入'), (KIND_EXPENSE, '支出')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories', verbose_name='所属用户')
    name = models.CharField('分类名称', max_length=50)
    kind = models.CharField('收支方向', max_length=10, choices=KIND_CHOICES)
    icon = models.CharField('图标', max_length=50, blank=True, default='')
    is_default = models.BooleanField('系统默认', default=False)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'categories'
        verbose_name = '分类'
        verbose_name_plural = verbose_name
        ordering = ['kind', 'id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'kind', 'name'], name='uniq_user_kind_name'),
            models.CheckConstraint(condition=~models.Q(name=''), name='chk_category_name_not_empty'),
        ]
        indexes = [
            models.Index(fields=['user'], name='idx_categories_user'),
        ]

    def __str__(self):
        return f'{self.name}({self.get_kind_display()})'


# 注册时为用户生成的默认分类
DEFAULT_CATEGORIES = {
    Category.KIND_INCOME: [
        ('生活费', 'Food'),
        ('奖学金', 'Medal'),
        ('兼职收入', 'Suitcase'),
        ('其他收入', 'MoreFilled'),
    ],
    Category.KIND_EXPENSE: [
        ('餐饮', 'Food'),
        ('交通', 'Van'),
        ('学习', 'Reading'),
        ('购物', 'ShoppingBag'),
        ('娱乐', 'Film'),
        ('住宿', 'House'),
        ('医疗', 'FirstAidKit'),
        ('其他支出', 'MoreFilled'),
    ],
}
