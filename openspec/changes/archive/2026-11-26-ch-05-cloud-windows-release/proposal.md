## Why

用户要把 LearnMate 分享给没有独显的同学。Windows 发布包应随解压即可启动，并可用自己的密钥选择豆包或 OpenRouter。旧版本发布网络限制 API 联网。

## What Changes

- 发布云端版 ZIP，双击启动，内含应用、数据库镜像和公共学习数据。
- API 支持访问云端供应商，数据库及初始化仍运行于内部网络。
- AI 设置保留云端选择和离线规则，无本机模型时隐藏该选项。

## Capabilities

### Added Capabilities

- `cloud-windows-release`: Windows x64 可解压启动的云端发布包。

## Impact

修改发布脚本、Compose 与 AI 设置，不迁移已有数据库。依赖运行中的 Docker Desktop，无需安装项目语言工具或模型。
