"""金额格式化工具:统一输出 2 位小数字符串。

SQLite 的 Decimal 聚合会丢失小数位(如 '500' 而非 '500.00'),
openGauss/PostgreSQL 的 NUMERIC 则保留精度。所有 API 金额输出统一走本函数。
"""

from decimal import Decimal, InvalidOperation

TWO_PLACES = Decimal('0.01')


def fmt(value):
    """Decimal/str/float/None → '0.00' 格式字符串。"""
    if value is None:
        return '0.00'
    try:
        return str(Decimal(str(value)).quantize(TWO_PLACES))
    except (InvalidOperation, ValueError):
        return '0.00'
