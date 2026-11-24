# practice-choice-order Specification

## Purpose
避免学生利用测试练习中固定的正确答案位置作答，同时保证同一会话和题目的顺序在刷新、恢复和下一题响应间保持一致。

## Requirements

### Requirement: 稳定选项展示
系统 SHALL 按会话和题目稳定重排展示选项，保持对应文字、选项 ID 和评分行为一致。

#### Scenario: 同题恢复
- **WHEN** 学生在同一会话刷新或恢复题目
- **THEN** 顺序保持一致，评分不依赖选项位置
- **AND** 不同会话允许不同排列
