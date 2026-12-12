"""API 冒烟测试:注册 → 登录 → 账户 → 交易 → 转账 → 统计 → 预算 → 储蓄 → 导入。

用法:backend/venv/Scripts/python.exe scripts/smoke_test.py [base_url]
"""

import json
import random
import string
import sys
import time

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000/api'
PASSED = []
FAILED = []


def check(name, cond, detail=''):
    if cond:
        PASSED.append(name)
        print(f'  [PASS] {name}')
    else:
        FAILED.append(name)
        print(f'  [FAIL] {name} {detail}')


def api(method, path, token=None, **kwargs):
    headers = kwargs.pop('headers', {})
    if token:
        headers['Authorization'] = f'Bearer {token}'
    url = f'{BASE}{path}'
    resp = requests.request(method, url, headers=headers, timeout=10, **kwargs)
    try:
        return resp.status_code, resp.json()
    except Exception:
        return resp.status_code, resp.text


suffix = ''.join(random.choices(string.ascii_lowercase, k=6))
username = f'test_{suffix}'
password = 'TestPass123!'

print('== 1. 用户注册与登录 ==')
code, data = api('POST', '/auth/register/', json={
    'username': username, 'password': password, 'password2': password,
    'email': f'{username}@test.com', 'nickname': 'SmokeTest',
})
check('注册', code == 201, str(data))
code, data = api('POST', '/auth/token/', json={'username': username, 'password': password})
check('登录获取 token', code == 200 and 'access' in data, str(data)[:120])
token = data.get('access', '')
user = data.get('user', {})

code, data = api('GET', '/auth/me/', token=token)
check('获取个人信息', code == 200 and data['username'] == username)

code, data = api('GET', '/categories/', token=token)
check('注册自动生成默认分类', code == 200 and len(data) >= 12, f'count={len(data) if isinstance(data, list) else "?"}')
income_cat = next((c for c in data if c['kind'] == 'income'), None) if isinstance(data, list) else None
expense_cat = next((c for c in data if c['kind'] == 'expense'), None) if isinstance(data, list) else None
print(f'  [INFO] 默认分类数量: {len(data) if isinstance(data, list) else data}')

print('== 2. 账户管理 ==')
code, data = api('POST', '/accounts/', token=token, json={
    'name': '微信钱包', 'type': 'wechat', 'initial_balance': '1000.00',
})
check('创建账户(初始余额同步)', code == 201 and data['balance'] == '1000.00', str(data))
acc1 = data

code, data = api('POST', '/accounts/', token=token, json={
    'name': '银行卡', 'type': 'bank_card', 'initial_balance': '2000.00',
})
acc2 = data
check('创建第二个账户', code == 201, str(data))

code, data = api('POST', '/accounts/', token=token, json={
    'name': '微信钱包', 'type': 'wechat', 'initial_balance': '100.00',
})
check('同名账户被唯一约束拒绝', code == 400, str(data))

print('== 3. 交易管理 ==')
code, data = api('POST', '/transactions/', token=token, json={
    'account': acc1['id'], 'category': income_cat['id'], 'type': 'income',
    'amount': '500.00', 'transacted_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'note': '生活费',
})
check('新增收入', code == 201, str(data))
income_id = data.get('id')

code, data = api('POST', '/transactions/', token=token, json={
    'account': acc1['id'], 'category': expense_cat['id'], 'type': 'expense',
    'amount': '120.50', 'transacted_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'note': '午餐',
})
check('新增支出', code == 201, str(data))
expense_id = data.get('id')

code, data = api('GET', f'/accounts/{acc1["id"]}/', token=token)
check('支出后余额正确(1000+500-120.5)', code == 200 and data['balance'] == '1379.50', f"balance={data.get('balance')}")

code, data = api('POST', '/transactions/', token=token, json={
    'account': acc1['id'], 'transfer_to_account': acc2['id'], 'type': 'transfer',
    'amount': '300.00', 'transacted_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'note': '转到银行卡',
})
check('新增转账', code == 201, str(data))
transfer_id = data.get('id')

code, d1 = api('GET', f'/accounts/{acc1["id"]}/', token=token)
code, d2 = api('GET', f'/accounts/{acc2["id"]}/', token=token)
check('转账后两账户余额正确(1079.5 / 2300)', d1.get('balance') == '1079.50' and d2.get('balance') == '2300.00',
      f'{d1.get("balance")} / {d2.get("balance")}')

code, data = api('POST', '/transactions/', token=token, json={
    'account': acc1['id'], 'category': expense_cat['id'], 'type': 'expense',
    'amount': '999999.00', 'transacted_at': time.strftime('%Y-%m-%d %H:%M:%S'),
})
check('余额不足被拒绝', code == 400, str(data))

code, data = api('POST', '/transactions/', token=token, json={
    'account': acc1['id'], 'category': expense_cat['id'], 'type': 'expense',
    'amount': '-50.00', 'transacted_at': time.strftime('%Y-%m-%d %H:%M:%S'),
})
check('负数金额被拒绝', code == 400, str(data))

code, data = api('POST', '/transactions/', token=token, json={
    'account': acc1['id'], 'category': income_cat['id'], 'type': 'expense',
    'amount': '50.00', 'transacted_at': time.strftime('%Y-%m-%d %H:%M:%S'),
})
check('收支类型与分类方向不匹配被拒绝', code == 400, str(data))

print('== 4. 交易修改与删除的余额回滚 ==')
code, data = api('PATCH', f'/transactions/{expense_id}/', token=token, json={'amount': '200.00'})
check('修改支出金额', code == 200, str(data))
code, data = api('GET', f'/accounts/{acc1["id"]}/', token=token)
check('修改后余额正确(1000+500-200-300=1000)', data.get('balance') == '1000.00', f"balance={data.get('balance')}")

code, data = api('DELETE', f'/transactions/{transfer_id}/', token=token)
check('删除转账', code == 204 or code == 200, str(data))
code, d1 = api('GET', f'/accounts/{acc1["id"]}/', token=token)
code, d2 = api('GET', f'/accounts/{acc2["id"]}/', token=token)
check('删除转账后余额回滚(1300 / 2000)', d1.get('balance') == '1300.00' and d2.get('balance') == '2000.00',
      f'{d1.get("balance")} / {d2.get("balance")}')

print('== 5. 统计接口 ==')
code, data = api('GET', '/analytics/dashboard/', token=token)
check('仪表盘统计', code == 200 and data['total_assets'] == '3300.00', str(data))
check('仪表盘收支(500 收入 / 200 支出)',
      data.get('month_income') == '500.00' and data.get('month_expense') == '200.00',
      f"{data.get('month_income')}/{data.get('month_expense')}")
check('仪表盘最近交易(转账不计收支,含2笔)',
      len(data.get('recent_transactions', [])) == 2, str(len(data.get('recent_transactions', []))))

code, data = api('GET', '/analytics/trend/', token=token)
check('收支趋势', code == 200 and len(data['months']) == 6, str(data))
code, data = api('GET', '/analytics/category-pie/', token=token)
check('支出类别占比', code == 200, str(data))
code, data = api('GET', '/analytics/account-distribution/', token=token)
check('账户余额分布', code == 200 and len(data['data']) == 2, str(data))

print('== 6. 预算管理 ==')
month = time.strftime('%Y-%m')
code, data = api('POST', '/budgets/', token=token, json={
    'month': month, 'total_amount': '800.00',
    'details': [{'category': expense_cat['id'], 'amount': '500.00'}],
})
check('创建预算', code == 201, str(data))
budget_id = data.get('id')
code, data = api('GET', f'/budgets/{budget_id}/progress/', token=token)
check('预算进度(已花200/总额800)', code == 200 and data['total_spent'] == '200.00', str(data))
check('分类预算进度(200/500, 未超支)', data['details'][0]['spent'] == '200.00' and not data['details'][0]['over'], str(data))

code, data = api('POST', '/budgets/', token=token, json={
    'month': month, 'total_amount': '100.00', 'details': [],
})
check('同月重复预算被拒绝', code == 400, str(data))

print('== 7. 储蓄目标 ==')
code, data = api('POST', '/savings/', token=token, json={
    'name': '旅行基金', 'target_amount': '2000.00', 'target_date': '2027-06-30',
})
check('创建储蓄目标', code == 201, str(data))
goal_id = data.get('id')
code, data = api('POST', f'/savings/{goal_id}/records/', token=token, json={
    'amount': '500.00', 'saved_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'note': '第一笔',
})
check('添加储蓄记录', code == 200, str(data))
code, data = api('GET', f'/savings/{goal_id}/', token=token)
check('储蓄进度正确(saved=500, progress=0.25)',
      data.get('saved_amount') == '500.00' and abs(data.get('progress', 0) - 0.25) < 0.001, str(data))
code, data = api('POST', f'/savings/{goal_id}/records/', token=token, json={
    'amount': '99999.00', 'saved_at': time.strftime('%Y-%m-%d %H:%M:%S'),
})
check('超额储蓄被拒绝', code == 400, str(data))

print('== 8. 余额一致性校验 ==')
code, data = api('GET', '/accounts/check-balance/', token=token)
check('余额校验无漂移', code == 200 and data['drift_count'] == 0, str(data))

print('== 9. 数据隔离 ==')
code, data = api('POST', '/auth/register/', json={
    'username': f'other_{suffix}', 'password': password, 'password2': password,
})
other_token = ''
if code == 201:
    code, data = api('POST', '/auth/token/', json={'username': f'other_{suffix}', 'password': password})
    other_token = data.get('access', '')
code, data = api('GET', '/accounts/', token=other_token)
check('其他用户看不到任何账户', code == 200 and len(data) == 0, str(len(data)))
code, data = api('GET', f'/accounts/{acc1["id"]}/', token=other_token)
check('其他用户不能访问他人账户(404)', code == 404, str(data))

print()
print(f'通过 {len(PASSED)} 项,失败 {len(FAILED)} 项')
if FAILED:
    print('失败项:', FAILED)
    sys.exit(1)
print('全部冒烟测试通过!')
