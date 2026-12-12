# 系统设计(实验报告材料)

> 内容与真实代码一致:前端 frontend/(Vue 3),后端 backend/(Django 6.1.4 + DRF),数据库 openGauss 6.0.2。

## 一、技术架构

前后端分离 + 单体后端架构:

```
┌─────────────────────────── 浏览器 ───────────────────────────┐
│  Vue 3 SPA(Element Plus UI + ECharts 图表)                  │
│  状态管理:Pinia(auth)  路由:Vue Router(登录守卫)            │
│  网络:Axios(拦截器自动附带 JWT、401 自动刷新/登出)           │
└──────────────────────────┬───────────────────────────────────┘
                           │ REST API(JSON)+ JWT Bearer
┌──────────────────────────▼───────────────────────────────────┐
│  Django 6.1.4 + Django REST Framework 3.18                  │
│  认证:SimpleJWT(access 2h / refresh 7d,localStorage 存储)   │
│  业务应用:users/accounts/categories/transactions/            │
│           budgets/savings/imports/analytics                 │
│  兼容层:config/db_backend(openGauss 适配,4 处)              │
└──────────────────────────┬───────────────────────────────────┘
                           │ psycopg2-binary 2.9.13(md5 认证)
                    ┌──────▼───────┐
                    │ openGauss    │ 6.0.2
                    │ 6.0.2        │ openEuler 虚拟机
                    │ DBCOMPATIBILITY='PG'│ 192.168.100.31:26000
                    └──────────────┘
```

部署形态(两种,均实测):

| 形态 | 前端 | 后端 | 数据库 |
|------|------|------|--------|
| 开发 | Vite dev server :5173(/api 代理到 8000) | runserver :8000 | 远程 openGauss |
| 生产 | Nginx 容器 :8080(静态资源 + /api 反代) | gunicorn 容器 :8000 | 远程 openGauss(不容器化) |

技术选型明细:

| 层 | 组件 | 版本 |
|----|------|------|
| 前端 | Vue / Vite / Element Plus / Vue Router / Pinia / Axios / ECharts | 3.5 / 6.4 / 2.14 / 4.6 / 4.1 / 1.22 / 6.1 |
| 后端 | Python / Django / DRF / SimpleJWT / psycopg2 / pandas / openpyxl / gunicorn | 3.13.9 / 6.1.4 / 3.18.3 / 5.5.1 / 2.9.13 / 3.1.2 / 3.1.5 / 23.0 |
| 数据库 | openGauss | 6.0.2(PG 兼容模式) |
| 部署 | Docker / Docker Compose / Nginx | 29.2 / v2 / 1.27-alpine |

## 二、前后端交互流程

1. **认证流程**:注册(POST /api/auth/register/,后端自动创建 12 个默认分类)→ 登录(POST /api/auth/token/,返回 access/refresh + 用户信息)→ 前端存 localStorage → Axios 拦截器自动附加 `Authorization: Bearer` → access 过期(401)自动用 refresh 换取新 token,失败则登出。
2. **数据流**:页面 onMounted 并行请求多个 API → 后端按 `request.user` 过滤查询 → JSON 返回 → Element Plus 表格/卡片渲染、ECharts 图表渲染。
3. **写操作**:表单校验(前端 Element Plus 规则)→ POST/PATCH/DELETE → 后端 serializer 二次校验(资源归属、约束)→ 事务内写库并同步余额 → 成功提示(ElMessage)并刷新列表。
4. **分页**:交易列表、导入批次走 DRF 分页(每页 20);账户/分类/预算/储蓄目标数量少,不分页。

## 三、系统功能模块

| 模块 | 页面 | 核心功能(均已实现并验证) |
|------|------|--------------------------|
| 用户管理 | 登录/注册/个人设置 | 注册(自动建默认分类)、登录(JWT)、退出、改昵称邮箱、改密码 |
| 首页 | DashboardView | 总资产/月收支/月结余卡片、预算环形仪表盘+分类支出百分比、近 6 月收支趋势图、本月支出占比饼图、最近交易 |
| 账户管理 | AccountsView | 5 类账户 CRUD、余额实时计算、余额一致性校验(check-balance)与一键重算(recalculate) |
| 交易记录 | TransactionsView | 收入/支出/转账三种类型、多条件筛选(类型/账户/分类/日期区间/金额区间/关键词)、分页、修改删除自动回滚余额 |
| 分类管理 | CategoriesView | 收入/支出分类双表、自定义分类、默认分类保护、有交易分类禁删(PROTECT) |
| 预算管理 | BudgetsView | 月度总预算+分类明细、进度条、超支预警(总+分类) |
| 消费分析 | AnalyticsView | 6 图联动:收支趋势/类别占比/月度对比/账户分布/类别排行/结余趋势,月份筛选 |
| 账单导入 | ImportView | CSV/Excel 上传、微信/支付宝模板自动检测、自定义字段映射、逐行校验预览、重复检测、事务化批量导入、批次历史 |
| 储蓄目标 | SavingsView | 目标 CRUD、进度条、储蓄记录增删(累加/回退、达标自动完成) |

## 四、项目目录结构

```
FinTrack/
├── frontend/                  # Vue 3 前端
│   ├── src/
│   │   ├── api/               # request.js(Axios 封装+JWT 拦截)+ index.js(API 定义)
│   │   ├── layouts/MainLayout.vue   # 侧边栏+顶栏+主内容
│   │   ├── router/index.js    # 路由表+登录守卫
│   │   ├── stores/auth.js     # Pinia 认证状态(localStorage 持久化)
│   │   ├── styles/index.css   # 全局样式(SaaS 风格变量)
│   │   └── views/             # 11 个页面组件
│   ├── vite.config.js         # dev 代理 /api → 127.0.0.1:8000
│   └── package.json
├── backend/                   # Django 后端
│   ├── config/                # settings/urls/异常处理/金额格式化
│   │   └── db_backend/        # openGauss 兼容层(base.py/compiler.py)
│   ├── apps/                  # 8 个业务应用(users/accounts/categories/
│   │                          #   transactions/budgets/savings/imports/analytics)
│   │   └── */migrations/      # 31 个迁移文件
│   ├── tests/                 # 62 项 pytest(conftest 夹具)
│   ├── ui_test.py             # 10 项 Playwright UI 端到端测试
│   ├── manage.py / pytest.ini / requirements.txt
├── deployment/                # Dockerfile×2、docker-compose.yml、nginx.conf
├── examples/                  # 示例账单(微信 CSV + 支付宝 Excel)
├── docs/                      # 部署说明/测试记录/report 报告材料
├── scripts/smoke_test.py      # 36 项 API 冒烟测试
├── .env.example / .gitignore / .dockerignore
├── README.md / DATABASE_DESIGN.md / PROJECT_PLAN.md / CLAUDE.md
```

## 五、关键业务流程

### 5.1 记账与余额同步(核心业务)

```
新增交易请求 → serializer 校验(类型/分类方向/资源归属)
  → transaction.atomic:
      SELECT ... FOR UPDATE 锁定账户行(防并发)
      转账/支出校验余额充足
      插入 finance_transactions
      apply_balance_change(+1):
        收入: 账户.balance += amount
        支出: 账户.balance -= amount
        转账: 转出账户 -= amount,转入账户 += amount
修改交易 → 事务内:先回滚旧流水(-1),再应用新流水(+1)
删除交易 → 事务内:回滚对余额的影响,再删除
```

### 5.2 账单导入(特色功能)

```
上传文件(CSV/Excel)→ pandas 解析
  → 自适应扫描 0-20 行定位表头(微信账单前置 16 行说明)
  → 模板自动检测(微信/支付宝,按列名特征打分)或用户自定义映射
  → 逐行校验(日期 8 种格式/金额清洗/类型/分类兜底:映射匹配→默认分类→"其他收入/其他支出")
  → 重复检测(账户+金额+时间+备注 与既有流水比对,标记疑似重复)
  → 用户勾选确认
  → 单事务批量写入(逐行 try:失败行记录不影响其他行;库内二次重复检测跳过)
  → 余额同步 + 批次统计(success/failed/duplicate)写入 import_batches
```

### 5.3 预算进度与超支预警

```
创建预算(月+总额+分类明细,每人每月唯一)
  → 按 (type='expense' AND 本月) 聚合支出
  → 总进度 = 已用/总额;分类进度 = 分类支出/分类预算
  → over 标记(总/分类)驱动前端红色预警与仪表盘环形图
```

### 5.4 数据隔离机制

所有 ViewSet 的 `get_queryset()` 以 `request.user` 过滤;写操作在 serializer 校验资源归属(账户/分类/目标必须属于当前用户,转账两账户同属一人),跨用户访问返回 404/400。已由隔离测试覆盖(见 test_cases.md 编号 T-032~T-036)。

## 六、数据库访问流程

```
前端 Axios(/api/...) → Vite 代理或 Nginx 反代 → Django URL 路由
  → DRF ViewSet(认证:JWT → request.user;权限:IsAuthenticated)
  → get_queryset(user 过滤) → ORM 查询(select_related 预加载/Subquery 计数/条件聚合)
  → psycopg2 → openGauss(md5 认证,PG 兼容模式)
  → serializer 序列化 → JSON 响应(金额统一 2 位小数字符串,config/money.py fmt)
```

## 七、Docker 部署架构

```
docker compose -f deployment/docker-compose.yml up -d --build

[frontend 容器]  nginx:1.27-alpine(多阶段:node:20 构建 → nginx 托管)
    :8080 → 静态资源(history 路由回退)+ /api 反代到 backend:8000
[backend 容器]   python:3.13-slim(gunicorn 2 workers)
    启动时自动 python manage.py migrate
    healthcheck:/admin/login/(200 即健康),frontend depends_on healthy
[数据库]  openGauss 在虚拟机,不容器化
    连接参数全部来自 .env(DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD)
    容器 bridge 网络直连局域网数据库(实测通过)
```
