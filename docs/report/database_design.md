# 数据库设计(实验报告材料)

> 本文件内容全部来自真实数据库与代码:openGauss 6.0.2(PG 兼容模式)、backend/apps/*/models.py、实际迁移生成的表结构。字段/约束已通过 `migrate` 在 openGauss 上实测建表。

## 一、E-R 关系说明

系统包含 6 个核心业务实体和 9 张数据表,全部围绕用户(user)展开,实现严格的用户数据隔离:

```
                        ┌──────────────┐
                        │    users     │ 用户(1)
                        └──────┬───────┘
          ┌─────────┬─────────┼──────────┬───────────┐
          │1        │1        │1         │1          │1
          │         │         │          │           │
    ┌─────┴────┐┌───┴─────┐┌──┴────┐┌────┴─────┐┌────┴──────┐
    │accounts ││categories││budgets││savings_  ││import_    │
    │账户(2)  ││分类(3)  ││预算(5)││goals(6)  ││batches(9) │
    └────┬────┘└────┬────┘└─┬─────┘└────┬─────┘└────┬──────┘
         │1         │1      │1          │1           │1
         │          │       │           │            │
    ┌────┴──────────┴──┐┌───┴──────┐┌───┴───────┐┌───┴──────────┐
    │finance_transactions││budget_   ││savings_   ││ finance_      │
    │交易(4,自关联转账)  ││details(5b)││records(6b)││ transactions   │
    └───────────────────┘└──────────┘└───────────┘│ (来源批次,可选) │
                                                   └───────────────┘
```

联系与基数(全部由外键实现,已在 openGauss 建表验证):

| 联系 | 基数 | 实现 |
|------|------|------|
| 用户拥有账户/分类/预算/储蓄目标/导入批次 | 1:N | 各表 `user` 外键,ON DELETE CASCADE |
| 分类归类交易 | 1:N | transactions.category,ON DELETE PROTECT(有交易的分类不可删) |
| 账户发生交易(转账时为转出账户) | 1:N | transactions.account,ON DELETE CASCADE |
| 账户接收转账 | 1:N | transactions.transfer_to_account(同表自关联),ON DELETE CASCADE |
| 预算细分到分类 | 1:N | budget_details.budget / .category |
| 储蓄目标包含储蓄记录 | 1:N | savings_records.goal,ON DELETE CASCADE |
| 导入批次溯源交易 | 1:N | transactions.import_batch,ON DELETE SET NULL(可选) |

## 二、实际数据表清单(openGauss 中实测存在)

| # | 表名 | 说明 | 行级隔离 |
|---|------|------|----------|
| 1 | users | 用户表(扩展 Django AbstractUser) | — |
| 2 | accounts | 账户表 | user_id |
| 3 | categories | 收支分类表 | user_id |
| 4 | finance_transactions | 收支交易表(含转账) | user_id |
| 5 | budgets | 月度预算表 | user_id |
| 6 | budget_details | 分类预算明细表 | 经 budget_id 关联 |
| 7 | savings_goals | 储蓄目标表 | user_id |
| 8 | savings_records | 储蓄记录表 | 经 goal_id 关联 |
| 9 | import_batches | 账单导入批次表 | user_id |

Django 框架表:auth_group、auth_permission、django_admin_log、django_content_type、django_migrations、django_session、users_groups、users_user_permissions(认证/权限/迁移记录/会话)。

## 三、每张表的字段与约束(与 models.py 一一对应)

通用约定:金额一律 `NUMERIC(12,2)`;时间戳 `TIMESTAMP WITH TIME ZONE`;主键 BIGINT 自增(openGauss 下为 bigserial,见部署文档);所有业务表带 `user_id` 外键实现数据隔离。

### 3.1 users(用户表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 自增主键 |
| username | VARCHAR(150) | UNIQUE NOT NULL | 登录用户名 |
| password | VARCHAR(128) | NOT NULL | PBKDF2 哈希(非明文) |
| email | VARCHAR(254) | 可空 | 邮箱 |
| nickname | VARCHAR(50) | NOT NULL DEFAULT '' | 昵称(自定义扩展) |
| avatar | VARCHAR(200) | NOT NULL DEFAULT '' | 头像(自定义扩展) |
| first_name / last_name | VARCHAR(150) | NOT NULL DEFAULT '' | Django 内置 |
| is_active / is_staff / is_superuser | BOOLEAN | NOT NULL | 状态标志 |
| last_login / date_joined | TIMESTAMPTZ | | 时间戳 |

### 3.2 accounts(账户表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | |
| user_id | BIGINT | FK→users.id, NOT NULL, CASCADE | 所属用户 |
| name | VARCHAR(50) | NOT NULL | 账户名称 |
| type | VARCHAR(20) | NOT NULL | 账户类型:现金/微信/支付宝/银行卡/其他(CHOICES) |
| initial_balance | NUMERIC(12,2) | NOT NULL DEFAULT 0, CHECK ≥ 0 | 初始余额 |
| balance | NUMERIC(12,2) | NOT NULL DEFAULT 0, CHECK ≥ 0 | 当前余额(交易流水维护) |
| note | VARCHAR(200) | DEFAULT '' | 备注 |
| created_at | TIMESTAMPTZ | NOT NULL | 创建时间 |

约束:`UNIQUE (user_id, name)` 同用户账户不重名;`chk_account_initial_gte0`、`chk_account_balance_gte0`。
索引:`idx_accounts_user (user_id)`。

### 3.3 categories(分类表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | |
| user_id | BIGINT | FK NOT NULL, CASCADE | 所属用户(默认分类也归属用户,注册时自动复制) |
| name | VARCHAR(50) | NOT NULL | 分类名 |
| kind | VARCHAR(10) | NOT NULL | income / expense(CHOICES) |
| icon | VARCHAR(50) | DEFAULT '' | Element Plus 图标名 |
| is_default | BOOLEAN | NOT NULL DEFAULT false | 系统默认分类(不可删除) |
| created_at | TIMESTAMPTZ | NOT NULL | |

约束:`UNIQUE (user_id, kind, name)`;`chk_category_name_not_empty`。
索引:`idx_categories_user (user_id)`。

### 3.4 finance_transactions(交易表,核心表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | |
| user_id | BIGINT | FK NOT NULL, CASCADE | 所属用户 |
| account_id | BIGINT | FK→accounts, NOT NULL, CASCADE | 账户(转账时为转出账户) |
| transfer_to_account_id | BIGINT | FK→accounts, 可空, CASCADE | 转入账户(仅转账非空) |
| category_id | BIGINT | FK→categories, 可空, **PROTECT** | 分类(转账为空;被引用分类不可删) |
| type | VARCHAR(10) | NOT NULL | income / expense / transfer |
| amount | NUMERIC(12,2) | NOT NULL, **CHECK > 0** | 金额恒为正 |
| transacted_at | TIMESTAMPTZ | NOT NULL | 交易时间(业务时间) |
| note | VARCHAR(200) | DEFAULT '' | 备注 |
| source | VARCHAR(20) | NOT NULL DEFAULT 'manual' | manual / import |
| import_batch_id | BIGINT | FK→import_batches, 可空, SET NULL | 导入来源批次 |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | 时间戳 |

关键 CHECK 约束(**已在 openGauss 实测拦截非法数据**):

- `chk_tx_amount_gt0`:`amount > 0`
- `chk_tx_type_fields_consistency`:转账必有转入账户且无分类;收支必有分类且无转入账户

索引:`idx_tx_user_time (user_id, transacted_at DESC)`、`idx_tx_user_type`、`idx_tx_user_cat`、`idx_tx_account`、`idx_tx_transfer_to`、`idx_tx_batch`。

### 3.5 budgets(预算表)+ budget_details(明细)

| 表 | 字段 | 类型 | 约束 |
|----|------|------|------|
| budgets | id | BIGINT | PK |
| | user_id | BIGINT | FK NOT NULL, CASCADE |
| | month | VARCHAR(7) | NOT NULL,格式 YYYY-MM(序列化器正则校验) |
| | total_amount | NUMERIC(12,2) | NOT NULL, CHECK ≥ 0 |
| | created_at / updated_at | TIMESTAMPTZ | |
| budget_details | id | BIGINT | PK |
| | budget_id | BIGINT | FK NOT NULL, CASCADE |
| | category_id | BIGINT | FK NOT NULL, CASCADE |
| | amount | NUMERIC(12,2) | NOT NULL, **CHECK > 0** |

约束:budgets `UNIQUE (user_id, month)`(每人每月一份);budget_details `UNIQUE (budget_id, category_id)`、`chk_budget_detail_gt0`。
索引:`idx_budgets_user`。

### 3.6 savings_goals(储蓄目标)+ savings_records(记录)

| 表 | 字段 | 类型 | 约束 |
|----|------|------|------|
| savings_goals | id | BIGINT | PK |
| | user_id | BIGINT | FK NOT NULL, CASCADE |
| | name | VARCHAR(50) | NOT NULL |
| | target_amount | NUMERIC(12,2) | NOT NULL, **CHECK > 0** |
| | saved_amount | NUMERIC(12,2) | NOT NULL DEFAULT 0, CHECK ≥ 0 |
| | target_date | DATE | 可空 |
| | status | VARCHAR(10) | active/completed/cancelled,默认 active |
| | created_at | TIMESTAMPTZ | |
| savings_records | id | BIGINT | PK |
| | goal_id | BIGINT | FK NOT NULL, CASCADE |
| | amount | NUMERIC(12,2) | NOT NULL, **CHECK > 0** |
| | saved_at | TIMESTAMPTZ | NOT NULL |
| | note | VARCHAR(200) | DEFAULT '' |

约束:`chk_goal_target_gt0`、`chk_goal_saved_gte0`、`chk_goal_saved_lte_target`(已储蓄≤目标)、`chk_srecord_gt0`。
索引:`idx_goals_user`、`idx_srecords_goal (goal_id, saved_at DESC)`。

### 3.7 import_batches(导入批次表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | |
| user_id | BIGINT | FK NOT NULL, CASCADE | |
| filename | VARCHAR(200) | NOT NULL | 原始文件名 |
| file_type | VARCHAR(10) | NOT NULL | csv / excel |
| total_rows / success_rows / failed_rows / duplicate_rows | INTEGER | NOT NULL DEFAULT 0 | 批次统计 |
| error_detail | TEXT | DEFAULT '[]' | 错误明细(JSON) |
| status | VARCHAR(10) | done / failed,默认 done | |
| created_at | TIMESTAMPTZ | NOT NULL | |

索引:`idx_batches_user (user_id, created_at DESC)`。

## 四、关键 SQL 示例(报告可摘录)

### 4.1 账户余额一致性校验 SQL(API /api/accounts/check-balance/ 使用)

```sql
-- 校验:账户余额 = 初始余额 + 收入 - 支出 - 转出 + 转入
SELECT a.id,
       a.initial_balance
       + COALESCE(SUM(CASE t.type WHEN 'income' THEN t.amount
                                  WHEN 'expense' THEN -t.amount
                                  WHEN 'transfer' THEN -t.amount END), 0)
       + COALESCE((SELECT SUM(t2.amount) FROM finance_transactions t2
                   WHERE t2.transfer_to_account_id = a.id), 0) AS computed
FROM accounts a
LEFT JOIN finance_transactions t ON t.account_id = a.id
WHERE a.user_id = %s
GROUP BY a.id;
```

### 4.2 本月收支统计(仪表盘使用,Django ORM 条件聚合)

```sql
SELECT
  SUM(CASE WHEN type='income'  THEN amount ELSE 0 END) AS income,
  SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) AS expense
FROM finance_transactions
WHERE user_id = %s AND type IN ('income','expense')
  AND transacted_at >= date_trunc('month', CURRENT_DATE);
```

### 4.3 支出类别占比(饼图)

```sql
SELECT c.name, SUM(t.amount) AS total
FROM finance_transactions t JOIN categories c ON c.id = t.category_id
WHERE t.user_id = %s AND t.type = 'expense'
GROUP BY c.name ORDER BY total DESC;
```

### 4.4 月度收支趋势(近 6 个月)

```sql
SELECT to_char(date_trunc('month', transacted_at), 'YYYY-MM') AS m,
       type, SUM(amount)
FROM finance_transactions
WHERE user_id = %s AND type IN ('income','expense')
GROUP BY 1, 2 ORDER BY 1;
```

### 4.5 预算超支检测

```sql
SELECT c.name, bd.amount AS budget, SUM(t.amount) AS spent
FROM budgets b
JOIN budget_details bd ON bd.budget_id = b.id
JOIN categories c ON c.id = bd.category_id
JOIN finance_transactions t ON t.category_id = c.id AND t.type='expense'
WHERE b.user_id = %s AND b.month = %s
  AND date_trunc('month', t.transacted_at) = date_trunc('month', %s::date)
GROUP BY c.name, bd.amount
HAVING SUM(t.amount) > bd.amount;
```

## 五、事务处理与数据完整性设计

| 场景 | 机制 | 实测 |
|------|------|------|
| 新增/修改/删除交易同步余额 | `transaction.atomic` 包裹;账户行 `select_for_update()` 防并发;修改先回滚旧流水再应用新流水;删除逆向回滚 | ✅ pytest |
| 余额不足拦截 | 应用层校验 + 数据库 CHECK(balance ≥ 0)兜底 | ✅ pytest |
| 批量账单导入 | 单事务批量写入,任一行异常不影响其他行(逐行 try);批次统计写入同一事务 | ✅ pytest |
| 储蓄记录累加/回退 | 事务内 select_for_update + 累加;达标自动置 completed;删除回退并可能恢复 active | ✅ pytest |
| 默认分类生成 | 注册时 bulk_create 12 个默认分类,与用户创建同事务语义(serializer 内) | ✅ pytest |
| 外键保护 | 分类被交易引用时 PROTECT 拒绝删除;系统默认分类(is_default)拒绝删除 | ✅ 代码+实测 |

## 六、openGauss 兼容性实测记录(报告重点素材)

数据库为 **openGauss 6.0.2**(openEuler 22.03 虚拟机,192.168.100.31:26000),建库必须使用 `DBCOMPATIBILITY='PG'`(默认 A 模式会把空字符串转 NULL,与 Django 冲突)。Django 6 与 openGauss 存在 4 处不兼容,通过自定义 backend(backend/config/db_backend/)适配,全部实测:

| 差异 | openGauss 行为 | 适配 |
|------|---------------|------|
| server_version | 固定伪装 9.2.4 | 覆盖 get_database_version() |
| identity 列(PG 10+) | 不支持 | AutoField → bigserial |
| pg_class.relispartition | 无此列 | 覆盖 get_table_list() |
| 多数组 UNNEST(PG 9.4+) | 不支持 | 自定义 SQLInsertCompiler 回退传统 INSERT |

31 个迁移在 openGauss 全部执行成功;CHECK 约束/唯一约束/外键级联/事务/DECIMAL 精度经 62 项 pytest 实测通过。
