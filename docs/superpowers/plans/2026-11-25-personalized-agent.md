# 个性化学习Agent Implementation Plan
**Goal:** 从个人知识证据到可检查、可执行的模型教学计划。
**Architecture:** 隔离BKT状态与偏好，独立有界LangGraph决策，冻结计划及单题执行。
**Tech Stack:** 现有FastAPI/PostgreSQL/Next.js/LangGraph；免费本地GGUF。
**Spec:** openspec/changes/archive/2026-11-25-ch-03-personalized-agent/design.md
## Global Constraints
无付费API；原题与成绩保留；规则降级明确标注；未校准估计不称教学能力真值。
## Review Focus
提示与重复题不能增加独立掌握证据；GET不得调用模型；模型候选和引用必须白名单；多学生隔离；执行不能替换原模块成绩。
## Tasks
- [x] tests/test_knowledge.py先失败，再实现app/knowledge.py和0015迁移、提交事务接入、回填及profile接口。
- [x] tests/test_personalized_agent.py先失败，再实现app/personalized_graph.py，复用网关，公开推理与降级。
- [x] tests/test_learning_plans.py先失败，再实现app/personalized_routes.py；验证持久化、隔离与执行。
- [x] 双语Web画像和报告计划、浏览器闭环、本地4B实跑、最终审查与交接。
