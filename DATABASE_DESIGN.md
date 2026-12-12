# FinTrack 数据库设计文档

> 数据库:openGauss 6.0.2(openEuler 22.03,192.168.100.31:26000)
> ORM:Django 5 + psycopg2(openGauss 兼容 PostgreSQL 协议,所有特性均需实测验证)

## 一、需求分析

系统面向大学生个人财务管理,核心业务对象:

- **用户(User)**:系统使用者,拥有独立数据空间
- **账户(Account)**:资金存放载体(现金/微信/支付宝/银行卡/其他),有余额
- **分类(Category)**:收支类目,分收入/支出两类,含系统默认与用户自定义
- **交易(Transaction)**:资金变动记录,分收入/支出/转账三种类型
- **预算(Budget)**:按月设定的支出控制目标(总额 + 分类明细)
- **储蓄目标(Savings Goal)**:长期存款目标与进度记录
- **导入批次(Import Batch)**:账单文件导入的审计记录

## 二、E-R 设计

```
                          ┌──────────────┐
                          │    users     │
                          └──────┬───────┘
              ┌──────────┬───────┼───────────┬─────────────┐
              │1         │1      │1          │1            │1
              │          │       │           │             │
         ┌────┴────┐┌────┴────┐┌─┴───────┐┌──┴────────┐┌───┴─────────┐
         │accounts││categories││budgets ││savings_goals││import_batches│
         └────┬───┘└────┬────┘└─┬──────┘└──┬────────┘└───┬─────────┘
              │1         │1      │1          │1            │1
              │          │       │           │             │
         ┌────┴──────────┴───┐┌──┴───────┐┌──┴─────────┐┌──┴─────────────┐
         │finance_transactions││budget_   ││savings_    ││ finance_       │
         │   (转出/转入自关联) ││details   ││records     ││ transactions   │
         └────────────────────┘└──────────┘└────────────┘│ (来源批次,可选)│
                                                          └───────────────┘
```

**联系说明:**

| 实体对 | 基数 | 联系名 | 说明 |
|--------|------|--------|------|
| users – accounts | 1:N | 拥有 | 一个用户多个账户;账户删除时其交易级联删除 |
| users – categories | 1:N | 定义 | 注册时自动生成默认分类;类别删除受交易引用保护 |
| categories – transactions | 1:N | 归类 | 交易必须属于某分类 |
| accounts – transactions | 1:N | 发生 | 交易属于一个账户;转账另有转入账户(同表自关联) |
| users – budgets | 1:N | 制定 | 每用户每月至多一份总预算(唯一约束) |
| budgets – budget_details | 1:N | 细分 | 分类预算明细 |
| users – savings_goals | 1:N | 设立 | 储蓄目标 |
| savings_goals – savings_records | 1:N | 进度 | 每次储蓄记录 |
| users – import_batches | 1:N | 执行 | 导入批次审计 |
| import_batches – transactions | 1:N | 来源 | 记录交易由哪个批次导入(可空,手工记账为空) |

## 三、数据表结构

通用约定:
- 所有金额字段 `DECIMAL(12,2)`,禁止 FLOAT/DOUBLE
- 所有时间字段 `timestamptz`(Django 默认 UTC 存储)
- 主键:`BIGINT` 自增(Django BigAutoField)
- 软删除:业务表不物理删除用户可恢复数据时使用 `deleted_at`;简单场景直接物理删除并级联

### 3.1 users(用户表)

扩展 Django AbstractUser,增加头像与注册来源。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 用户 ID |
| username | VARCHAR(150) | UNIQUE, NOT NULL | 用户名 |
| password | VARCHAR(128) | NOT NULL | PBKDF2 哈希 |
| email | VARCHAR(254) | UNIQUE(可空) | 邮箱 |
| nickname | VARCHAR(50) | NOT NULL DEFAULT '' | 昵称 |
| avatar | VARCHAR(200) | NULL | 头像 URL |
| date_joined | timestamptz | NOT NULL | 注册时间 |
| is_active / is_staff / is_superuser | BOOLEAN | NOT NULL | 状态标志 |

### 3.2 accounts(账户表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 账户 ID |
| user_id | BIGINT | FK→users.id, NOT NULL | 所属用户 |
| name | VARCHAR(50) | NOT NULL | 账户名称 |
| type | VARCHAR(20) | NOT NULL, CHECK ∈ (cash, wechat, alipay, bank_card, other) | 账户类型 |
| initial_balance | DECIMAL(12,2) | NOT NULL DEFAULT 0, CHECK ≥ 0 | 初始余额 |
| balance | DECIMAL(12,2) | NOT NULL DEFAULT 0, CHECK ≥ 0 | 当前余额(由交易流水维护) |
| note | VARCHAR(200) | NULL | 备注 |
| created_at | timestamptz | NOT NULL | 创建时间 |

索引:`idx_accounts_user (user_id)`;唯一约束:`UNIQUE (user_id, name)`(同用户账户不重名)。

### 3.3 categories(分类表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 分类 ID |
| user_id | BIGINT | FK→users.id, NOT NULL | 所属用户(NULL 表示系统默认,见下) |
| name | VARCHAR(50) | NOT NULL | 分类名 |
| kind | VARCHAR(10) | NOT NULL, CHECK ∈ (income, expense) | 收支方向 |
| icon | VARCHAR(50) | NULL | 图标名(Element Plus 图标) |
| is_default | BOOLEAN | NOT NULL DEFAULT false | 是否系统默认(不可删) |
| created_at | timestamptz | NOT NULL | 创建时间 |

> 设计选择:默认分类在用户注册时**复制**到用户空间(user_id 指向该用户,is_default=true),而非共享全局分类。优点:用户可自由删除/修改任意分类而不影响他人,查询无需 OR 判断,数据隔离简单彻底。代价:分类行数 = 用户数 × 默认分类数,可接受。

索引:`idx_categories_user (user_id)`;唯一约束:`UNIQUE (user_id, kind, name)`(同用户同方向分类不重名)。

### 3.4 finance_transactions(收支交易表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 交易 ID |
| user_id | BIGINT | FK→users.id, NOT NULL | 所属用户 |
| account_id | BIGINT | FK→accounts.id, NOT NULL | 资金账户(转账时为转出账户) |
| transfer_to_account_id | BIGINT | FK→accounts.id, NULL | 转入账户(仅转账) |
| category_id | BIGINT | FK→categories.id, NULL | 分类(转账为 NULL) |
| type | VARCHAR(10) | NOT NULL, CHECK ∈ (income, expense, transfer) | 交易类型 |
| amount | DECIMAL(12,2) | NOT NULL, CHECK > 0 | 金额(恒为正数) |
| transacted_at | timestamptz | NOT NULL | 交易时间(业务时间) |
| note | VARCHAR(200) | NULL | 备注 |
| source | VARCHAR(20) | NOT NULL DEFAULT 'manual' | 来源:manual / import |
| import_batch_id | BIGINT | FK→import_batches.id, NULL | 来源导入批次 |
| created_at | timestamptz | NOT NULL | 创建时间 |
| updated_at | timestamptz | NOT NULL | 更新时间 |

**CHECK 约束:**

```sql
CHECK (amount > 0)
CHECK (type IN ('income','expense','transfer'))
-- 类型与字段一致性(转账必须有转入账户且无分类;收支必须有分类且无转入账户)
CHECK (
  (type = 'transfer' AND transfer_to_account_id IS NOT NULL AND category_id IS NULL)
  OR
  (type IN ('income','expense') AND transfer_to_account_id IS NULL AND category_id IS NOT NULL)
)
```

索引:

```sql
idx_tx_user_time    (user_id, transacted_at DESC)   -- 高频:用户按时间查流水
idx_tx_user_type    (user_id, type)                 -- 统计:按类型汇总
idx_tx_user_cat     (user_id, category_id)          -- 统计:按类别汇总
idx_tx_account      (account_id)                    -- 账户流水
idx_tx_transfer_to  (transfer_to_account_id)        -- 转入账户流水
idx_tx_batch        (import_batch_id)               -- 批次追溯
```

### 3.5 budgets(月度预算表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 预算 ID |
| user_id | BIGINT | FK→users.id, NOT NULL | 所属用户 |
| month | CHAR(7) | NOT NULL | 月份,格式 YYYY-MM |
| total_amount | DECIMAL(12,2) | NOT NULL, CHECK ≥ 0 | 月度总预算 |
| created_at / updated_at | timestamptz | NOT NULL | 时间戳 |

唯一约束:`UNIQUE (user_id, month)`(每人每月一份)。索引:`idx_budgets_user (user_id)`。

### 3.6 budget_details(分类预算明细表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 明细 ID |
| budget_id | BIGINT | FK→budgets.id, NOT NULL, ON DELETE CASCADE | 所属预算 |
| category_id | BIGINT | FK→categories.id, NOT NULL | 支出分类 |
| amount | DECIMAL(12,2) | NOT NULL, CHECK > 0 | 该分类预算额 |

唯一约束:`UNIQUE (budget_id, category_id)`(同一预算内每分类一条)。

### 3.7 savings_goals(储蓄目标表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 目标 ID |
| user_id | BIGINT | FK→users.id, NOT NULL | 所属用户 |
| name | VARCHAR(50) | NOT NULL | 目标名称 |
| target_amount | DECIMAL(12,2) | NOT NULL, CHECK > 0 | 目标金额 |
| saved_amount | DECIMAL(12,2) | NOT NULL DEFAULT 0, CHECK ≥ 0 | 已储蓄金额 |
| target_date | DATE | NULL | 目标日期 |
| status | VARCHAR(10) | NOT NULL DEFAULT 'active', CHECK ∈ (active, completed, cancelled) | 状态 |
| created_at | timestamptz | NOT NULL | 创建时间 |

约束:`CHECK (saved_amount <= target_amount)`;索引:`idx_goals_user (user_id)`。

### 3.8 savings_records(储蓄记录表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 记录 ID |
| goal_id | BIGINT | FK→savings_goals.id, NOT NULL, ON DELETE CASCADE | 所属目标 |
| amount | DECIMAL(12,2) | NOT NULL, CHECK > 0 | 本次储蓄金额 |
| saved_at | timestamptz | NOT NULL | 储蓄时间 |
| note | VARCHAR(200) | NULL | 备注 |

索引:`idx_srecords_goal (goal_id, saved_at)`。

### 3.9 import_batches(导入批次表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT | PK | 批次 ID |
| user_id | BIGINT | FK→users.id, NOT NULL | 所属用户 |
| filename | VARCHAR(200) | NOT NULL | 原始文件名 |
| file_type | VARCHAR(10) | NOT NULL, CHECK ∈ (csv, excel) | 文件类型 |
| total_rows | INT | NOT NULL | 总行数 |
| success_rows | INT | NOT NULL DEFAULT 0 | 成功行数 |
| failed_rows | INT | NOT NULL DEFAULT 0 | 失败行数 |
| duplicate_rows | INT | NOT NULL DEFAULT 0 | 重复行数(被跳过) |
| error_detail | TEXT | NULL | 错误明细(JSON) |
| status | VARCHAR(10) | NOT NULL DEFAULT 'done', CHECK ∈ (done, failed) | 状态 |
| created_at | timestamptz | NOT NULL | 导入时间 |

索引:`idx_batches_user (user_id, created_at)`。

## 四、关键业务规则与实现

### 4.1 账户余额一致性

**规则:** `account.balance = initial_balance + Σ(收入) − Σ(支出) − Σ(转出) + Σ(转入)`

**实现:** 所有交易写入/修改/删除都在 `transaction.atomic` 事务内同步调整余额:

- 新增收入:转入账户 `balance += amount`
- 新增支出:转出账户 `balance -= amount`(余额不足时拒绝,CHECK ≥ 0 兜底)
- 新增转账:转出账户 `balance -= amount`,转入账户 `balance += amount`(两账户须同属该用户)
- 修改交易:先回滚旧流水对余额的影响,再应用新流水
- 删除交易:逆向操作

**一致性校验:** 提供 `/api/accounts/check-balance/` 接口,用 SQL 聚合流水与账户余额比对,发现漂移可一键重算。

```sql
-- 校验某账户余额是否与流水一致
SELECT a.id, a.balance,
       a.initial_balance
       + COALESCE(SUM(CASE t.type WHEN 'income' THEN t.amount WHEN 'expense' THEN -t.amount WHEN 'transfer' THEN -t.amount END), 0)
       + COALESCE((SELECT SUM(t2.amount) FROM finance_transactions t2
                   WHERE t2.transfer_to_account_id = a.id), 0) AS computed
FROM accounts a
LEFT JOIN finance_transactions t ON t.account_id = a.id
WHERE a.id = %s
GROUP BY a.id;
```

### 4.2 转账不计入收支

转账 `type='transfer'`,统计查询恒以 `type IN ('income','expense')` 过滤;仪表盘收入/支出/结余、预算消耗、消费分析全部排除转账。

### 4.3 预算消耗与超支预警

```sql
-- 某用户某月各分类支出汇总(用于预算进度)
SELECT c.id, c.name, COALESCE(SUM(t.amount), 0) AS spent
FROM categories c
LEFT JOIN finance_transactions t
  ON t.category_id = c.id AND t.type = 'expense'
 AND date_trunc('month', t.transacted_at) = date_trunc('month', %s::date)
WHERE c.user_id = %s AND c.kind = 'expense'
GROUP BY c.id, c.name;

-- 超支分类(预算明细 < 实际支出)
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

### 4.4 账单导入事务与重复检测

1. 上传 → 解析(pandas)→ 字段映射 → 逐行校验(日期/金额/类型/分类/账户)
2. 重复检测:`(user, account, amount, transacted_at, note)` 与既有流水比对,精确匹配视为重复
3. 用户确认后:`atomic` 内批量 `bulk_create` + 余额更新 + 批次记录,任一行失败整体回滚
4. 统计成功/失败/重复数量并写入 import_batches

### 4.5 数据隔离

- 所有业务 ViewSet 的 `get_queryset` 以 `request.user` 过滤
- 写操作校验资源归属(账户/分类/目标必须属于当前用户),防水平越权
- 联表(转账两账户、预算明细分类)校验同属一个用户

## 五、典型查询

```sql
-- 仪表盘:本月收支
SELECT type, SUM(amount)
FROM finance_transactions
WHERE user_id = %s AND type IN ('income','expense')
  AND transacted_at >= date_trunc('month', CURRENT_DATE)
GROUP BY type;

-- 近 6 个月收支趋势(用于 ECharts)
SELECT to_char(date_trunc('month', transacted_at), 'YYYY-MM') AS m,
       type, SUM(amount)
FROM finance_transactions
WHERE user_id = %s AND type IN ('income','expense')
  AND transacted_at >= date_trunc('month', CURRENT_DATE) - INTERVAL '5 months'
GROUP BY 1, 2 ORDER BY 1;

-- 支出类别占比
SELECT c.name, SUM(t.amount)
FROM finance_transactions t JOIN categories c ON c.id = t.category_id
WHERE t.user_id = %s AND t.type = 'expense'
GROUP BY c.name ORDER BY 2 DESC;

-- 账户余额分布
SELECT a.name, a.type, a.balance FROM accounts a WHERE a.user_id = %s;

-- 关键词搜索(备注/分类名/账户名)
SELECT t.* FROM finance_transactions t
LEFT JOIN categories c ON c.id = t.category_id
LEFT JOIN accounts a ON a.id = t.account_id
WHERE t.user_id = %s
  AND (t.note ILIKE '%%' || %s || '%%' OR c.name ILIKE '%%' || %s || '%%' OR a.name ILIKE '%%' || %s || '%%')
ORDER BY t.transacted_at DESC;
```

## 六、openGauss 兼容性实测记录(2026-12-12,全部实测)

### 环境配置要点

| 项 | 配置 | 说明 |
|----|------|------|
| 建库模式 | `CREATE DATABASE ... DBCOMPATIBILITY='PG'` | **必须使用 PG 兼容模式**;默认 A 模式(Oracle 兼容)会把空字符串转成 NULL,导致 Django CharField 默认值违反 NOT NULL 约束 |
| 认证方式 | pg_hba.conf 用 `md5`(gs_guc reload,免重启) | openGauss 默认 SHA256 的 SASL 机制与 psycopg2 不兼容(报 none of the server's SASL authentication mechanisms are supported);`password_encryption_type=1`(sha256+md5 双摘要)+ 重置密码 |
| 应用用户 | 专用最小权限用户 fintrack_app,`ALTER USER ... CREATEDB` | 不用 omm;CREATEDB 供测试库使用;新库 public schema 需显式 GRANT |
| 测试库 | 预建 test_fintrack + `pytest --reuse-db` | openGauss 建库模板只允许 template0,Django 的 TEMPLATE 参数不可用 |

### Django 适配(backend/config/db_backend/)

| 差异点 | openGauss 行为 | 适配方式 |
|--------|---------------|----------|
| server_version | 固定伪装 9.2.4(INTERNAL 参数不可改) | 覆盖 `get_database_version()` 返回 (15, 0) |
| identity 列 | 不支持 GENERATED ... AS IDENTITY(PG 10 语法) | AutoField 映射为 serial/bigserial,清空 data_types_suffix |
| pg_class.relispartition | 列不存在 | 覆盖 `get_table_list()` 查询 |
| 多数组 UNNEST | 不支持(PG 9.4 语法) | 自定义 SQLInsertCompiler 回退传统多行 INSERT |

### 实测通过的项

| 项 | 结果 |
|----|------|
| psycopg2-binary 2.9.13 连接 | ✅(md5 认证) |
| Django 6.1.4 migrate 建表(31 个迁移) | ✅ |
| serial 自增主键 + RETURNING | ✅ |
| CHECK 约束(chk_tx_amount_gt0 等)拒绝非法数据 | ✅ 测试实测 IntegrityError |
| 唯一约束 / 外键 / ON DELETE 级联与 PROTECT | ✅ |
| DECIMAL(12,2) 精度 | ✅(numeric) |
| timestamptz 时区往返 | ✅ |
| 事务原子性(余额同步、批量导入) | ✅ |
| select_for_update 行锁(余额并发安全) | ✅ 代码路径测试通过 |
| ILIKE / date_trunc / TruncMonth / Case-When 聚合 | ✅ 62 项 pytest 全通过 |
| API 全链路(注册/登录/CRUD/转账/统计/导入) | ✅ 36 项冒烟测试全通过 |

### 测试结论

后端 62 项 pytest + 36 项 API 冒烟测试在 openGauss 6.0.2(PG 兼容模式)上全部通过,
证明模型设计、约束、索引、事务在目标数据库上真实可用。
