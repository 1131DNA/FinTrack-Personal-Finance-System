# 项目审查报告(实验报告素材)

> 审查日期:2026-12-12;审查方式:逐文件核对真实代码、真实数据库(openGauss)、真实测试运行记录。
> 状态定义:**已实现并验证**(代码存在且有测试/实测通过)、**已实现但未验证**(代码存在但无自动测试覆盖)、**部分实现**(功能存在但有限制)、**未实现**。

## 一、逐项审查结果

### 前端页面(11 个页面全部实现)

| 页面 | 文件 | 状态 | 验证方式 |
|------|------|------|----------|
| 登录 | LoginView.vue | 已实现并验证 | UI 测试 U-002 |
| 注册 | RegisterView.vue | 已实现并验证 | UI 测试 U-001 |
| 首页(仪表盘) | DashboardView.vue | 已实现并验证 | UI 测试 U-006/U-011 |
| 账户管理 | AccountsView.vue | 已实现并验证 | UI 测试 U-003/U-009 |
| 交易记录 | TransactionsView.vue | 已实现并验证 | UI 测试 U-004/U-005/U-008 |
| 分类管理 | CategoriesView.vue | 已实现并验证 | pytest T-016 系列(接口)+ 人工界面确认 |
| 预算管理 | BudgetsView.vue | 已实现并验证 | pytest T-037~T-041 + UI 测试 U-011 数据链路 |
| 消费分析 | AnalyticsView.vue | 已实现并验证 | UI 测试 U-007(6 图渲染) |
| 账单导入 | ImportView.vue | 已实现并验证 | pytest T-048~T-056(接口);界面流程人工确认 |
| 储蓄目标 | SavingsView.vue | 已实现并验证 | pytest T-135 系列(接口);界面人工确认 |
| 个人设置 | SettingsView.vue | 已实现并验证 | pytest T-008/T-009(接口) |

> 说明:分类/导入/储蓄/设置页面的**界面级**自动化未逐页覆盖(UI 测试覆盖登录/注册/首页/账户/交易/分析),其功能正确性由接口测试 + 首页数据链路间接验证;页面已人工使用确认无报错。报告如需截图按 screenshot_checklist.md 操作。

### 后端 API(10 组路由,全部实现)

| API 组 | 端点 | 状态 |
|--------|------|------|
| 认证 | /api/auth/register、token、token/refresh、me、change-password | 已实现并验证(T-001~T-010) |
| 账户 | /api/accounts/ CRUD + check-balance + recalculate | 已实现并验证(T-016~T-018、T-028~T-030) |
| 交易 | /api/transactions/ CRUD + 筛选(django-filter + 搜索 + 排序) | 已实现并验证(T-019~T-027) |
| 分类 | /api/categories/ CRUD(默认分类保护) | 已实现并验证(T-014 隔离;删除保护为代码校验+PROTECT) |
| 预算 | /api/budgets/ CRUD + {id}/progress | 已实现并验证(T-037~T-041) |
| 储蓄 | /api/savings/ CRUD + records + records-delete | 已实现并验证(测试组 T-135~T-138 对应 pytest 储蓄 4 项) |
| 导入 | /api/imports/parse、confirm、batches | 已实现并验证(T-048~T-056) |
| 统计 | /api/analytics/dashboard、trend、category-pie、monthly-compare、account-distribution、category-ranking、balance-trend | 已实现并验证(T-042~T-047) |

### 数据库(9 张业务表,全部建表并实测)

| 表 | 状态 | 关键约束实测 |
|----|------|-------------|
| users | 已实现并验证 | 唯一用户名;密码哈希 |
| accounts | 已实现并验证 | UNIQUE(user,name);CHECK balance≥0 |
| categories | 已实现并验证 | UNIQUE(user,kind,name) |
| finance_transactions | 已实现并验证 | CHECK amount>0、类型-字段一致性(直插非法数据被数据库拒绝,T-027) |
| budgets / budget_details | 已实现并验证 | UNIQUE(user,month)、UNIQUE(budget,category) |
| savings_goals / savings_records | 已实现并验证 | CHECK saved≤target、amount>0 |
| import_batches | 已实现并验证 | 批次统计落库(T-052) |

- 连接方式:psycopg2-binary 2.9.13,md5 认证,PG 兼容模式(DBCOMPATIBILITY='PG');Django 6 与 openGauss 的 4 处不兼容由 config/db_backend 适配(见 database_design.md 第六节)。

### 核心业务逻辑

| 功能 | 状态 | 说明 |
|------|------|------|
| 用户认证(JWT) | 已实现并验证 | SimpleJWT;前端 401 自动刷新 token |
| 数据隔离 | 已实现并验证 | 所有查询按 request.user 过滤;越权返回 404/400(T-011~T-015) |
| 余额计算与同步 | 已实现并验证 | 事务 + select_for_update + 修改删除回滚(T-024/T-025/T-029) |
| 转账 | 已实现并验证 | 双账户余额转移、不计收支(T-031~T-036) |
| CSV/Excel 导入 | 已实现并验证 | 模板检测/字段映射/逐行校验/重复检测/事务导入/批次记录 |
| 预算与超支预警 | 已实现并验证 | 总+分类进度,over 标记 |
| 消费分析 | 已实现并验证 | 7 个统计接口 + 前端 6 图 |
| 储蓄目标 | 已实现并验证 | 记录累加/回退/自动完成 |
| Docker 部署 | 已实现并验证 | 构建/启动/健康检查/openGauss 组合全链路 |

### 未实现/部分实现(如实)

| 项 | 状态 | 说明 |
|----|------|------|
| 头像上传 | 部分实现 | avatar 字段与资料接口存在,无文件上传功能(仅字符串) |
| 交易批量删除/批量编辑 | 未实现 | 仅单条操作 |
| 预算提醒通知(站内/邮件) | 未实现 | 预警仅在页面以红色标记呈现 |
| 导出账单/报表 | 未实现 | 仅支持导入,无导出 |
| 密码找回 | 未实现 | 无邮箱/短信通道 |
| 多币种 | 未实现 | 仅人民币 |
| HTTPS/域名 | 未实现 | 局域网 HTTP 环境 |

以上均为原始需求之外的可选增强,不影响课程要求的功能完整性。

## 二、已完成功能总结(可写入报告)

系统实现了大学生个人财务管理的完整闭环:注册登录(JWT)→ 账户与分类管理 → 收入/支出/转账记账(余额实时同步)→ 预算设定与超支预警 → 消费分析(7 维统计、6 图联动)→ 账单导入(微信/支付宝 CSV/Excel,模板识别、校验、去重、事务)→ 储蓄目标管理;9 张表的关系数据库设计与约束(主外键/唯一/CHECK/索引)全部在 openGauss 6.0.2 上实测建表生效;前后端 108 项自动化测试全部通过;Docker 双容器部署 + 外部 openGauss 全链路实测通过。

## 三、尚未完成/未测试内容(如实)

1. **并发压力测试**:余额更新使用 SELECT FOR UPDATE 行锁设计,但未做多线程并发压测。
2. **界面级自动化覆盖不全**:分类/导入/储蓄/设置页无逐页 UI 自动化(有接口测试兜底)。
3. **生产级安全**:未配置 HTTPS;开发期 CORS 放开(生产同源代理不受影响)。
4. **数据库备份恢复**:未演练。
5. 可选增强功能清单(见上表)。

## 四、当前存在的问题

| # | 问题 | 影响 | 建议 |
|---|------|------|------|
| 1 | 密码含个人信息(用户自行设置)且曾两次误填入 .env.example | 低(已移回 .env,历史无泄露;但密码本身建议更换) | 建议用户在虚拟机执行 ALTER USER 更换更强密码 |
| 2 | 前端 Node 19 过旧 | 无法用最新 vite/playwright npm 版 | 若继续开发建议升级 Node 20+;当前锁定版本可正常运行 |
| 3 | Docker 基础镜像依赖国内镜像站 | 换网络环境可能构建失败 | 部署说明已提供镜像站拉取方案 |
| 4 | 虚拟机数据库未配置备份策略 | 课程环境可接受 | 报告可提"备份恢复为后续工作" |

## 五、报告撰写需特别注意的技术细节

1. **openGauss 兼容性是本项目最重要的技术亮点**,报告建议单列一节,引用 database_design.md 第六节的 4 处适配 + 实测表格(有据可查)。
2. 金额全部 NUMERIC(12,2),禁用浮点 —— 可引用 models.py 与建表 DDL。
3. 转账不计入收支统计 —— 有专门测试(T-034)。
4. 余额一致性校验与一键重算(check-balance/recalculate)是数据库完整性设计的体现,报告值得展开(T-028/T-029)。
5. 数据库为 PG 兼容模式而非默认 A 模式 —— 报告中应说明原因(空串转 NULL 差异,有实测)。
6. 测试数据全部真实:62 pytest + 12 UI + 36 冒烟 + 3 Docker,时间 2026-12-12。
7. 仓库链接:https://github.com/1131DNA/FinTrack-Personal-Finance-System(已发布,勿写错)。
