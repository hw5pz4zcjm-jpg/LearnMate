# 连续练习 Implementation Plan

**Goal:** 连续完成题组并查看可恢复的真实报告，直接开启错题巩固。
**Architecture:** 沿用逐题事务和 LangGraph，新增只读报告与错题子会话；前端提交即推进，结果独立路由。
**Tech Stack:** 现有 Next.js、FastAPI、PostgreSQL。
**Spec:** openspec/changes/archive/2026-11-25-ch-03-continuous-practice/design.md 及 specs/practice-session-review/spec.md

## Global Constraints
不新增付费调用或依赖。题型、冻结版本、测试标记、鉴权和幂等提交保持。按用户偏好在现有干净工作区实施，复用本地服务，仅运行相关测试及一次完整后端回归。

## Review Focus
- 未完成报告不得泄露答案。
- 跨学生报告和巩固必须拒绝。
- 旧重复澄清只按每题最后结果计分。
- 网络中断及跨窗口推进后可恢复。
- 全对、部分错、模糊短答和双语手机布局均可结束并复盘。

## Task 1: 后端报告
Files: services/api/app/practice_review.py、main.py；tests/test_practice_review.py。
Interfaces: GET /api/sessions/{id}/summary -> SessionReview。
先写测试并运行，Expected: summary 404。实现真实聚合，测试未完成409、完成统计、刷新及隔离。
Command: uv run --directory services/api --locked pytest tests/test_practice_review.py -q。

## Task 2: 巩固与有限推进
Files: practice.py、practice_review.py、migrations/versions/0011_practice_review.py；同上测试。
Interfaces: POST /api/sessions/{id}/retry -> PracticeSession；session_questions 按持久化 question_ids 过滤。
先运行新测试，Expected: retry404及模糊会话未结束。实现迁移、错题子会话、复用和模糊回答推进，再跑相关后端测试。
Commit: feat: add persistent practice reports and targeted review。

## Task 3: 连续页面与报告
Files: practice-panel.tsx、practice-feedback.tsx、practice-report.tsx、practice/[session]/results/page.tsx、history/page.tsx、双语JSON、globals.css、tests/e2e/practice.spec.ts。
先更新浏览器测试验证提交即推进与最终报告，Expected:新提交按钮缺失。实现提交同步、报告、折叠证据、站内巩固及文案。
Command: npm.cmd --prefix apps/web run test:e2e -- practice.spec.ts；另跑后端全套、Ruff、ESLint和生产构建。
Expected: 全部通过。更新 README、HANDOFF、OpenSpec任务并提交，归档已完成变更。


## 实际执行与审查记录

按用户追加反馈增加公开课程题库和全量专属解析。保留原人工审核流程，独立冻结公开版本，标明待复核。旧测试/实验数据与学生记录保留。前端采用逐题提交后立即推进、结束后独立报告，相关课程引用折叠。已核对普通入口、错题巩固、刷新、语言切换、模糊短答、网络响应丢失及手机布局。

一次独立只读审查发现合法长简答超过600字会使报告校验失败。已先增加回归重现，再使用独立的2000字答案类型保留原文；该修复覆盖报告及错题巩固路径。新增题目解释字段对旧冻结评估摘要的影响通过兼容序列化修复，原教学评估版本可重复导入。

内容检查只证明来源结构、键值对应和功能行为，本地人工复核仍待完成，未把界面脚本成绩计作教学效果。
