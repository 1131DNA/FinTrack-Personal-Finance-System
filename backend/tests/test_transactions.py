"""交易 CRUD、余额同步、转账逻辑、约束与事务的 API 测试。"""

import pytest
from apps.accounts.models import Account
from apps.transactions.models import Transaction


@pytest.mark.django_db
class TestTransactionCreate:
    def test_income_updates_balance(self, client, accounts, categories, now):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['income'].id, 'type': 'income',
             'amount': '500.00', 'transacted_at': now.isoformat(), 'note': '生活费'},
            format='json',
        )
        assert resp.status_code == 201
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '1500.00'

    def test_expense_updates_balance(self, client, accounts, categories, now):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': '120.50', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 201
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '879.50'

    def test_insufficient_balance_rejected(self, client, accounts, categories, now):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': '999999.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 400
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '1000.00'  # 余额未变

    def test_negative_amount_rejected(self, client, accounts, categories, now):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': '-10.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 400

    def test_zero_amount_rejected(self, client, accounts, categories, now):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': '0', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 400

    def test_category_kind_mismatch_rejected(self, client, accounts, categories, now):
        """收入交易配支出分类 → 拒绝。"""
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'income',
             'amount': '100.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 400

    def test_other_users_account_rejected(self, client, categories, other_user, now):
        """用他人账户记账 → 拒绝(防越权)。"""
        other_acc = Account.objects.create(user=other_user, name='别人的卡', type='cash', initial_balance=0, balance=0)
        resp = client.post(
            '/api/transactions/',
            {'account': other_acc.id, 'category': categories['income'].id, 'type': 'income',
             'amount': '100.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 400

    def test_db_check_constraint_blocks_invalid_type(self, client, accounts, categories, now):
        """绕过 API 直接写库:CHECK 约束拒绝非法类型(长度 ≤10 避免 varchar 先拦截)。"""
        from django.db import IntegrityError

        with pytest.raises(IntegrityError):
            Transaction.objects.create(
                user=accounts['a1'].user, account=accounts['a1'], category=categories['income'],
                type='bad_type', amount=100, transacted_at=now,
            )


@pytest.mark.django_db
class TestTransfer:
    def make_transfer(self, client, accounts, now, amount='300.00', **extra):
        return client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'transfer_to_account': accounts['a2'].id, 'type': 'transfer',
             'amount': amount, 'transacted_at': now.isoformat(), **extra},
            format='json',
        )

    def test_transfer_moves_balance(self, client, accounts, now):
        resp = self.make_transfer(client, accounts, now)
        assert resp.status_code == 201
        accounts['a1'].refresh_from_db()
        accounts['a2'].refresh_from_db()
        assert str(accounts['a1'].balance) == '700.00'
        assert str(accounts['a2'].balance) == '2300.00'

    def test_transfer_same_account_rejected(self, client, accounts, now):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'transfer_to_account': accounts['a1'].id, 'type': 'transfer',
             'amount': '100.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 400

    def test_transfer_insufficient_balance(self, client, accounts, now):
        resp = self.make_transfer(client, accounts, now, amount='5000.00')
        assert resp.status_code == 400

    def test_transfer_not_counted_in_stats(self, client, accounts, now):
        self.make_transfer(client, accounts, now)
        resp = client.get('/api/analytics/dashboard/')
        assert resp.data['month_income'] == '0.00'
        assert resp.data['month_expense'] == '0.00'
        assert resp.data['total_assets'] == '3000.00'

    def test_delete_transfer_restores_balance(self, client, accounts, now):
        data = self.make_transfer(client, accounts, now).data
        resp = client.delete(f"/api/transactions/{data['id']}/")
        assert resp.status_code == 204
        accounts['a1'].refresh_from_db()
        accounts['a2'].refresh_from_db()
        assert str(accounts['a1'].balance) == '1000.00'
        assert str(accounts['a2'].balance) == '2000.00'


@pytest.mark.django_db
class TestTransactionUpdateDelete:
    def _create_expense(self, client, accounts, categories, now, amount='100.00'):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': amount, 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 201
        return resp.data

    def test_update_amount_rebalances(self, client, accounts, categories, now):
        data = self._create_expense(client, accounts, categories, now, '100.00')
        resp = client.patch(f"/api/transactions/{data['id']}/", {'amount': '250.00'}, format='json')
        assert resp.status_code == 200
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '750.00'  # 1000 - 250

    def test_delete_expense_restores_balance(self, client, accounts, categories, now):
        data = self._create_expense(client, accounts, categories, now, '100.00')
        resp = client.delete(f"/api/transactions/{data['id']}/")
        assert resp.status_code == 204
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '1000.00'

    def test_update_type_transfer_to_expense(self, client, accounts, categories, now):
        """转账改支出:转入账户余额回退,转出账户按支出扣减。"""
        t = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'transfer_to_account': accounts['a2'].id, 'type': 'transfer',
             'amount': '300.00', 'transacted_at': now.isoformat()},
            format='json',
        ).data
        resp = client.patch(
            f"/api/transactions/{t['id']}/",
            {'type': 'expense', 'category': categories['expense'].id, 'transfer_to_account': None},
            format='json',
        )
        assert resp.status_code == 200
        accounts['a1'].refresh_from_db()
        accounts['a2'].refresh_from_db()
        assert str(accounts['a1'].balance) == '700.00'
        assert str(accounts['a2'].balance) == '2000.00'

    def test_filter_and_search(self, client, accounts, categories, now, later):
        self._create_expense(client, accounts, categories, now, '100.00')
        self._create_expense(client, accounts, categories, later, '50.00')
        # 关键词搜索
        resp = client.get('/api/transactions/', {'search': '不存在关键词xyz'})
        assert resp.data['count'] == 0
        # 金额筛选
        resp = client.get('/api/transactions/', {'amount_min': '60'})
        assert resp.data['count'] == 1
        # 类型筛选
        resp = client.get('/api/transactions/', {'type': 'expense'})
        assert resp.data['count'] == 2


@pytest.mark.django_db
class TestBalanceConsistency:
    def test_check_balance_no_drift(self, client, accounts, categories, now):
        client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['income'].id, 'type': 'income',
             'amount': '100.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        resp = client.get('/api/accounts/check-balance/')
        assert resp.data['drift_count'] == 0

    def test_check_balance_detects_drift(self, client, accounts, categories, now):
        client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['income'].id, 'type': 'income',
             'amount': '100.00', 'transacted_at': now.isoformat()},
            format='json',
        )
        # 人为制造漂移:直接改库
        accounts['a1'].balance += 5
        accounts['a1'].save(update_fields=['balance'])
        resp = client.get('/api/accounts/check-balance/')
        assert resp.data['drift_count'] == 1
        # 一键重算修复
        resp = client.post('/api/accounts/recalculate/')
        assert resp.status_code == 200
        accounts['a1'].refresh_from_db()
        assert str(accounts['a1'].balance) == '1100.00'
