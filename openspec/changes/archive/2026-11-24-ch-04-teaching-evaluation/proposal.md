# Proposal

## Why

教师需要评估课程问题的评分、错因与下一步动作。现有 BANKING77 只提供意图分类对照，需要补齐教学任务的实际工作流与数据合同。

## What Changes

- 固定教学诊断输入、评分参考和标签来源，可导入人工标注集，提供单独标记的合成流程样本。
- A 直接模型、B 课程 RAG、C 复用学习 LangGraph，统一模型和输出预算。
- 保存逐项输入、预测、参考及证据，教师查看并导出结果。

## Capabilities

### New Capabilities

- `teaching-evaluation` — 教学诊断实验、数据来源和有条件指标。

### Modified Capabilities

## Impact

扩展现有实验存储、导入器、模型网关和教师界面。CH‑02 审核独立推进。
