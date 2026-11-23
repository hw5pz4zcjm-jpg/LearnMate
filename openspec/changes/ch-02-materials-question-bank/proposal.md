# Proposal

## Why

学习内容需要可核查的原始出处，正式题目需要发布前的人工作答与答案审核。CH‑02 建立两类版本化内容的导入和访问合同。

## What Changes

- 导入经过许可检查的固定 Hugging Face NLP Course 章节，索引文本并返回精确到源文件行段的引用。
- 提供教师材料与题库列表，支持版本检查、导入失败反馈和题目审核状态。教师可在网页记录实际人工决定并在审核齐备后冻结发布。
- 使用固定题目的私有答案和 rubric 实现确定性 MCQ 评分。学生接口仅显示公开题面。
- 目前未找到人工审核题库。草稿与测试夹具可用于流程验收，正式题库在完成实际人工审核后才导入。

## Capabilities

### New Capabilities

- `grounded-course-materials` — 可追溯课程来源、受控导入、检索与引用。
- `reviewed-question-bank` — 审核冻结、教师题库、学生题面与确定性评分。

### Modified Capabilities

## Impact

增加课程数据清单、资料及题库迁移、API 和教师界面。复用 CH‑01 会话和数据库。
