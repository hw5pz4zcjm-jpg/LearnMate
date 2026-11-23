# local-demo-release Specification

## Purpose
帮助验收人员在 Windows 本机启动 LearnMate、复跑角色主流程和恢复检查，并在交接中获得能核对的测试结果与剩余限制。

## Requirements

### Requirement: 可重复本地演示
系统 SHALL 提供仅绑定回环地址的本地启动指引，能使用版本固定的依赖和资料完成学生、教师流程。

#### Scenario: 启动和角色走查
- **WHEN** 操作者按 README 启动并完成学生和教师功能走查
- **THEN** 浏览器可以分别执行练习和评估，且能查看双语和移动布局

### Requirement: 真实验收和恢复
交付 SHALL 保存实际测试、数据保护与恢复证据，并明确列出尚未批准的公开部署和题库审核状态。

#### Scenario: 数据库备份和恢复验证
- **WHEN** 备份本地数据库并检查恢复流程
- **THEN** 得到可验证的备份，数据库中已有会话与实验记录在重启后仍可读取
