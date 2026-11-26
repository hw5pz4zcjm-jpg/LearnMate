# cloud-windows-release Specification

## Purpose
让 Windows 用户使用预构建镜像与公共学习数据启动 LearnMate，并在隔离的本机会话中配置云端模型。

## Requirements

### Requirement: 发布云端版 Windows 便携包

发布包 SHALL 包含预构建的 Windows x64 启动器、API、Web、数据库镜像和公共学习数据。云端版 MUST 不包含本机模型权重、运行镜像、已有用户记录或供应商密钥。

#### Scenario: 从解压目录启动云端版

- **WHEN** 用户在已运行 Docker Desktop 的 Windows x64 电脑解压并双击启动
- **THEN** 服务初始化独立数据库并打开本机网页，默认端口冲突时使用空闲端口

#### Scenario: 在发布版验证云端

- **WHEN** 用户在 AI 设置选择豆包或 OpenRouter 并输入符合试用要求的密钥
- **THEN** API 可以连接对应供应商验证并生成计划，数据库和 API 不暴露宿主端口
