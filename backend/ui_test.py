"""FinTrack 前端 UI 端到端验证(Playwright 驱动真实浏览器)。

流程:注册 → 登录 → 仪表盘 → 创建账户 → 记一笔收入 → 记一笔支出 → 转账 → 验证图表渲染。
产出截图到 backend/screenshots/。
"""

import random
import string
import sys
import time

from playwright.sync_api import sync_playwright

BASE = 'http://localhost:5173'
SHOT_DIR = 'screenshots'
PASS = []
FAIL = []


def check(name, cond, detail=''):
    if cond:
        PASS.append(name)
        print(f'  [PASS] {name}')
    else:
        FAIL.append(name)
        print(f'  [FAIL] {name} {detail}')


def shot(page, name):
    page.screenshot(path=f'{SHOT_DIR}/{name}.png', full_page=False)
    print(f'  [SHOT] {name}.png')


def select_option(page, text):
    """点击 Element Plus 下拉中的可见选项(忽略 teleport 层的隐藏副本)。"""
    loc = page.locator(f'.el-select-dropdown__item:has-text("{text}")').locator('visible=true').first
    loc.wait_for(timeout=5000)
    loc.click()


def main():
    import os
    os.makedirs(SHOT_DIR, exist_ok=True)
    suffix = ''.join(random.choices(string.ascii_lowercase, k=6))
    username = f'ui_{suffix}'

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        console_errors = []
        page.on('console', lambda m: console_errors.append(m.text) if m.type == 'error' else None)

        # 1. 注册
        print('== 1. 注册 ==')
        page.goto(f'{BASE}/register', wait_until='networkidle')
        page.fill('input[placeholder="用户名"]', username)
        page.fill('input[placeholder="密码(至少 8 位)"]', 'UiTest123!')
        page.fill('input[placeholder="确认密码"]', 'UiTest123!')
        page.fill('input[placeholder="昵称(选填)"]', 'UI测试员')
        shot(page, '01_register')
        page.click('button:has-text("注 册")')
        page.wait_for_url('**/login', timeout=10000)
        check('注册成功跳转登录页', True)

        # 2. 登录
        print('== 2. 登录 ==')
        page.fill('input[placeholder="用户名"]', username)
        page.fill('input[placeholder="密码"]', 'UiTest123!')
        page.click('button:has-text("登 录")')
        page.wait_for_url('**/dashboard', timeout=10000)
        page.wait_for_selector('text=总资产', timeout=10000)
        check('登录成功进入仪表盘', True)
        shot(page, '02_dashboard_empty')

        # 3. 创建账户
        print('== 3. 创建账户 ==')
        page.goto(f'{BASE}/accounts', wait_until='networkidle')
        page.click('button:has-text("新建账户")')
        page.wait_for_selector('.el-dialog', timeout=8000)
        page.fill('input[placeholder="如:微信钱包"]', '微信钱包')
        page.click('.el-dialog .el-select')
        select_option(page, '微信')
        # 初始余额
        page.fill('.el-dialog .el-input-number input', '1000')
        shot(page, '03_account_dialog')
        page.click('.el-dialog button:has-text("保存")')
        page.wait_for_selector('text=微信钱包', timeout=8000)
        page.wait_for_selector('text=¥1000.00', timeout=8000)
        check('账户创建成功且余额显示 ¥1000.00', True)
        shot(page, '04_accounts_list')

        # 4. 记一笔收入
        print('== 4. 记一笔收入 ==')
        page.goto(f'{BASE}/transactions', wait_until='networkidle')
        page.click('button:has-text("记一笔")')
        page.wait_for_selector('.el-dialog', timeout=8000)
        page.click('.el-dialog .el-radio-button:has-text("收入")')
        page.fill('.el-dialog .el-input-number input', '500')
        # 选择分类(生活费)
        page.click('.el-dialog .el-form-item:has-text("分类") .el-select')
        select_option(page, '生活费')
        # 选择账户
        page.click('.el-dialog .el-form-item:has-text("账户") .el-select')
        select_option(page, '微信钱包')
        page.fill('.el-dialog input[placeholder="选填"]', '生活费到账')
        shot(page, '05_tx_dialog')
        page.click('.el-dialog button:has-text("保存")')
        page.wait_for_selector('text=生活费到账', timeout=8000)
        check('收入交易创建成功', True)

        # 5. 记一笔支出
        print('== 5. 记一笔支出 ==')
        page.click('button:has-text("记一笔")')
        page.wait_for_selector('.el-dialog', timeout=8000)
        page.fill('.el-dialog .el-input-number input', '120.50')
        page.click('.el-dialog .el-form-item:has-text("分类") .el-select')
        select_option(page, '餐饮')
        page.click('.el-dialog .el-form-item:has-text("账户") .el-select')
        select_option(page, '微信钱包')
        page.click('.el-dialog button:has-text("保存")')
        page.wait_for_selector('text=-120.50', timeout=8000)
        check('支出交易创建成功', True)
        shot(page, '06_transactions')

        # 6. 仪表盘验证
        print('== 6. 仪表盘 ==')
        page.goto(f'{BASE}/dashboard', wait_until='networkidle')
        page.wait_for_selector('text=本月收入', timeout=10000)
        page.wait_for_selector('canvas', timeout=10000)
        page.wait_for_timeout(1500)  # 等图表渲染
        page.wait_for_selector('text=500.00', timeout=8000)
        check('仪表盘显示本月收入 500.00', True)
        shot(page, '07_dashboard')

        # 7. 消费分析图表
        print('== 7. 消费分析 ==')
        page.goto(f'{BASE}/analytics', wait_until='networkidle')
        page.wait_for_selector('canvas', timeout=10000)
        page.wait_for_timeout(1500)
        canvas_count = page.locator('canvas').count()
        check(f'消费分析渲染 {canvas_count} 个图表(≥6)', canvas_count >= 6, f'canvas={canvas_count}')
        shot(page, '08_analytics')

        # 8. 交易删除(余额回滚)
        print('== 8. 删除支出 ==')
        page.goto(f'{BASE}/transactions', wait_until='networkidle')
        page.wait_for_selector('text=120.50', timeout=8000)
        row = page.locator('tr', has_text='120.50').first
        row.locator('button:has-text("删除")').click()
        page.wait_for_selector('.el-message-box', timeout=8000)
        page.click('.el-message-box button:has-text("删除")')
        page.wait_for_selector('text=交易已删除', timeout=8000)
        check('删除交易成功', True)

        # 9. 余额校验
        print('== 9. 余额校验 ==')
        page.goto(f'{BASE}/accounts', wait_until='networkidle')
        page.wait_for_selector('text=¥1500.00', timeout=8000)
        check('删除支出后余额回滚为 ¥1500.00', True)
        shot(page, '09_accounts_after')

        # 10. 控制台错误
        print('== 10. 控制台错误 ==')
        real_errors = [e for e in console_errors if 'favicon' not in e and 'ResizeObserver' not in e]
        check('无控制台错误', len(real_errors) == 0, str(real_errors[:5]))

        browser.close()

    print()
    print(f'通过 {len(PASS)} 项,失败 {len(FAIL)} 项')
    if FAIL:
        print('失败项:', FAIL)
        sys.exit(1)
    print('UI 验证全部通过!')


if __name__ == '__main__':
    main()
