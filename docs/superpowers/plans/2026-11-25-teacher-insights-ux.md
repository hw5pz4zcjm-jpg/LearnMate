# 教师画像与学习体验 Implementation Plan

**Goal:** 精简学习正文并让教师从真实证据跟进个人学习困难。
**Architecture:** 复用现有知识状态与本地模型，教师接口只读汇总，显式POST生成并缓存建议；Web重排和折叠详情。
**Tech Stack:** 现有Next.js/FastAPI/PostgreSQL，无新增依赖。
**Spec:** openspec/changes/archive/2026-11-25-ch-05-teacher-insights-ux/design.md

## Constraints
既有自动批准继续执行；不改原评分/题库和学习记录；保留审核与降级事实；模型仅LOCAL，最多2次；GET无推理。

## Tasks
- [x] 调整shell/home、practice-report、source-notice、knowledge-profile和双语文案；Playwright检查顺序、入口和折叠。
- [x] 新增teacher_profiles.py、0016迁移及test_teacher_profiles.py；验证身份、快照、空数据、近期错误与教学建议缓存/白名单/过期。
- [x] 新增teacher/students/[handle]及teacher-student-profile组件，教师卡片入口；验证双语、手机和本地真实生成。
- [x] 一次完整回归，修复失败，更新HANDOFF和实际证据，提交并归档。
