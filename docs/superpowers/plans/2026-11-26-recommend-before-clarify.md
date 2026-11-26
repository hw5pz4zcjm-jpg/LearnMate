# 推荐优先与可选补充 Implementation Plan
**Goal:** 模糊思路也能先行动，再看到推荐把握和自愿补充入口。
**Architecture:** 单次模型选择与自评，图内校验后保存评估，原计划JSON兼容新增字段；本人解析作为可靠回学入口。
**Tech Stack:** 既有LangGraph/FastAPI/PostgreSQL/Next.js，无新依赖或迁移。
**Spec:** openspec/changes/archive/2026-11-26-ch-03-recommend-before-clarify/design.md
## Constraints
用户已自动批准；成功定义为解决错因，未经验证不得显示成功百分比。模型仅LOCAL，GET无推理，原成绩/隔离保持。
## Tasks
- [x] test_personalized_agent.py先失败，再实现可行动约束、评估快照、五节点流程。
- [x] personalized_context/routes与计划缓存、解析回学及对应数据库测试。
- [x] 双语personalized-plan与report锚点，末尾可跳过补充，手机和真实4B验证。
- [x] 定向回归、构建、审查、备份、交接和Git/OpenSpec交付。
