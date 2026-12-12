# 实验报告截图清单

> 说明:Playwright 已自动生成的截图位于 `backend/screenshots/`(真实运行画面,可直接用于报告);
> 标注「人工」的需按下方步骤操作后截取。本清单不含任何伪造截图。

## 已自动生成的截图(可直接选用)

| 文件 | 画面内容 | 数据状态 |
|------|---------|---------|
| 01_register.png | 注册页(表单已填写) | 测试账号 |
| 02_dashboard_empty.png | 首页(空数据状态) | 新注册无数据 |
| 03_account_dialog.png | 新建账户对话框 | — |
| 04_accounts_list.png | 账户卡片列表(余额显示) | 微信钱包 ¥1000 |
| 05_tx_dialog.png | 记一笔对话框(收入) | — |
| 06_transactions.png | 交易记录表格(收入/支出) | 2 笔交易 |
| 07_dashboard.png | 首页:统计卡片+趋势图+饼图 | 收入 500/支出 120.5 |
| 08_analytics.png | 消费分析 6 图 | 同上 |
| 09_accounts_after.png | 删除交易后余额回滚 | 余额 ¥1500 |
| 11_dashboard_no_budget.png | 首页预算空状态引导 | 未设预算 |
| 12_dashboard_gauge.png | 首页预算环形仪表盘+分类百分比 | 预算 1000,支出 400(餐饮 62.5%/购物 37.5%) |
| 13_docker_delivery.png | 容器化部署(8080)首页 | Docker 环境 |
| 14_docker_opengauss.png | 容器+openGauss 组合部署首页 | Docker+openGauss |

> 以上截图内的账号均为自动化测试随机账号,无真实个人数据。

## 需人工截取的截图(按报告章节排序)

### 第一章 系统概述

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S1-1 系统首页总览 | 登录后进入 http://localhost:5173 首页 | 建议准备:2 个账户、近 6 个月若干笔收支、本月预算 | 统计卡片、预算仪表盘、趋势图、饼图、最近交易一屏全览 |
| S1-2 GitHub 仓库主页 | 浏览器打开 https://github.com/1131DNA/FinTrack-Personal-Finance-System | 无 | 仓库名、简介、文件列表(证明源代码托管) |

### 第二章 数据库设计

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S2-1 openGauss 版本 | 虚拟机 gsql:`SELECT opengauss_version();` | 无 | openGauss 6.0.2 字样 |
| S2-2 表清单 | gsql:`\c fintrack` 后 `\dt` | 无 | 9 张业务表(finance_transactions/accounts/…)+ Django 表 |
| S2-3 表结构 | gsql:`\d finance_transactions`(可再截 accounts) | 无 | 字段类型 numeric(12,2)/timestamptz、外键、CHECK 约束名 |
| S2-4 约束实测 | gsql 执行一条被 CHECK 拒绝的 SQL,如 `INSERT INTO finance_transactions (user_id,account_id,type,amount,transacted_at) VALUES (1,1,'income',-1,now());` 报错 | 表已建 | 错误信息(证明 CHECK 约束真实生效) |

### 第三章 系统设计

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S3-1 架构图 | 手绘或工具绘制前后端分离架构图(可参照 docs/report/system_design.md 第一节) | 无 | 三层架构:Vue/DRF/openGauss |
| S3-2 目录结构 | VS Code 资源管理器展开 frontend/backend 目录 | 无 | 前后端分离的工程结构 |

### 第四章 功能实现(核心章节,每页一张)

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S4-1 注册页 | http://localhost:5173/register | 无 | 表单与校验提示 |
| S4-2 登录页 | http://localhost:5173/login | 无 | 登录界面 |
| S4-3 首页 | /dashboard | 有账户+交易+预算 | 仪表盘全貌(可用 S1-1 复用) |
| S4-4 账户管理 | /accounts | 2~3 个不同类型账户 | 账户卡片、类型图标、余额 |
| S4-5 账户余额校验 | 点击「余额校验」按钮后的提示 | 正常数据 | 弹出"余额与流水一致"提示 |
| S4-6 交易记录(收入) | /transactions 筛选"收入" | 有收入记录 | 筛选功能+绿色收入标签 |
| S4-7 交易记录(支出+转账) | /transactions 全部 | 有支出和转账 | 转账显示"转至 xx 账户"标签 |
| S4-8 记一笔对话框 | 点「记一笔」选转账 | 两账户 | 转账表单(转出/转入账户) |
| S4-9 分类管理 | /categories | 默认 12 分类 | 收入/支出双表、默认分类标记 |
| S4-10 预算管理(正常) | /budgets | 当月预算+部分支出 | 总进度条+分类进度条 |
| S4-11 预算管理(超支) | /budgets | 支出超预算 | 红色超支标签(预警功能) |
| S4-12 消费分析 | /analytics | 近 6 个月数据 | 6 图联动(可一屏或分两屏) |
| S4-13 账单导入-上传 | /import | 准备 examples/wechat_bill_sample.csv | 上传界面+模板检测结果 |
| S4-14 账单导入-预览 | 上传后 | 示例文件 | 有效/无效/重复标记的预览表格 |
| S4-15 账单导入-结果 | 确认导入后 | 示例文件 | 成功/失败/重复统计+导入历史 |
| S4-16 储蓄目标 | /savings | 1 个进行中目标+2 条记录 | 进度条+储蓄记录列表 |
| S4-17 个人设置 | /settings | 无 | 资料与改密表单 |

### 第五章 测试

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S5-1 pytest 全通过 | `cd backend && venv/Scripts/python.exe -m pytest` 结尾 | 虚拟机开机+库就绪 | "62 passed"字样 |
| S5-2 UI 测试通过 | `venv/Scripts/python.exe ui_test.py` 结尾 | 前后端已启动 | "通过 10 项,失败 0 项" |
| S5-3 冒烟测试通过 | `python scripts/smoke_test.py` 结尾 | 后端已启动 | "通过 36 项" |
| S5-4 测试截图样例 | backend/screenshots/ 目录列表 | 无 | 证明 UI 自动化真实执行 |

### 第六章 部署

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S6-1 镜像构建成功 | `docker compose -f deployment/docker-compose.yml build` 结尾 | Docker Desktop 运行 | "Built"字样 |
| S6-2 容器状态 | `docker compose -f deployment/docker-compose.yml ps` | 已 up | 两个容器 Up + backend healthy |
| S6-3 容器化访问 | 浏览器 http://localhost:8080 登录后首页 | 同上 | 容器部署可用(可用 14_docker_opengauss.png 代替) |

### 第七章 总结(可选)

| 截图 | 页面/内容 | 准备数据 | 要体现的重点 |
|------|----------|---------|-------------|
| S7-1 提交历史 | `git log --oneline` | 无 | 版本管理过程 |

## 数据准备指引(截图前)

为让截图内容充实,建议用正式账号准备以下数据(约 5 分钟):

1. 注册一个报告用账号(如 report_demo)
2. 账户:微信钱包(初始 2000)、银行卡(初始 3000)
3. 交易:近 3 个月各几笔(收入:生活费/奖学金;支出:餐饮/交通/学习/购物),加 1 笔转账(微信→银行卡)
4. 预算:当月总额 1500 + 餐饮 600(若想截超支图,先让餐饮支出超 600)
5. 储蓄目标:旅行基金 ¥3000,已存 ¥1200
6. 导入:用 examples/ 下的示例文件走一遍导入流程

> 注意:截图账号避免使用真实姓名/真实账单,报告演示数据不涉及隐私。
