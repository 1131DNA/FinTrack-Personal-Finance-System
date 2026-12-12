from django.db import models

from apps.users.models import User


class ImportBatch(models.Model):
    """账单导入批次:审计每次批量导入的结果。"""

    FILE_CSV = 'csv'
    FILE_EXCEL = 'excel'
    FILE_CHOICES = [(FILE_CSV, 'CSV'), (FILE_EXCEL, 'Excel')]

    STATUS_DONE = 'done'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [(STATUS_DONE, '成功'), (STATUS_FAILED, '失败')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='import_batches', verbose_name='所属用户')
    filename = models.CharField('文件名', max_length=200)
    file_type = models.CharField('文件类型', max_length=10, choices=FILE_CHOICES)
    total_rows = models.IntegerField('总行数', default=0)
    success_rows = models.IntegerField('成功行数', default=0)
    failed_rows = models.IntegerField('失败行数', default=0)
    duplicate_rows = models.IntegerField('重复行数', default=0)
    error_detail = models.TextField('错误明细', blank=True, default='[]')
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default=STATUS_DONE)
    created_at = models.DateTimeField('导入时间', auto_now_add=True)

    class Meta:
        db_table = 'import_batches'
        verbose_name = '导入批次'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at'], name='idx_batches_user'),
        ]

    def __str__(self):
        return f'{self.filename} ({self.created_at:%Y-%m-%d %H:%M})'
