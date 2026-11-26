## Why

本机用户已有火山方舟 API 密钥，需要直接在 LearnMate 启用豆包来生成个性化学习计划和教师建议。

## What Changes

- AI 设置页新增豆包供应商与双语使用提示。
- 经示例计划验证后启用指定豆包文本模型，保留原会话设置与降级行为。

## Capabilities

### Modified Capabilities

- `personalized-learning`: 支持使用火山方舟在线推理。

## Impact

涉及本机设置页、建议模型网关及现有学习和教师工作流。复用现有存储和鉴权，无需迁移数据库。
