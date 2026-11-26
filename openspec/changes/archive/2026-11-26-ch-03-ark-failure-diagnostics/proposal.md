## Why

火山方舟快速接入示例使用 Seed 2.1 Lite。用户在本机提交密钥时看到调用失败，现有记录无法区分模型权限、参数错误和结果校验。需要在设置和报告中显示可操作的故障原因。

## What Changes

- 在豆包设置中提示官方 Seed 2.1 Lite 模型 ID，区分本机输入错误。
- 映射火山方舟已知错误码，对验证结果记录有限的安全信息。

## Capabilities

### Modified Capabilities

- `personalized-learning`: 细化豆包在线推理的故障提示。

## Impact

修改已有设置、网关、双语提示及对应测试，无数据迁移。
