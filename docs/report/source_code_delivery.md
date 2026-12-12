# 源代码交付说明(实验报告材料)

> 生成日期:2026-12-12

## 一、源代码托管方式

项目源代码托管于 **GitHub 公共仓库**,同时可在任意网盘上传项目压缩包作为备份(导出时排除 `.git`、`node_modules`、`backend/venv` 等,见第五节)。

| 项 | 内容 |
|----|------|
| 仓库名称 | FinTrack-Personal-Finance-System |
| 仓库简介 | 基于 Vue 3、Django REST Framework 和 openGauss 的大学生个人财务管理与消费分析系统,支持多账户收支管理、预算管理、消费分析和 CSV/Excel 账单导入,采用 Docker 容器化部署 |
| 仓库链接 | **https://github.com/1131DNA/FinTrack-Personal-Finance-System**(2026-12-12 已发布) |
| 分支 | master |
| 许可证 | 暂无(课程项目,如需要可加 MIT) |

> ⚠️ 发布前必须确认:仓库历史无密码/密钥(已检查通过),`.env` 未入库(已检查通过)。

## 二、仓库目录结构

```
FinTrack-Personal-Finance-System/
├── frontend/                    # Vue 3 前端工程(完整源码)
│   ├── src/
│   │   ├── api/                 # Axios 封装与 API 定义
│   │   ├── layouts/             # 主布局(侧边栏+顶栏)
│   │   ├── router/              # 路由与登录守卫
│   │   ├── stores/              # Pinia 状态(auth)
│   │   ├── styles/              # 全局样式
│   │   └── views/               # 11 个页面组件
│   ├── index.html
│   ├── package.json / package-lock.json
│   └── vite.config.js           # 含 /api 开发代理
├── backend/                     # Django 后端工程(完整源码)
│   ├── config/                  # 项目配置(settings/urls/异常处理)
│   │   ├── db_backend/          # openGauss 兼容层(课程亮点)
│   │   └── money.py             # 金额格式化工具
│   ├── apps/                    # 8 个业务应用
│   │   ├── users/               # 用户与认证(JWT)
│   │   ├── accounts/            # 账户(余额一致性校验/重算)
│   │   ├── categories/          # 收支分类(默认分类自动生成)
│   │   ├── transactions/        # 交易(转账/余额同步/筛选)
│   │   ├── budgets/             # 预算(进度/超支预警)
│   │   ├── savings/             # 储蓄目标与记录
│   │   ├── imports/             # 账单导入(解析/重复检测/事务)
│   │   └── analytics/           # 统计与仪表盘
│   ├── tests/                   # 62 项 pytest 测试
│   ├── manage.py
│   ├── pytest.ini
│   └── requirements.txt         # 依赖清单(版本锁定)
├── deployment/                  # Docker 部署
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   ├── docker-compose.yml
│   └── nginx.conf
├── examples/                    # 示例账单(微信 CSV + 支付宝 Excel)
├── docs/                        # 项目文档
│   ├── 部署说明.md
│   ├── 测试记录.md
│   └── report/
│       └── source_code_delivery.md   # 本文件
├── scripts/
│   └── smoke_test.py            # 36 项 API 冒烟测试脚本
├── .env.example                 # 环境变量模板(不含真实密码)
├── .gitignore / .dockerignore
├── README.md                    # 项目说明
├── PROJECT_PLAN.md              # 开发计划与进度
├── DATABASE_DESIGN.md           # 数据库设计(含 openGauss 兼容性实测记录)
└── CLAUDE.md
```

## 三、源代码包含内容清单

| 要求项 | 位置 | 状态 |
|--------|------|------|
| Vue 前端完整源码 | frontend/ | ✅ 24 个文件 |
| Django 后端完整源码 | backend/ | ✅ |
| 数据库模型与迁移文件 | backend/apps/*/models.py、migrations/ | ✅ 31 个迁移 |
| 初始化脚本 | 见 docs/部署说明.md 第二节(建库/建用户 SQL) | ✅ |
| Dockerfile | deployment/Dockerfile.backend、Dockerfile.frontend | ✅ |
| docker-compose.yml | deployment/docker-compose.yml | ✅ |
| Nginx 配置 | deployment/nginx.conf | ✅ |
| .env.example | 根目录 | ✅ 仅占位符 |
| README.md | 根目录 | ✅ |
| 数据库设计文档 | DATABASE_DESIGN.md | ✅ 含 E-R/表结构/约束/SQL/兼容性实测 |
| 部署文档 | docs/部署说明.md | ✅ |
| 测试文档 | docs/测试记录.md | ✅ 108 项测试明细与 18 个问题清单 |
| 示例账单文件 | examples/ | ✅ 微信 CSV + 支付宝 Excel |

**已排除的内容**:node_modules、backend/venv、__pycache__、.pytest_cache、db.sqlite3、UI 测试截图、.env(真实密码)、开发指导.md(个人指令)。

## 四、Docker 部署文件说明

| 文件 | 作用 |
|------|------|
| Dockerfile.backend | python:3.13-slim 基础镜像,安装 requirements.txt,启动时自动执行 `migrate`,gunicorn 监听 8000 |
| Dockerfile.frontend | 多阶段构建:node:20-alpine 执行 `npm run build` → nginx:1.27-alpine 托管静态资源 |
| nginx.conf | 静态资源 + history 路由回退 + `/api` 反向代理到 backend:8000(上传限 20MB) |
| docker-compose.yml | backend(healthcheck + restart)+ frontend(8080:80,depends_on healthy);数据库**不在 Compose 中**,通过 .env 直连外部 openGauss |
| .dockerignore | 排除 .git/node_modules/venv/.env 等 |

**数据库连接方式**:openGauss 位于 openEuler 虚拟机 192.168.100.31:26000,不容器化;容器通过 bridge 网络访问局域网数据库,连接参数全部来自 .env 环境变量(DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD)。详见 docs/部署说明.md。

**持久化说明**:数据库持久化由虚拟机 openGauss 实例自身保证;应用容器为无状态设计(账单文件流式解析不落盘),无需数据卷。

## 五、项目获取方式

### 方式一:Git 克隆(推荐,报告填写此方式)

```bash
git clone <GitHub 仓库链接>
cd FinTrack-Personal-Finance-System
```

### 方式二:网盘压缩包

在项目根目录执行导出(排除依赖与缓存):

```bash
git archive --format=zip HEAD -o FinTrack-source.zip
```

`git archive` 导出的即是仓库全部源码,不含任何被 .gitignore 排除的文件。

## 六、项目运行方法

### 本地开发(Windows)

```bash
# 后端(先复制 .env.example 为 .env 并填写数据库连接)
cd backend
python -m venv venv
venv/Scripts/pip install -r requirements.txt
venv/Scripts/python manage.py migrate
venv/Scripts/python manage.py runserver 0.0.0.0:8000

# 前端(另开终端)
cd frontend
npm install
npm run dev        # http://localhost:5173
```

### Docker 部署(需先准备 openGauss 与 .env,见 docs/部署说明.md)

```bash
docker compose -f deployment/docker-compose.yml up -d --build
# 访问 http://localhost:8080
```

## 七、实验报告中如何填写仓库链接

在实验报告「源代码」相关章节填写:

> 项目源代码托管于 GitHub:<https://github.com/<你的用户名>/FinTrack-Personal-Finance-System>(发布后替换为真实地址)

如课程要求网盘链接,将第五节方式二导出的 `FinTrack-source.zip` 上传网盘后附分享链接即可(压缩包与 GitHub 内容一致)。

## 八、建议截图证明的内容(实验报告配图)

| 截图 | 位置 |
|------|------|
| GitHub 仓库主页(文件列表 + 简介) | 发布后截取 |
| 本地运行效果:登录页/首页(预算仪表盘)/交易记录/消费分析 | http://localhost:5173 |
| 数据库表结构(证明建表成功) | gsql 执行 `\dt` |
| openGauss 版本 | gsql 执行 `SELECT opengauss_version();` |
| pytest 测试全通过 | `cd backend && venv/Scripts/python.exe -m pytest` 结尾输出 |
| Docker 镜像构建成功 | `docker compose -f deployment/docker-compose.yml build` 结尾输出 |
| Docker 容器运行状态 | `docker compose -f deployment/docker-compose.yml ps` |
| 容器化访问效果 | 浏览器打开 http://localhost:8080 |

## 九、发布前检查结果(2026-12-12)

| 检查项 | 结果 |
|--------|------|
| Git 已初始化 | ✅ 本地仓库,7 次提交 |
| 密码/密钥入库检查 | ✅ 全历史扫描无命中(.env 从未提交) |
| .env.example 仅占位符 | ✅ |
| .gitignore 覆盖 | ✅ venv/node_modules/__pycache__/sqlite/截图/个人文件 |
| Docker 镜像构建 | ✅ 实测通过(2026-12-12) |
| Docker 容器启动(Nginx 反代 + 登录全流程) | ✅ 实测通过(2026-12-12,SQLite 模式) |
| Docker + openGauss 组合实测 | ✅ 实测通过(2026-12-12:容器迁移连接 openGauss、healthcheck healthy、注册用户真实落库 openGauss) |
| GitHub 发布 | ✅ 已发布(2026-12-12,见上方链接) |
