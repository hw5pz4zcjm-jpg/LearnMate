# Design

## Context

本地应用运行在 Windows。公开课程、分类评估、测试练习和角色会话已可用。正式题库仍等待人工审核。

## Goals / Non-Goals

交付本地启动、测试、可读取的数据库备份、真实运行的证据和演示指引。公开托管需要用户另行授权。

## Decisions

- Windows PowerShell 启动脚本复用当前 .env、锁文件和 Compose 数据目录，默认离线 DEMO，按开关启动本机 CPU 模型。所有监听地址均为回环。
- 数据库备份保存到被 Git 忽略的目录，保留安全启动与恢复说明。
- 使用真实 PostgreSQL、pytest 和浏览器检查。报告记录覆盖项及限制，验证已知阻断单独保留。

## Risks / Trade-offs

- Windows Docker 虚拟盘仍在 C 盘。项目依赖、公开资料和本地模型放 D 盘。
- 本地演示的演示账号写入只面向当前电脑。公开演示需要只读或合适的独立认证。
