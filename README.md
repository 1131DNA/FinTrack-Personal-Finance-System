# FinTrack 个人财务管理与消费分析系统

面向大学生的个人财务管理 Web 应用,前后端分离架构,后端数据库使用国产数据库 **openGauss 6.0.2**。大学数据库课程项目。

## 功能特性

- 用户注册 / 登录 / 个人信息管理(JWT 认证,多用户数据隔离)
- 仪表盘:总资产、本月收支、结余、预算进度、最近交易、趋势图、类别占比
- 账户管理:现金 / 微信 / 支付宝 / 银行卡 / 其他,余额实时计算
- 收支管理:收入 / 支出 / 转账(转账不计入收支统计),多条件筛选与搜索
- 分类管理:内置默认分类 + 用户自定义
- 预算管理:月度总预算与分类预算,使用进度与超支预警
- 消费分析:ECharts 多维图表(收支趋势、类别占比、月度对比、账户分布、结余趋势)
- 账单导入:CSV / Excel 上传 → 字段映射 → 校验预览 → 重复检测 → 事务化批量导入 → 批次记录
- 储蓄目标:目标金额、进度记录、完成率

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3、Vite、Element Plus、Vue Router、Pinia、Axios、ECharts |
| 后端 | Python、Django、Django REST Framework、SimpleJWT |
| 数据库 | openGauss 6.0.2(兼容 PostgreSQL 协议,psycopg2 驱动) |
| 部署 | Docker、Docker Compose、Nginx |

## 目录结构

```
FinTrack/
├── frontend/          # Vue 3 前端工程
├── backend/           # Django 后端工程
├── deployment/        # Docker/Nginx 部署配置
├── docs/              # 项目文档(测试记录、部署说明等)
├── scripts/           # 辅助脚本
├── .env.example       # 环境变量模板(复制为 .env 使用)
├── PROJECT_PLAN.md    # 开发计划与进度
├── DATABASE_DESIGN.md # 数据库设计文档
└── CLAUDE.md          # 协作说明
```

## 快速开始(开发模式)

### 前置条件

- Python 3.11+(本项目使用 `backend/venv`)
- Node.js 18+
- openGauss 6.0.2(远程 192.168.100.31:26000;网络不通时可先用本地 SQLite 开发)

### 后端

```bash
cd backend
# 首次:创建 .env(参考项目根目录 .env.example,含数据库连接与密钥)
venv/Scripts/python.exe manage.py migrate
venv/Scripts/python.exe manage.py runserver 0.0.0.0:8000
```

### 前端

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173,已配置代理转发 /api 到后端
```

## 部署

见 `deployment/` 目录与 `docs/部署说明.md`。

## 安全说明

- 数据库密码、Django SECRET_KEY 等机密仅存放于 `.env`,禁止提交 Git。
- openGauss 应用连接使用专用最小权限用户 `fintrack_app`,不使用超级用户 omm。
- 用户密码使用 Django PBKDF2 哈希存储。

## 文档索引

- [数据库设计](DATABASE_DESIGN.md)
- [开发计划](PROJECT_PLAN.md)
- 测试记录:docs/测试记录.md
- 部署说明:docs/部署说明.md
