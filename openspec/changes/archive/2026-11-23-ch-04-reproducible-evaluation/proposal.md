# Proposal

## Why

教师需要可重复执行的 A/B/C 对照和可核查的样本。公开数据可扩充实际内容，并提供与课程题库独立的分类真值。

## What Changes

- 扩充固定版本 Hugging Face NLP Course 的中英文索引。
- 导入获许可的 BANKING77 公开训练集和测试集，记录版本、哈希、分片与类别。
- 实现教师专属的 A 直接模型、B 检索增强和 C 有界 Agent 分类对照、可追踪结果和 CSV/JSON 导出。
- 真实模式、演示管线和缺失标签分别显示。

## Capabilities

### New Capabilities

- `reproducible-evaluation` — 独立数据导入、同模型对照、追踪和教师导出。

### Modified Capabilities

## Impact

增加 PostgreSQL 评估表、FastAPI 与教师网页。在 Windows D 盘使用可选免费 CPU 模型。课程题库审核流程独立。
