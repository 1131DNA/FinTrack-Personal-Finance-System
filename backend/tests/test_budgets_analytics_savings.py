"""预算计算、消费统计、储蓄目标、账户管理与数据隔离的 API 测试。"""

import pytest
from apps.accounts.models import Account


@pytest.mark.django_db
class TestBudgets:
    def _create_expense(self, client, accounts, categories, now, amount='200.00'):
        resp = client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': amount, 'transacted_at': now.isoformat()},
            format='json',
        )
        assert resp.status_code == 201
        return resp.data

    def test_budget_progress(self, client, accounts, categories, now):
        month = now.strftime('%Y-%m')
        resp = client.post(
            '/api/budgets/',
            {'month': month, 'total_amount': '800.00',
             'details': [{'category': categories['expense'].id, 'amount': '500.00'}]},
            format='json',
        )
        assert resp.status_code == 201
        budget_id = resp.data['id']
        self._create_expense(client, accounts, categories, now, '200.00')
        resp = client.get(f'/api/budgets/{budget_id}/progress/')
        assert resp.data['total_budget'] == '800.00'
        assert resp.data['total_spent'] == '200.00'
        assert resp.data['total_remaining'] == '600.00'
        assert resp.data['total_over'] is False
        assert resp.data['details'][0]['spent'] == '200.00'
        assert resp.data['details'][0]['over'] is False

    def test_budget_over_alert(self, client, accounts, categories, now):
        month = now.strftime('%Y-%m')
        resp = client.post(
            '/api/budgets/',
            {'month': month, 'total_amount': '100.00',
             'details': [{'category': categories['expense'].id, 'amount': '50.00'}]},
            format='json',
        )
        budget_id = resp.data['id']
        self._create_expense(client, accounts, categories, now, '200.00')
        resp = client.get(f'/api/budgets/{budget_id}/progress/')
        assert resp.data['total_over'] is True
        assert resp.data['details'][0]['over'] is True
        assert resp.data['over_count'] == 1

    def test_duplicate_month_rejected(self, client, now):
        month = now.strftime('%Y-%m')
        client.post('/api/budgets/', {'month': month, 'total_amount': '100.00', 'details': []}, format='json')
        resp = client.post('/api/budgets/', {'month': month, 'total_amount': '200.00', 'details': []}, format='json')
        assert resp.status_code == 400

    def test_budget_only_expense_categories(self, client, categories, now):
        month = now.strftime('%Y-%m')
        resp = client.post(
            '/api/budgets/',
            {'month': month, 'total_amount': '100.00',
             'details': [{'category': categories['income'].id, 'amount': '50.00'}]},
            format='json',
        )
        assert resp.status_code == 400

    def test_invalid_month_format(self, client):
        resp = client.post('/api/budgets/', {'month': '2026/12', 'total_amount': '100.00', 'details': []}, format='json')
        assert resp.status_code == 400


@pytest.mark.django_db
class TestAnalytics:
    def _seed(self, client, accounts, categories, now):
        """收入 500 + 支出 200,验证统计。"""
        client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['income'].id, 'type': 'income',
             'amount': '500.00', 'transacted_at': now.isoformat(), 'note': '生活费'},
            format='json',
        )
        client.post(
            '/api/transactions/',
            {'account': accounts['a1'].id, 'category': categories['expense'].id, 'type': 'expense',
             'amount': '200.00', 'transacted_at': now.isoformat(), 'note': '餐饮'},
            format='json',
        )

    def test_dashboard(self, client, accounts, categories, now):
        self._seed(client, accounts, categories, now)
        resp = client.get('/api/analytics/dashboard/')
        assert resp.data['total_assets'] == '3300.00'
        assert resp.data['month_income'] == '500.00'
        assert resp.data['month_expense'] == '200.00'
        assert resp.data['month_balance'] == '300.00'
        assert len(resp.data['recent_transactions']) == 2

    def test_trend(self, client, accounts, categories, now):
        self._seed(client, accounts, categories, now)
        resp = client.get('/api/analytics/trend/?months=3')
        assert len(resp.data['months']) == 3
        current = resp.data['months'][-1]
        assert current['income'] == '500.00'
        assert current['expense'] == '200.00'

    def test_category_pie(self, client, accounts, categories, now):
        self._seed(client, accounts, categories, now)
        resp = client.get('/api/analytics/category-pie/')
        assert len(resp.data['data']) == 1
        assert resp.data['data'][0]['name'] == categories['expense'].name
        assert resp.data['data'][0]['value'] == '200.00'

    def test_account_distribution(self, client, accounts):
        resp = client.get('/api/analytics/account-distribution/')
        names = {d['name'] for d in resp.data['data']}
        assert names == {'微信', '银行卡'}

    def test_monthly_compare_and_ranking(self, client, accounts, categories, now):
        self._seed(client, accounts, categories, now)
        resp = client.get('/api/analytics/monthly-compare/?months=3')
        assert resp.data['data'][-1]['total'] == '200.00'
        resp = client.get('/api/analytics/category-ranking/')
        assert resp.data['data'][0]['total'] == '200.00'

    def test_balance_trend(self, client, accounts, categories, now):
        self._seed(client, accounts, categories, now)
        resp = client.get('/api/analytics/balance-trend/?months=3')
        assert resp.data['data'][-1]['balance'] == '300.00'


@pytest.mark.django_db
class TestSavings:
    def test_goal_lifecycle(self, client, now):
        resp = client.post(
            '/api/savings/',
            {'name': '旅行基金', 'target_amount': '2000.00', 'target_date': '2027-06-30'},
            format='json',
        )
        assert resp.status_code == 201
        goal_id = resp.data['id']
        resp = client.post(
            f'/api/savings/{goal_id}/records/',
            {'amount': '500.00', 'saved_at': now.isoformat(), 'note': '第一笔'},
            format='json',
        )
        assert resp.status_code == 200
        resp = client.get(f'/api/savings/{goal_id}/')
        assert resp.data['saved_amount'] == '500.00'
        assert abs(resp.data['progress'] - 0.25) < 0.001

    def test_over_target_rejected(self, client, now):
        goal_id = client.post(
            '/api/savings/', {'name': 'G', 'target_amount': '100.00'}, format='json'
        ).data['id']
        resp = client.post(
            f'/api/savings/{goal_id}/records/', {'amount': '200.00', 'saved_at': now.isoformat()}, format='json'
        )
        assert resp.status_code == 400

    def test_completed_when_target_reached(self, client, now):
        goal_id = client.post(
            '/api/savings/', {'name': 'G', 'target_amount': '100.00'}, format='json'
        ).data['id']
        resp = client.post(
            f'/api/savings/{goal_id}/records/', {'amount': '100.00', 'saved_at': now.isoformat()}, format='json'
        )
        assert resp.status_code == 200
        resp = client.get(f'/api/savings/{goal_id}/')
        assert resp.data['status'] == 'completed'
        assert abs(resp.data['progress'] - 1.0) < 0.001

    def test_delete_record_rolls_back(self, client, now):
        goal_id = client.post(
            '/api/savings/', {'name': 'G', 'target_amount': '500.00'}, format='json'
        ).data['id']
        resp = client.post(
            f'/api/savings/{goal_id}/records/', {'amount': '300.00', 'saved_at': now.isoformat()}, format='json'
        )
        record_id = resp.data['id']
        resp = client.post(
            f'/api/savings/{goal_id}/records-delete/', {'record_id': record_id}, format='json'
        )
        assert resp.status_code == 200
        resp = client.get(f'/api/savings/{goal_id}/')
        assert resp.data['saved_amount'] == '0.00'


@pytest.mark.django_db
class TestAccounts:
    def test_account_crud(self, client):
        resp = client.post(
            '/api/accounts/', {'name': '现金', 'type': 'cash', 'initial_balance': '100.00'}, format='json'
        )
        assert resp.status_code == 201
        assert resp.data['balance'] == '100.00'
        acc_id = resp.data['id']
        resp = client.patch(f'/api/accounts/{acc_id}/', {'note': '备用'}, format='json')
        assert resp.status_code == 200
        resp = client.get(f'/api/accounts/{acc_id}/')
        assert resp.data['note'] == '备用'
        resp = client.delete(f'/api/accounts/{acc_id}/')
        assert resp.status_code == 204

    def test_negative_initial_rejected(self, client):
        resp = client.post(
            '/api/accounts/', {'name': '现金', 'type': 'cash', 'initial_balance': '-1.00'}, format='json'
        )
        assert resp.status_code == 400

    def test_duplicate_name_rejected(self, client):
        client.post('/api/accounts/', {'name': '现金', 'type': 'cash', 'initial_balance': '0'}, format='json')
        resp = client.post('/api/accounts/', {'name': '现金', 'type': 'wechat', 'initial_balance': '0'}, format='json')
        assert resp.status_code == 400


@pytest.mark.django_db
class TestIsolation:
    def test_user_cannot_see_others_accounts(self, client, other_user):
        Account.objects.create(user=other_user, name='别人的卡', type='cash', initial_balance=0, balance=0)
        resp = client.get('/api/accounts/')
        assert len(resp.data) == 0

    def test_user_cannot_access_others_account_detail(self, client, other_user):
        acc = Account.objects.create(user=other_user, name='别人的卡', type='cash', initial_balance=0, balance=0)
        assert client.get(f'/api/accounts/{acc.id}/').status_code == 404

    def test_user_cannot_delete_others_account(self, client, other_user):
        acc = Account.objects.create(user=other_user, name='别人的卡', type='cash', initial_balance=0, balance=0)
        assert client.delete(f'/api/accounts/{acc.id}/').status_code == 404

    def test_categories_isolated(self, client, other_user):
        from apps.categories.models import DEFAULT_CATEGORIES, Category

        for kind, items in DEFAULT_CATEGORIES.items():
            for name, icon in items:
                Category.objects.create(user=other_user, name=name, kind=kind, icon=icon)
        resp = client.get('/api/categories/')
        assert len(resp.data) == 0  # 用户自己的分类(测试夹具未生成默认分类)

    def test_transactions_isolated(self, client, accounts, categories, other_user, now):
        other_acc = Account.objects.create(user=other_user, name='别人的卡', type='cash', initial_balance=0, balance=0)
        from apps.transactions.models import Transaction

        Transaction.objects.create(
            user=other_user, account=other_acc, category=None, type='transfer',
            transfer_to_account=other_acc, amount=10, transacted_at=now,
        )
        resp = client.get('/api/transactions/')
        assert resp.data['count'] == 0
