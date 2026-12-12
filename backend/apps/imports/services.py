"""账单文件解析服务。

支持 CSV / Excel,字段映射可扩展:
- 内置模板:微信支付账单、支付宝账单
- 自定义映射:由前端传入列名对应关系
- 自动检测:按列名特征猜测模板
"""

import io
from datetime import datetime

import pandas as pd
from django.utils.timezone import make_aware


class BillParseError(Exception):
    pass


# 各模板字段名候选(用于自动检测,按命中数打分)
TEMPLATES = {
    'wechat': {
        'date': ['交易时间'],
        'amount': ['金额(元)', '金额'],
        'type': ['收/支'],
        'category': ['交易类型'],
        'note': ['商品', '交易对方', '备注'],
    },
    'alipay': {
        'date': ['交易创建时间'],
        'amount': ['金额'],
        'type': ['收/支', '资金状态'],
        'category': ['交易分类'],
        'note': ['商品说明', '备注'],
    },
}

REQUIRED_FIELDS = ['date', 'amount']


def read_file(file, file_type):
    """读取上传文件为 DataFrame。file_type: csv/excel,None 时按扩展名判断。"""
    name = getattr(file, 'name', '') or ''
    if not file_type:
        file_type = 'excel' if name.lower().endswith(('.xlsx', '.xls')) else 'csv'
    try:
        if file_type == 'excel':
            return pd.read_excel(io.BytesIO(file.read()), dtype=str), 'excel'
        content = file.read()
        # 微信账单 CSV 前 16 行为说明文字,尝试跳过
        for skip in (16, 0):
            try:
                df = pd.read_csv(io.BytesIO(content), dtype=str, skiprows=skip)
                if df.shape[1] >= 2:
                    return df, 'csv'
            except Exception:
                continue
        raise BillParseError('无法解析 CSV 文件,请确认编码与格式')
    except BillParseError:
        raise
    except Exception as e:
        raise BillParseError(f'文件解析失败:{e}')


def detect_template(columns):
    """按列名特征自动检测模板,返回 (template_name, mapping) 或 None。"""
    lower_cols = [str(c).strip() for c in columns]
    best, best_score = None, 0
    for tpl, fields in TEMPLATES.items():
        score = 0
        for candidates in fields.values():
            if any(c in lower_cols for c in candidates):
                score += 1
        if score > best_score:
            best, best_score = tpl, score
    if best and best_score >= 2:
        mapping = {}
        for field, candidates in TEMPLATES[best].items():
            for c in candidates:
                if c in lower_cols:
                    mapping[field] = c
                    break
        return best, mapping
    return None, None


def parse_amount(value):
    """金额字符串 → Decimal。微信/支付宝格式:'¥1,234.56'、'1,234.56'、'-' 等。"""
    if value is None:
        return None
    s = str(value).strip().replace('¥', '').replace('￥', '').replace(',', '').replace(' ', '')
    if s in ('', '-', '--', 'nan', 'None'):
        return None
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def parse_datetime(value):
    """日期字符串 → aware datetime。支持多种常见格式。"""
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() in ('nan', 'none'):
        return None
    for fmt in (
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M',
        '%Y/%m/%d %H:%M:%S',
        '%Y/%m/%d %H:%M',
        '%Y-%m-%d',
        '%Y/%m/%d',
        '%Y年%m月%d日 %H:%M:%S',
        '%Y年%m月%d日 %H:%M',
        '%Y年%m月%d日',
    ):
        try:
            dt = datetime.strptime(s, fmt)
            return make_aware(dt)
        except ValueError:
            continue
    return None


def detect_type(row, mapping):
    """从行数据判断收支类型。微信/支付宝 '收/支' 列为 '收入'/'支出' 或 '支'/'收'。"""
    key = mapping.get('type')
    if not key or key not in row:
        return None
    v = str(row[key]).strip()
    if v in ('收入', '收'):
        return 'income'
    if v in ('支出', '支'):
        return 'expense'
    return None


def parse_rows(df, mapping, user, account_id, default_category_id=None, default_type='expense'):
    """按映射解析数据行,返回 [{data, valid, errors, duplicate}]。"""
    from apps.accounts.models import Account
    from apps.categories.models import Category
    from apps.transactions.models import Transaction

    account = Account.objects.filter(pk=account_id, user=user).first()
    if not account:
        raise BillParseError('目标账户不存在')

    # 构建已有交易重复检测索引:(account, amount, date, note)
    existing = set(
        Transaction.objects.filter(user=user, account=account).values_list(
            'account_id', 'amount', 'transacted_at', 'note'
        )
    )
    results = []
    for _, row in df.iterrows():
        data, errors = {}, []
        # 日期
        raw_date = row.get(mapping.get('date', '')) if mapping.get('date') else None
        dt = parse_datetime(raw_date)
        if dt is None:
            errors.append(f'日期无效:{raw_date}')
        data['transacted_at'] = dt

        # 金额
        amount = parse_amount(row.get(mapping.get('amount', '')) if mapping.get('amount') else None)
        if amount is None or amount <= 0:
            errors.append(f'金额无效:{row.get(mapping.get("amount", ""))}')
        data['amount'] = amount

        # 类型
        tx_type = detect_type(row, mapping) if mapping.get('type') else None
        if tx_type is None:
            tx_type = default_type
        data['type'] = tx_type

        # 分类:优先映射列(如微信"交易类型"=餐饮),否则用默认分类
        category = None
        cat_col = mapping.get('category')
        if cat_col and cat_col in row:
            cat_name = str(row[cat_col]).strip()
            category = Category.objects.filter(user=user, name__iexact=cat_name, kind=tx_type).first()
        if category is None and default_category_id and tx_type != 'transfer':
            category = Category.objects.filter(pk=default_category_id, user=user, kind=tx_type).first()
        if category is None and tx_type != 'transfer':
            errors.append('无法匹配分类')
        data['category'] = category.id if category else None

        # 备注
        note = ''
        note_col = mapping.get('note')
        if note_col and note_col in row:
            note = str(row[note_col]).strip()[:200]
        data['note'] = note

        # 重复检测
        duplicate = False
        if dt is not None and amount is not None:
            duplicate = (account.id, round(amount, 2), dt, note) in existing
        if duplicate:
            errors.append('疑似重复记录')

        results.append({'data': data, 'valid': not errors, 'errors': errors, 'duplicate': duplicate})
    return results
