# CLAUDE.md — FinTrack 项目协作说明

本文件为 AI 协作者(Claude Code)提供项目背景与工作规则。项目总指令见 `开发指导.md`(用户侧文件,已内化到本文件与 PROJECT_PLAN.md)。

## 项目概况

FinTrack 是面向大学生的个人财务管理与消费分析 Web 应用,属于大学数据库课程项目。前后端分离 + 单体后端架构。

- 前端:`frontend/` — Vue 3 + Vite + Element Plus + Pinia + Vue Router + Axios + ECharts(JavaScript,中文界面)
- 后端:`backend/` — Python + Django + DRF + SimpleJWT,venv 位于 `backend/venv`(基于 D:\python\anaconda3,Python 3.13.9)
- 数据库:openGauss 6.0.2(openEuler 虚拟机 192.168.100.31:26000,**非 PostgreSQL,必须实测兼容性**)
- 部署:`deployment/` — Docker Compose + Nginx;openGauss 保留在虚拟机中,不容器化

## 硬性约束(必须遵守)

1. 禁止重装/停止/重建 openGauss 实例,禁止用 omm 超级用户作为应用连接用户(应使用专用用户 fintrack_app)。
2. 数据库密码、Django SECRET_KEY 等机密只存于 `.env`(不入 Git);用户不会把密码发到聊天中。
3. 金额字段一律 DECIMAL/NUMERIC,禁用 FLOAT/DOUBLE。
4. 账户余额通过交易流水计算并校验;编辑/删除历史交易必须同步修正余额;转账不计入收入/支出统计。
5. 用户数据严格隔离:所有业务查询必须以当前登录用户过滤。
6. 批量导入账单必须使用数据库事务(atomic),支持重复检测。
7. 不要擅自修改虚拟机网络/防火墙配置;需要用户操作时给出最少指令。
8. 不要引入 Redis、消息队列、微服务等过度设计组件。
9. 每次功能完成后主动运行测试;优先保证真实可运行。

## 常用命令

```bash
# 后端
cd backend
venv/Scripts/python.exe manage.py runserver 0.0.0.0:8000        # 启动开发服务器
venv/Scripts/python.exe manage.py makemigrations && venv/Scripts/python.exe manage.py migrate
venv/Scripts/python.exe -m pytest                                # 运行测试

# 前端
cd frontend
npm run dev                                                      # 启动开发服务器(默认 5173)
npm run build                                                    # 构建产物到 dist/

# 数据库连通性(Windows 侧)
powershell -NoProfile -Command "Test-NetConnection -ComputerName 192.168.100.31 -Port 26000"
```

## 关键决策记录

| 日期 | 决策 | 原因 |
|------|------|------|
| 2026-12-12 | 后端 Python 选用 anaconda3 的 3.13.9 而非 3.14.3 | 3.13 生态兼容性更成熟(pandas/psycopg2 等) |
| 2026-12-12 | Windows 直连 openGauss,初期开发不依赖 Docker | 快速迭代;Docker 部署为第五阶段 |
| 2026-12-12 | 认证使用 SimpleJWT + localStorage | 标准前后端分离方案,满足课程要求 |

## 环境现状(2026-12-12 检查)

- Node v19.1.0 / npm 8.19.3 / Git 2.53.0 / Docker 29.2.1 可用
- 192.168.100.31:ping 通、SSH(22)通、**26000 端口 TCP 不通** → 疑为 openEuler firewalld 未放行 26000,待用户在虚拟机执行放行命令(见 PROJECT_PLAN.md 阶段一)
- 数据库监听地址已配置为 localhost,192.168.100.31(用户确认)
