"""openGauss 兼容的 SQL 编译器。

openGauss(基于 PG 9.2 内核)不支持多数组 UNNEST(该语法为 PG 9.4+),
而 Django 6 的批量插入默认使用 UNNEST 优化。此处回退到传统多行 INSERT,
其余编译器类沿用 PostgreSQL 实现。
"""

from django.db.backends.postgresql import compiler as pg_compiler
from django.db.models.sql import compiler as sql_compiler


class SQLInsertCompiler(pg_compiler.SQLInsertCompiler):
    def assemble_as_sql(self, fields, value_rows):
        return sql_compiler.SQLInsertCompiler.assemble_as_sql(self, fields, value_rows)


SQLCompiler = pg_compiler.SQLCompiler
SQLDeleteCompiler = pg_compiler.SQLDeleteCompiler
SQLUpdateCompiler = pg_compiler.SQLUpdateCompiler
SQLAggregateCompiler = pg_compiler.SQLAggregateCompiler
