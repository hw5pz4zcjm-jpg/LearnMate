# Design
## Context
详见proposal。当前Web/API在Windows宿主运行，只有数据库使用Compose。原库和本地4B GPU服务均须保留。D盘余约71GiB，C盘约10GiB，不清理其他项目或Docker数据。
## Goals / Non-Goals
目标为Windows x64、Docker Desktop Linux容器的可验证离线交付；无需Node/Python/uv或现场拉镜像。仅本机回环访问，不公开部署或迁移个人记录。
## Decisions
- 新增独立Compose：db→一次性init→api→web，显式健康检查、独立项目名和命名卷。基础镜像包包含三镜像，以image ID校验，pull_policy=never。API、模型和数据库留在内部网络；Web额外连接浏览器入口网络，端口只绑定回环地址。
- Linux构建Next.js standalone，构建期和运行期API地址均为http://api:8000；仅容器构建打开standalone，避免Windows路径符号链接影响现有开发。
- API镜像包含锁定Python依赖、Git跟踪的数据/源码和指定HF/BANKING77缓存；初始化从零迁移、导入，启动不联网，幂等保留已有记录。缓存缺失/哈希错误在构建或导入时直接失败。
- 接收端使用Windows自带PowerShell5.1和Docker Desktop；双击.cmd调用可审阅脚本，不修改系统执行策略。初次创建随机数据库密码，端口可配置，停止仅停止本包容器。
- 打包使用白名单、源码git archive、SHA-256清单、版本与镜像ID；不复制.env、数据库、备份、日志、node_modules、.venv或其他缓存。ZIP使用支持大文件的.NET实现。
- 可选AI包附现有固定SHA的Qwen3-4B GGUF、Apache许可及官方CPU llama.cpp镜像固定摘要。内部模型服务不公开端口；CPU可移植性优先，不冒充现有RTX3050速度。基础包默认明确DEMO，启用AI须验证模型可用。
## Risks / Trade-offs
- 包较大→分基础/AI两个ZIP，重用已下载模型，记录体积和哈希。
- C盘Docker空间有限→检查可用空间，不做无关清理，失败保留进度并说明。
- 未签名脚本策略→启动进程使用RemoteSigned，并说明校验可信ZIP及处理下载区域标记。
- CPU生成较慢→注明硬件条件并实际验证一次推理；不承诺教学准确率。
## Migration Plan
全新独立命名卷初始化；停止保留卷。原开发服务保持运行，测试端口3310。默认交付端口3100，有冲突显式报错并支持改端口。
