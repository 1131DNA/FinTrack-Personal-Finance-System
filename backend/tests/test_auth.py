"""用户注册、登录、个人信息的 API 测试。"""

import pytest
from apps.categories.models import Category
from apps.users.models import User

from .conftest import PASSWORD


@pytest.mark.django_db
class TestRegister:
    def test_register_success_and_default_categories(self, anon_client):
        resp = anon_client.post(
            '/api/auth/register/',
            {'username': 'newuser', 'password': PASSWORD, 'password2': PASSWORD, 'nickname': '新用户'},
            format='json',
        )
        assert resp.status_code == 201
        user = User.objects.get(username='newuser')
        assert user.check_password(PASSWORD)  # 密码哈希存储
        assert user.password != PASSWORD
        # 默认分类已复制到用户空间:4 收入 + 8 支出
        assert Category.objects.filter(user=user).count() == 12

    def test_register_password_mismatch(self, anon_client):
        resp = anon_client.post(
            '/api/auth/register/',
            {'username': 'u1', 'password': PASSWORD, 'password2': 'Different1!'},
            format='json',
        )
        assert resp.status_code == 400

    def test_register_weak_password(self, anon_client):
        resp = anon_client.post(
            '/api/auth/register/',
            {'username': 'u2', 'password': '123', 'password2': '123'},
            format='json',
        )
        assert resp.status_code == 400

    def test_register_duplicate_username(self, anon_client, user):
        resp = anon_client.post(
            '/api/auth/register/',
            {'username': user.username, 'password': PASSWORD, 'password2': PASSWORD},
            format='json',
        )
        assert resp.status_code == 400


@pytest.mark.django_db
class TestLogin:
    def test_login_returns_tokens(self, anon_client, user):
        resp = anon_client.post(
            '/api/auth/token/', {'username': user.username, 'password': PASSWORD}, format='json'
        )
        assert resp.status_code == 200
        assert 'access' in resp.data and 'refresh' in resp.data

    def test_login_wrong_password(self, anon_client, user):
        resp = anon_client.post(
            '/api/auth/token/', {'username': user.username, 'password': 'WrongPass1!'}, format='json'
        )
        assert resp.status_code == 401

    def test_me_requires_auth(self, anon_client):
        assert anon_client.get('/api/auth/me/').status_code == 401

    def test_profile_update(self, client):
        resp = client.patch('/api/auth/me/', {'nickname': '新昵称'}, format='json')
        assert resp.status_code == 200
        assert resp.data['nickname'] == '新昵称'

    def test_change_password(self, client, user):
        resp = client.post(
            '/api/auth/change-password/',
            {'old_password': PASSWORD, 'new_password': 'NewPass123!'},
            format='json',
        )
        assert resp.status_code == 200
        user.refresh_from_db()
        assert user.check_password('NewPass123!')

    def test_change_password_wrong_old(self, client):
        resp = client.post(
            '/api/auth/change-password/',
            {'old_password': 'WrongOld1!', 'new_password': 'NewPass123!'},
            format='json',
        )
        assert resp.status_code == 400
