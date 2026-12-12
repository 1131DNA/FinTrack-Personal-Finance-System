from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """扩展用户:昵称与头像。密码由 Django 内置 PBKDF2 哈希存储。"""

    nickname = models.CharField('昵称', max_length=50, blank=True, default='')
    avatar = models.CharField('头像', max_length=200, blank=True, default='')

    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.nickname or self.username
