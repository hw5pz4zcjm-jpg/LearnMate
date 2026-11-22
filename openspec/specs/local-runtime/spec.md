# local-runtime Specification

## Purpose
让开发者从干净的项目检出启动一套本地 LearnMate 环境，确认数据库已迁移，并在数据库故障和恢复时看到可验证的服务状态。

## Requirements

### Requirement: 可重复的本地启动
系统 SHALL 提供可复制的本地启动与数据库迁移流程，并保留数据库服务重启前已提交的数据。

#### Scenario: 从空数据库启动
- **WHEN** 开发者按照 README 安装锁定依赖、启动 PostgreSQL 并运行迁移
- **THEN** 前端和 FastAPI 可通过文档指定的回环地址访问，数据库的 pgvector 扩展与初始身份表可查询
- **AND** 重跑迁移和演示账号初始化后，同一演示账号的 ID 保持稳定且没有重复记录

#### Scenario: 重启数据库
- **WHEN** 正常关闭并重启同一个本地数据库服务
- **THEN** 原有记录仍存在，相同演示身份可再次登录并读取归属于它的记录

### Requirement: 可观测的健康状态
`GET /api/health` SHALL 公布应用版本、数据库状态和模型模式，并以 HTTP 状态反映应用是否就绪。

#### Scenario: 数据库可用
- **WHEN** 数据库连接和迁移状态正常
- **THEN** 健康接口返回 HTTP 200、应用版本、数据库就绪状态与 DEMO 模型模式

#### Scenario: 数据库不可用后恢复
- **WHEN** 数据库停止或迁移尚未完成
- **THEN** 健康接口在有限时间内返回 HTTP 503 和可识别的故障状态，页面显示服务暂不可用
- **AND** 恢复数据库及迁移后，健康接口回到 HTTP 200，已有数据可访问
- **AND** 失败响应不包含连接串、凭证或堆栈
