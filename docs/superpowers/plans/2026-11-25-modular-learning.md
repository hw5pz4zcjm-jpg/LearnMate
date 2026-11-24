# 模块化课程 Implementation Plan

**Goal:** 按10个模块完成有依据的自学、限定测验与复盘。
**Architecture:** 版本清单绑定双语讲义、原文行范围、冻结题库和题目ID；保存学生阅读与模块会话上下文。
**Spec:** openspec/changes/archive/2026-11-25-ch-03-modular-learning/design.md
**Tech Stack:** 现有Next/FastAPI/PostgreSQL，react-markdown10.1.0、remark-gfm4.0.1（MIT）。

## Global Constraints
无付费API，不执行MDX或用户代码，保留旧数据与版本，不伪造人工审核。按已有自动批准在现有仓库实施。

## Review Focus
原文、讲义与题意对应；43题唯一归属；已读与完整检测分别记录；子集不冒充完整通过；学生隔离；双语和手机长代码显示正常。

## Task 1: 内容与校验
新增 datasets/curriculum/nlp-foundations-v2 和 app/curriculum.py，更新 course.json。接口 load_catalog、verify_catalog、module_lesson、verified_excerpt。先运行 tests/test_curriculum.py 观察缺失，再实现10模块及完整性校验，保留原文代码。题库v4修订已发现的歧义，课程v1及旧题库保留。

## Task 2: 接口与进度
新增0013迁移与 learning_routes.py，修改 practice.py、practice_review.py、main.py。接口为模块列表、模块详情、幂等已读；StartPractice支持 module_id/curriculum_version。先写 tests/test_modular_learning.py 验证隔离、限定题组和子集统计，再实现。

## Task 3: 页面
新增安全Markdown、模块目录和讲义页面；连接学习、模块测验、报告、错题回学和下一模块；资料库保留。tests/e2e/modular-learning.spec.ts验证手机、双语、恢复、源代码及限定练习。最后lint/build及一次完整后端回归。

## Task 4: 交付
一次只读审查，修复重要问题，更新HANDOFF及实际证据，校验OpenSpec，提交归档。人工审核和生产身份部署不伪称完成。
