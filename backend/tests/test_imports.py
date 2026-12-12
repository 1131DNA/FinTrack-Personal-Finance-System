"""账单导入:CSV/Excel 解析、校验、重复检测、事务一致性的 API 测试。"""

import io
import json

import pytest
from apps.accounts.models import Account
from apps.imports.models import ImportBatch
from apps.transactions.models import Transaction


@pytest.fixture
def csv_file():
    """模拟微信支付账单格式(前 16 行为说明文字,数据区含收/支列)。"""
    content = (
        '微信支付账单明细,,,,,,,,\n'
        + '\n' * 14
        + '交易时间,交易类型,交易对方,商品,收/支,金额(元),支付方式,当前状态,备注\n'
        '2026-12-01 12:00:00,商户消费,某某餐厅,午餐,支出,25.50,零钱,支付成功,\n'
        '2026-12-02 12:00:00,商户消费,某某超市,购物,支出,99.00,零钱,支付成功,\n'
        '2026-12-03 12:00:00,转账,张三,兼职,收入,500.00,零钱,已收钱,\n'
    )
    f = io.BytesIO(content.encode('utf-8'))
    f.name = 'wechat_bill.csv'
    return f


@pytest.fixture
def invalid_csv_file():
    content = (
        '交易时间,收/支,金额(元),备注\n'
        'not-a-date,支出,abc,坏日期坏金额\n'
        '2026-12-02 12:00:00,支出,99.00,正常行\n'
    )
    f = io.BytesIO(content.encode('utf-8'))
    f.name = 'bad.csv'
    return f


@pytest.fixture
def excel_file():
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(['交易时间', '收/支', '金额(元)', '备注'])
    ws.append(['2026-12-01 12:00:00', '支出', '25.50', '午餐'])
    ws.append(['2026-12-02 12:00:00', '支出', '99.00', '超市购物'])
    f = io.BytesIO()
    wb.save(f)
    f.seek(0)
    f.name = 'bill.xlsx'
    return f


MAPPING = {'date': '交易时间', 'amount': '金额(元)', 'type': '收/支', 'note': '备注'}


@pytest.mark.django_db
class TestImportParse:
    def _post(self, client, accounts, categories, file_obj, **extra):
        payload = {'file': file_obj, 'account_id': accounts['a1'].id,
                   'default_category_id': categories['expense'].id}
        payload.update(extra)
        return client.post('/api/imports/parse/', payload, format='multipart')

    def test_parse_csv_with_template_detection(self, client, accounts, categories, csv_file):
        resp = self._post(client, accounts, categories, csv_file)
        assert resp.status_code == 200
        assert resp.data['need_mapping'] is False
        assert resp.data['detected_template'] == 'wechat'
        assert resp.data['total_rows'] == 3
        assert resp.data['valid_rows'] == 3
        # 收入行被正确识别为收入
        assert resp.data['rows'][2]['data']['type'] == 'income'

    def test_parse_excel(self, client, accounts, categories, excel_file):
        resp = self._post(client, accounts, categories, excel_file, mapping=json.dumps(MAPPING))
        assert resp.status_code == 200
        assert resp.data['total_rows'] == 2
        assert resp.data['valid_rows'] == 2

    def test_parse_invalid_rows_flagged(self, client, accounts, categories, invalid_csv_file):
        resp = self._post(client, accounts, categories, invalid_csv_file, mapping=json.dumps(MAPPING))
        assert resp.status_code == 200
        assert resp.data['total_rows'] == 2
        assert resp.data['valid_rows'] == 1
        assert resp.data['invalid_rows'] == 1

    def test_parse_requires_account(self, client, csv_file):
        resp = client.post('/api/imports/parse/', {'file': csv_file}, format='multipart')
        assert resp.status_code == 400

    def test_parse_without_mapping_returns_columns(self, client, accounts, categories, csv_file):
        resp = self._post(client, accounts, categories, csv_file, mapping=json.dumps(None))
        assert resp.status_code == 200
        assert 'columns' in resp.data  # 自动检测模板后仍可能成功,但列名始终返回


@pytest.mark.django_db
class TestImportConfirm:
    def _parse(self, client, accounts, categories, file_obj):
        return client.post(
            '/api/imports/parse/',
            {'file': file_obj, 'account_id': accounts['a1'].id,
             'default_category_id': categories['expense'].id},
            format='multipart',
        ).data

    def _confirm(self, client, accounts, rows, filename='wechat_bill.csv'):
        return client.post(
            '/api/imports/confirm/',
            {'rows': rows, 'account_id': accounts['a1'].id, 'filename': filename, 'file_type': 'csv'},
            format='json',
        )

    def test_confirm_imports_all_rows(self, client, accounts, categories, csv_file):
        parsed = self._parse(client, accounts, categories, csv_file)
        rows = [r for r in parsed['rows'] if r['valid']]
        resp = self._confirm(client, accounts, rows)
        assert resp.status_code == 200
        assert resp.data['success'] == 3
        assert resp.data['failed'] == 0
        # 交易已入库
        assert Transaction.objects.filter(user=accounts['a1'].user).count() == 3
        # 批次记录已保存
        batch = ImportBatch.objects.get(pk=resp.data['batch_id'])
        assert batch.total_rows == 3
        assert batch.success_rows == 3
        # 余额正确:1000 + 500(收入) - 25.50 - 99.00(支出)
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '1375.50'

    def test_duplicate_detection_skips(self, client, accounts, categories, csv_file):
        """同一文件导入两次:第二次全部识别为重复。"""
        parsed = self._parse(client, accounts, categories, csv_file)
        rows = [r for r in parsed['rows'] if r['valid']]
        first = self._confirm(client, accounts, rows)
        assert first.data['success'] == 3

        # 重新解析(BytesIO 需重置指针;此时库中已有相同记录,parse 阶段即标记重复)
        csv_file.seek(0)
        parsed2 = self._parse(client, accounts, categories, csv_file)
        assert parsed2['duplicate_rows'] == 3
        # 确认导入时重复行被跳过
        rows2 = [r for r in parsed2['rows'] if r['valid']]
        second = self._confirm(client, accounts, rows2)
        assert second.data['success'] == 0
        assert Transaction.objects.filter(user=accounts['a1'].user).count() == 3  # 没有翻倍

    def test_invalid_rows_not_imported(self, client, accounts, categories, invalid_csv_file):
        parsed = self._parse(client, accounts, categories, invalid_csv_file)
        rows = [r for r in parsed['rows'] if r['valid']]
        resp = self._confirm(client, accounts, rows)
        assert resp.data['success'] == 1
        assert resp.data['failed'] == 0
        assert Transaction.objects.filter(user=accounts['a1'].user).count() == 1

    def test_transaction_atomicity(self, client, accounts, categories, csv_file):
        """混入一行非法数据(金额为负)时,该行失败但不影响其他行;批次统计正确。"""
        parsed = self._parse(client, accounts, categories, csv_file)
        rows = [r for r in parsed['rows'] if r['valid']]
        rows[1]['data']['amount'] = '-99.00'  # 人为注入非法金额
        resp = self._confirm(client, accounts, rows)
        assert resp.status_code == 200
        assert resp.data['success'] == 2
        assert resp.data['failed'] == 1
        assert Transaction.objects.filter(user=accounts['a1'].user).count() == 2

    def test_batches_recorded(self, client, accounts, categories, csv_file):
        parsed = self._parse(client, accounts, categories, csv_file)
        rows = [r for r in parsed['rows'] if r['valid']]
        self._confirm(client, accounts, rows)
        resp = client.get('/api/imports/batches/')
        assert resp.data['count'] == 1
        batch = resp.data['results'][0]
        assert batch['filename'] == 'wechat_bill.csv'
        assert batch['file_type'] == 'csv'
