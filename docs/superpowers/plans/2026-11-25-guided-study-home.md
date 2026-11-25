# 引导学习工作台 Implementation Plan
**Goal:** 在本人真实进度基础上突出下一步，并快速找到知识点。
**Architecture:** 复用模块进度/会话/保存计划的只读汇总；服务端工作台、客户端目录筛选。
**Tech Stack:** 既有FastAPI/PostgreSQL/Next.js，不新增依赖或迁移。
**Spec:** openspec/changes/archive/2026-11-25-ch-05-guided-study-home/design.md
## Constraints
既有自动批准继续；无付费API、GET无模型、无数据写入；完成数不使用子集成绩或旧规则概率。
## Tasks
- [x] services/api/tests/test_study_home.py先失败，再实现study_home.py及main注册，复用learning_routes.card。
- [x] study-dashboard.tsx与dashboard入口，个人主行动、实际计数、路径、保存计划；新增手机浏览器用例。
- [x] searchable-question-bank.tsx与题库页面，双语搜索、主题过滤、URL恢复及空态验证。
- [x] 定向功能回归、静态检查、构建、一次只读审查；交接、提交、归档。
