# Design

## Context

项目当前只有解压文档、Git 与 OpenSpec。实际仓库为 `D:\LearnMaterepo\repo`。本阶段以 [PROJECT_SPEC.md](../../../../docs/PROJECT_SPEC.md) 第 6 节 CH‑01 为准。

## Goals / Non-Goals

- 用最少的本地进程验证数据库、身份与浏览器贯通，并让后续模块复用会话与 API 合同。
- 阶段范围截止身份、路由外壳和以测试夹具验证的进度读取。课程、题库、学习流程和教师实验按后续 change 交付。公共可写身份和部署需要另外审批。

## Decisions

- **本地运行。** npm 锁定 Web 依赖，uv 锁定 Python 3.12 服务依赖，Compose 仅启动 PostgreSQL/pgvector。前端和后端开发进程绑定回环地址。借助数据库容器保证权限测试使用与本地运行相同的数据库。数据库目录、依赖下载和浏览器缓存优先配置在 D 盘。实现时固定兼容版本及镜像标签或 digest。
- **迁移与种子。** Alembic 管理 pgvector、`users`、`auth_sessions` 和最小 `mastery_states`；数据库约束保证身份唯一及记录归属。演示身份种子独立且幂等。学生进度验收在测试库写入不同夹具，应用从真实数据库读取。基础 UI 支持空进度。
- **同源会话。** Next.js 将浏览器 `/api/*` 请求同源转发给 FastAPI。采用高熵不透明会话令牌、服务端存储令牌摘要、有限有效期和撤销时间，避免角色变更或退出依赖客户端自行丢弃令牌。Cookie 设置 `HttpOnly`、`SameSite=Lax`，HTTPS 启用 `Secure`。登录、切换和登出校验请求来源。切换用事务撤销旧会话并创建新会话。演示登录由本地显式配置启用，仅接受预置枚举身份。
- **API 与权限。** 增设 `POST /api/auth/demo-login`、`GET /api/auth/me`、`POST /api/auth/logout` 和只返回基础身份信息的 `GET /api/teacher/me`。学生使用 `GET /api/students/me/progress`。FastAPI 的会话及角色依赖负责鉴权，进度查询使用会话用户 ID 过滤。鉴权错误与数据库不可用分别使用 401、403、503，错误载荷不包含敏感配置。通过 FastAPI OpenAPI 生成前端类型。
- **界面。** 首页 `/`、学生 `/dashboard`、教师 `/teacher`。Next.js 先检查会话再渲染受保护页面。使用 Tailwind CSS 与 shadcn/ui 构建浅色侧边栏和移动端导航。文案维护在 `apps/web/messages/zh.json` 与 `en.json`，语言偏好独立于登录会话，以便切换演示账号后保持语言一致。

## Risks / Trade-offs

- Docker VHDX 放在 C 盘，D 盘工作区不会自动改变 Docker 镜像的存储位置。首次拉取前核对磁盘空间，保留现有 Docker 数据。
- 一键演示身份仅适用于受控本地环境。禁用该配置后入口不可用，未来可写公开环境另行设计认证。
- 演示种子使用稳定身份并与测试夹具隔离。测试数据库使用独立连接和数据库名，避免影响已有库。
- 数据库故障可能出现于连接或迁移检查。健康检查限制等待时间，UI 提供本地化故障反馈和重试入口。

## Migration Plan

创建本地配置与 PostgreSQL 数据目录，运行 Alembic 迁移，按需执行演示种子，再启动两端服务。应用回退或停止时保留 PostgreSQL 数据。迁移失败保留错误日志并排查，使用隔离测试库验证恢复。
