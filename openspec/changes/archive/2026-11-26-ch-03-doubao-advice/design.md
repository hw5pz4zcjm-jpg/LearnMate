## Context

OpenRouter 已采用会话内密钥、合成计划验证及结构化建议。豆包提供 OpenAI 兼容的 Chat API，但请求参数和费用保护由火山方舟定义。

## Decisions

- 沿用会话设置和建议工作流，使用固定的方舟北京端点及豆包 Seed 文本模型 ID，默认 `doubao-seed-2-0-lite-260428`。供应商按各自文档构建请求，共享响应校验和固定故障类别。
- 要求用户先确认所选模型处于方舟安心体验模式。开关实际状态和计费由方舟管理，推理密钥无法从 Chat API 校验开关。使用在线推理，不启用插件、知识库或付费功能。
- 使用 JSON Object 模式并在本机验证完整建议合同。认证、额度及模型开通错误直接返回，云端故障沿用现有降级和来源记录。

## References

- https://docs.volcengine.com/docs/ark/model-list
- https://docs.volcengine.com/docs/ark/structured-output-beta
- https://docs.volcengine.com/docs/ark/free-tokens-only-mode
