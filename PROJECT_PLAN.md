# FinTrack 项目开发计划

> 最后更新:2026-12-12

## 项目定位

面向大学生的个人财务管理与消费分析 Web 应用(大学数据库课程项目)。核心目标是充分体现关系数据库设计、SQL、事务、约束、索引与数据访问能力,同时保证真实可用。

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + Vite + JavaScript + Element Plus + Vue Router + Pinia + Axios + ECharts |
| 后端 | Python 3.13 + Django + DRF + SimpleJWT + psycopg2-binary + pandas/openpyxl |
| 数据库 | openGauss 6.0.2(openEuler 虚拟机 192.168.100.31:26000) |
| 部署 | Docker + Docker Compose + Nginx(数据库保留在虚拟机,不容器化) |

## 阶段计划与进度

### 阶段一:环境检查与项目初始化 — ✅ 完成(2026-12-12)

- [x] Windows 环境检查:Node v19.1.0、npm 8.19.3、Git 2.53.0、Docker 29.2.1
- [x] Python 检查:使用 anaconda3 的 Python 3.13.9(py 启动器因中文路径异常,直接使用完整路径)
- [x] 网络检查:ping 192.168.100.31 通(1ms);**TCP 26000 不通**,SSH 22 通
- [x] 目录结构、Git 仓库、.gitignore、.env.example、基础文档
- [x] 前后端工程脚手架与依赖安装

**⏳ 需要用户操作(仅一项,最少指令):**
在 openEuler 虚拟机中放行 26000 端口(数据库已监听该地址,26000 不通的原因为防火墙):

```bash
sudo firewall-cmd --zone=public --add-port=26000/tcp --permanent && sudo firewall-cmd --reload
```

执行后本机可用 `powershell -NoProfile -Command "Test-NetConnection -ComputerName 192.168.100.31 -Port 26000"` 验证。
**在该步骤完成前,后端将使用本地 SQLite 进行模型/API 开发与测试**(Django ORM 层与数据库解耦,后续一键切换 openGauss)。

### 阶段二:数据库设计与后端 — ✅ 基本完成(openGauss 实测待端口放行)

- [x] 数据库设计(DATABASE_DESIGN.md)
- [x] Django 数据模型与迁移
- [x] 用户认证(JWT)、注册登录
- [x] 账户/交易/分类/预算/储蓄目标/账单导入 API
- [x] 自动化测试(62 项 pytest 全部通过)
- [ ] 连接 openGauss 实测:驱动、迁移、事务、约束兼容性(⏳ 待用户放行 26000 端口)
- [ ] 在 openGauss 中创建 fintrack 库与 fintrack_app 专用用户(需用户配合)

### 阶段三:前端开发 — ✅ 完成

- [x] 整体布局(侧边栏导航 + 顶栏 + 主内容区)
- [x] 登录/注册页
- [x] 仪表盘(统计卡片、趋势图、类别占比、最近交易、预算进度)
- [x] 账户管理、交易记录(筛选/搜索/分页)、分类管理
- [x] 预算管理、消费分析(ECharts)、账单导入(预览/确认)、储蓄目标、个人设置
- [x] 前后端联调(Playwright UI 端到端 10/10 通过)

### 阶段四:特色功能 — ✅ 完成

- [x] CSV/Excel 账单导入(字段映射、校验、重复检测、事务、批次记录)
- [x] 消费分析图表(6 图联动 + 月份筛选)
- [x] 预算超支预警
- [x] 储蓄目标与进度记录

### 阶段五:Docker 部署 — 🔄 进行中

- [x] 后端 Dockerfile、前端构建 + Nginx 配置、docker-compose.yml、.dockerignore
- [x] 部署说明文档(docs/部署说明.md)
- [ ] 镜像构建验证
- [ ] 容器访问虚拟机 openGauss 的网络配置与实测(待 26000 放行)

### 阶段六:测试与完善 — 🔄 进行中

- [x] 注册登录、数据隔离、账户/收支 CRUD、余额变化、转账逻辑
- [x] 预算计算、消费统计、CSV/Excel 导入、重复检测、异常处理、事务
- [x] 测试记录文档(docs/测试记录.md,含 11 个已修复问题清单)
- [ ] Docker 部署端到端测试
- [ ] openGauss 实测与实验报告素材整理

## 关键业务规则

1. **余额一致性**:账户当前余额 = 初始余额 + Σ交易流水。交易增删改通过数据库事务同步维护余额;提供一致性校验接口。
2. **转账不产生收支**:转账记录有转出/转入两个账户,仅影响余额,不计入任何收入/支出统计。
3. **数据隔离**:所有查询强制 `user` 过滤,联表查询通过外键级联保证。
4. **预算**:月度总预算 + 分类预算;支出按类别汇总计算使用进度,超支标记预警。
5. **导入事务**:解析 → 校验 → 预览 → 确认后单事务批量写入,失败回滚并记录批次结果。
