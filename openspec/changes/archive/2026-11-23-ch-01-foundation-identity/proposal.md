# Proposal

## Why

LearnMate 需要可重复启动的本地环境，以及能验证学生与教师权限边界的第一条完整流程。后续课程、学习记录和教师实验都依赖这一基础。

## What Changes

- 建立带锁文件的 Next.js、FastAPI 与 PostgreSQL/pgvector 工程，提供本地启动、数据库迁移和健康检查。
- 提供可复现的本地演示身份选择，含两名学生和一名教师。由服务器建立可撤销会话并检查角色与数据归属。
- 提供项目首页、学生工作台、教师入口和中英文响应式外壳，显示 DEMO 状态和服务异常。
- 用真实 PostgreSQL、pytest 与 Playwright 验证启动、登录和切换、角色权限、学生隔离、数据库故障与恢复。
- CH‑02 负责课程资料与审核题库，CH‑03 负责 Agent 与答题学习，CH‑04 负责实验，CH‑05 负责完整演示验收。公开部署另需用户批准。

## Capabilities

### New Capabilities

- `local-runtime` — 本地启动、数据库迁移和可验证的健康状态。
- `role-based-identity` — 演示登录、会话撤销、角色授权和学生数据隔离。
- `localized-app-shell` — 中英文、学生和教师入口及移动端布局。

### Modified Capabilities

## Impact

新增 `apps/web`、`services/api`、`tests/e2e`、Compose 配置、环境变量样例和本地运行说明。提供 `GET /api/health`、会话接口和最小学生及教师受保护接口，并从 FastAPI OpenAPI 同步 TypeScript 类型。
