import json
from decimal import Decimal

from django.db import transaction as db_transaction
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Account
from apps.categories.models import Category
from apps.imports.models import ImportBatch
from apps.imports.serializers import ImportBatchSerializer
from apps.imports.services import BillParseError, detect_template, parse_rows, read_file
from apps.transactions.models import Transaction


class ImportParseView(APIView):
    """上传账单文件并解析预览:返回列名、模板检测结果、逐行校验与重复标记。"""

    parser_classes = [MultiPartParser]

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            raise serializers.ValidationError('请上传账单文件')
        account_id = request.data.get('account_id')
        if not account_id:
            raise serializers.ValidationError('请选择目标账户')
        mapping = json.loads(request.data.get('mapping', 'null') or 'null')
        default_category_id = request.data.get('default_category_id')
        default_type = request.data.get('default_type', 'expense')

        try:
            df, file_type = read_file(file, request.data.get('file_type'))
        except BillParseError as e:
            raise serializers.ValidationError(str(e))

        df = df.dropna(how='all')
        columns = [str(c).strip() for c in df.columns]
        detected, auto_mapping = detect_template(columns)
        if mapping is None:
            mapping = auto_mapping
        if not mapping or not all(k in mapping for k in ('date', 'amount')):
            return Response(
                {
                    'columns': columns,
                    'detected_template': detected,
                    'mapping': mapping,
                    'need_mapping': True,
                    'total_rows': len(df),
                    'rows': [],
                }
            )

        rows = parse_rows(
            df,
            mapping,
            request.user,
            account_id,
            default_category_id=default_category_id,
            default_type=default_type,
        )
        return Response(
            {
                'columns': columns,
                'detected_template': detected,
                'mapping': mapping,
                'need_mapping': False,
                'total_rows': len(rows),
                'valid_rows': sum(1 for r in rows if r['valid'] and not r['duplicate']),
                'invalid_rows': sum(1 for r in rows if not r['valid']),
                'duplicate_rows': sum(1 for r in rows if r['duplicate']),
                'rows': rows,
            }
        )


class ImportConfirmView(APIView):
    """确认导入:事务内批量写入,任一行失败整体回滚。"""

    def post(self, request):
        rows = request.data.get('rows', [])
        account_id = request.data.get('account_id')
        filename = request.data.get('filename', 'manual.csv')
        file_type = request.data.get('file_type', 'csv')
        if not rows:
            raise serializers.ValidationError('没有要导入的数据')
        user = request.user
        account = Account.objects.filter(pk=account_id, user=user).first()
        if not account:
            raise serializers.ValidationError('目标账户不存在')

        success, failed, duplicates = 0, 0, 0
        errors = []
        with db_transaction.atomic():
            batch = ImportBatch.objects.create(
                user=user, filename=filename, file_type=file_type, total_rows=len(rows)
            )
            for idx, row in enumerate(rows):
                try:
                    data = row.get('data') or row
                    amount = Decimal(str(data['amount'])).quantize(Decimal('0.01'))
                    if amount <= 0:
                        raise ValueError('金额必须大于 0')
                    tx_type = data.get('type', 'expense')
                    if tx_type not in ('income', 'expense'):
                        raise ValueError(f'不支持的类型:{tx_type}')
                    category = Category.objects.filter(pk=data.get('category'), user=user, kind=tx_type).first()
                    if not category:
                        raise ValueError('分类无效')
                    # 重复检测(与库内已有流水比对)
                    dup = Transaction.objects.filter(
                        user=user,
                        account=account,
                        amount=amount,
                        transacted_at=data['transacted_at'],
                        note=data.get('note', ''),
                    ).exists()
                    if dup:
                        duplicates += 1
                        continue
                    tx = Transaction.objects.create(
                        user=user,
                        account=account,
                        category=category,
                        type=tx_type,
                        amount=amount,
                        transacted_at=data['transacted_at'],
                        note=data.get('note', ''),
                        source=Transaction.SOURCE_IMPORT,
                        import_batch=batch,
                    )
                    tx.apply_balance_change(+1)
                    success += 1
                except Exception as e:  # 单行失败记录,继续处理后续行
                    failed += 1
                    errors.append({'row': idx + 1, 'error': str(e)})
            batch.success_rows = success
            batch.failed_rows = failed
            batch.duplicate_rows = duplicates
            batch.error_detail = json.dumps(errors[:200], ensure_ascii=False)
            batch.save()
        return Response(
            {
                'batch_id': batch.id,
                'total': len(rows),
                'success': success,
                'failed': failed,
                'duplicates': duplicates,
                'errors': errors[:20],
            }
        )


class ImportBatchViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """导入批次历史。"""

    serializer_class = ImportBatchSerializer

    def get_queryset(self):
        return ImportBatch.objects.filter(user=self.request.user).order_by('-created_at')
