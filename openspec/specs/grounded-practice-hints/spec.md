# grounded-practice-hints Specification

## Purpose
帮助学生在请求提示时阅读当前概念的课程依据，并在刷新后继续使用已获得的提示，同时保留真实来源和学生会话的权限边界。

## Requirements

### Requirement: 有来源的练习提示
系统 SHALL 在提示中返回当前题目的固定课程证据或检索到的相关原文，并显示可打开的出处。

#### Scenario: 请求与恢复提示
- **WHEN** 学生请求当前题目的提示并刷新练习页
- **THEN** 提示次数保留，能再次看到课程证据和真实链接
- **AND** 提示响应不包含正确选项或 rubric

#### Scenario: 没有证据或越权
- **WHEN** 没有匹配原文，或另一名学生请求该会话提示
- **THEN** 分别返回空证据或拒绝访问
