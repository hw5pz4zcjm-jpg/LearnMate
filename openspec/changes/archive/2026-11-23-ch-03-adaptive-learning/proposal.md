# Proposal

## Why

学生需要完成一次有出处、有评分、有下一步的学习流程，并能刷新后继续。用户已授权先使用测试题开发该流程。

## What Changes

- 建立受控 LangGraph、模型网关、确定性 MCQ 评分、短答 rubric、错因分析及难度推荐。
- 持久化会话、尝试、掌握度和可追踪节点，使用幂等提交保护成绩。
- 发布双语练习、提示、继续学习和历史入口。
- 教学测试题单独版本化并显式标注，仅由本地演示配置启用。CH‑02 审核任务维持待办。

## Capabilities

### New Capabilities

- `adaptive-practice` — 学生答题、解释、推荐、会话和记录隔离。

### Modified Capabilities

## Impact

扩展 FastAPI、PostgreSQL 和 Next.js。可在无付费模型的本地环境运行。
