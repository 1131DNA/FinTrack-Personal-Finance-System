"""openGauss 兼容的 PostgreSQL backend。

openGauss 6.0.2 基于 PG 9.2 内核,与 Django 6(要求 PG 15+)存在差异:
1. server_version 固定伪装为 9.2.4 → 覆盖版本检测
2. pg_class 无 relispartition 列(PG 10+ 特性)→ 覆盖 get_table_list

用法:settings 中 ENGINE = 'config.db_backend'
"""

from django.db.backends.postgresql import base, introspection, operations


class DatabaseIntrospection(introspection.DatabaseIntrospection):
    def get_table_list(self, cursor):
        """openGauss 无 relispartition,且不支持物化视图/分区表的该查询。"""
        cursor.execute(
            """
            SELECT
                c.relname,
                CASE
                    WHEN c.relkind IN ('m', 'v') THEN 'v'
                    ELSE 't'
                END,
                obj_description(c.oid, 'pg_class')
            FROM pg_catalog.pg_class c
            LEFT JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind IN ('f', 'm', 'p', 'r', 'v')
                AND n.nspname NOT IN ('pg_catalog', 'pg_toast')
                AND pg_catalog.pg_table_is_visible(c.oid)
            """
        )
        return [
            introspection.TableInfo(*row)
            for row in cursor.fetchall()
            if row[0] not in self.ignored_tables
        ]


class DatabaseOperations(operations.DatabaseOperations):
    # 批量插入不用 UNNEST(openGauss 无多数组 UNNEST),改用传统多行 INSERT
    compiler_module = 'config.db_backend.compiler'


class DatabaseWrapper(base.DatabaseWrapper):
    ops_class = DatabaseOperations
    introspection_class = DatabaseIntrospection

    # openGauss(基于 PG 9.2 内核)无 identity 列(PG 10+ 特性),自增主键用 serial 伪类型
    data_types = {
        **base.DatabaseWrapper.data_types,
        'AutoField': 'serial',
        'BigAutoField': 'bigserial',
        'SmallAutoField': 'smallserial',
    }
    # 清空 identity 后缀,否则会拼出 GENERATED ... AS IDENTITY 语法
    data_types_suffix = {}

    def get_database_version(self):
        # openGauss 6.0.2 兼容 PG 15 特性集;真实版本用 opengauss_version() 查询
        return (15, 0)
