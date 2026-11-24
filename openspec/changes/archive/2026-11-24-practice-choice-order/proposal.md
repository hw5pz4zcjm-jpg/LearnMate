# Proposal

## Why

测试选择题目前总把正确选项排在第一位，学生能够利用位置规律完成练习。这会影响演示可信度，需要按会话稳定排列选项。

## What Changes

将展示顺序按会话与题目进行稳定重排，保持选项 ID、文字、评分答案和刷新恢复一致。

## Capabilities

### New Capabilities

- `practice-choice-order` — 稳定且不固定正确答案位置的展示顺序。

### Modified Capabilities

## Impact

更新题面序列化及相关调用，保持后端判分合同。
