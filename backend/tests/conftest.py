"""pytest 共享夹具:测试用户、账户、分类、认证客户端。"""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Account
from apps.categories.models import Category
from apps.users.models import User

PASSWORD = 'TestPass123!'


@pytest.fixture
def user(db):
    u = User.objects.create_user(username='alice', password=PASSWORD, nickname='Alice')
    return u


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username='bob', password=PASSWORD, nickname='Bob')


@pytest.fixture
def categories(user):
    """为 user 生成默认分类。"""
    from apps.categories.models import DEFAULT_CATEGORIES

    Category.objects.bulk_create(
        [
            Category(user=user, name=name, kind=kind, icon=icon, is_default=True)
            for kind, items in DEFAULT_CATEGORIES.items()
            for name, icon in items
        ]
    )
    return {
        'income': Category.objects.filter(user=user, kind='income').first(),
        'expense': Category.objects.filter(user=user, kind='expense').first(),
    }


@pytest.fixture
def accounts(user):
    a1 = Account.objects.create(user=user, name='微信', type='wechat', initial_balance=1000, balance=1000)
    a2 = Account.objects.create(user=user, name='银行卡', type='bank_card', initial_balance=2000, balance=2000)
    return {'a1': a1, 'a2': a2}


@pytest.fixture
def client(user):
    """已认证的 API 客户端。"""
    c = APIClient()
    c.force_authenticate(user=user)
    return c


@pytest.fixture
def anon_client():
    return APIClient()


@pytest.fixture
def tx_factory(client, accounts, categories):
    """交易创建工厂:返回 (post, now) 简化测试代码。"""

    def make(payload, expected=201):
        resp = client.post('/api/transactions/', payload, format='json')
        assert resp.status_code == expected, resp.data
        return resp.data

    return make


@pytest.fixture
def now():
    return timezone.now().replace(microsecond=0)


@pytest.fixture
def later(now):
    return now + timedelta(hours=2)
