## Why
本机体验者需要在网页中切换本地模型、离线规则和免费云端推理。
## What Changes
- 新增登录后的 AI 设置，测试密钥后可显式启用当前会话的免费云端模型。
- 学生计划、教师建议记录模型来源，云端异常时显示规则结果。
## Capabilities
### Modified Capabilities
- `personalized-learning`: 支持按登录会话选择建议生成方式。
## Impact
本机 FastAPI 和双语网页。不打发行包，不增加依赖或迁移。
