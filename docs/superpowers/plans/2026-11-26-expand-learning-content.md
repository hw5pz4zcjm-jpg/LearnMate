# 公开学习内容扩充 Implementation Plan
**Goal:** 增加可读双语课程正文与有完整解析的去重题目。
**Architecture:** 数据与清单扩展、旧快照保留、现有导入/阅读/练习复用。
**Tech Stack:** 既有Python/FastAPI/PostgreSQL/Next.js；无新依赖/迁移。
**Spec:** openspec/changes/ch-02-expand-learning-content/design.md
## Constraints
不改十模块与成绩；固定来源和许可；无付费API或模型生成；不把AI检查冒充人审；保留用户数据。
## Tasks
- [x] 测试新增课程清单与引用，再增加HF双语正文及哈希。
- [x] 测试v2保留/六主题扩展，保存快照，更新build_open_bank.py及OPEN_VERSION，生成并核验v3。
- [x] 双语标签、入库、旧会话、新主题练习与新原文手机验收；仅相关回归。
- [ ] 审查、备份、真实统计、文档交接、Git与OpenSpec交付。
