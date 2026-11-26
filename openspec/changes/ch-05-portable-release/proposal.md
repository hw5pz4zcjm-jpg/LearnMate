# Proposal
## Why
现有源码交付需要接收者安装开发环境并联网获取依赖，影响课程验收。用户已批准补充正式发布包，需在新电脑快速启动并保护原数据。
## What Changes
- 提供Linux amd64预构建Web/API/数据库镜像与离线课程资料，Windows双击启动/停止及中文说明。
- 基础包默认DEMO；独立可选4B CPU模型包启用真实本地推理，不要求NVIDIA显卡，不冒充GPU配置或效果。
- 校验包内容、隔离数据库、持久化记录，附完整源码、版本、镜像ID与SHA-256。
## Capabilities
### New Capabilities
无。
### Modified Capabilities
- `local-demo-release`: 新增离线便携交付、启动自检及可选模型要求。
## Impact
新增容器构建、发布Compose、初始化入口、打包/启动/停止脚本和说明；Next.js仅容器构建启用standalone。不改产品API、课程、评分、模型费用及现有本地环境。
