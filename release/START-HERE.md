# LearnMate 云端版快速开始

1. 在 Windows x64 电脑安装并打开 Docker Desktop，使用 Linux 容器模式。Docker Engine API 需为 1.49 或更新。 [Docker Desktop 安装说明](https://docs.docker.com/desktop/setup/install/windows-install/)
2. 将 `LearnMate-Cloud-Windows-x64.zip` 完整解压到一个可写目录，双击 `Start-LearnMate.cmd`。第一次启动会导入镜像、初始化学习数据库，然后自动打开浏览器。
3. 选择学生 A、学生 B 或教师。双击 `Stop-LearnMate.cmd` 可停止服务，从同一目录再次启动可继续学习。

只需安装 Docker Desktop。镜像和公共学习数据已随包提供，包含十个课程模块、61 篇资料、1,341 道题及教师实验数据。阅读课程、练习和查看记录可以离线进行。

## 启用云端 AI

登录后打开首页的「AI 设置」，选「免费云端 API」。输入自己的密钥，点击「验证并启用云端」。启用后可生成个性化学习计划或教师建议。每个身份单独设置。

- **豆包（火山方舟）**：填写方舟给出的文本模型 ID，例如 `doubao-seed-2-1-lite-260915`。先在方舟确认该模型的安心体验模式已开启且有试用额度。 [方舟开通管理](https://ark.volcengine.com/region:cn-beijing/openManagement)
- **OpenRouter**：填写 `openrouter/free` 或支持结构化输出的 `:free` 模型 ID。 [OpenRouter 密钥管理](https://openrouter.ai/keys)

云端调用需要网络。密钥保留在当次登录的服务端内存，退出、切换身份或服务重启后需要重新输入。没有启用云端时仍可使用离线规则。教师对照实验以 DEMO 模式运行。

如果 3100 已被占用，启动器会尝试附近的空闲端口并打开相应页面。也可以在终端运行 `.\Start-LearnMate.cmd -Port 3310` 指定端口。

保留 `.release-state.json` 和 Docker 的本包学习数据卷。要搬走自己的学习记录，请单独备份数据库。重新解压到空目录会创建独立的学习空间。

归档的 SHA-256 见同批交付的 `SHA256SUMS.txt`。收到包后可以用 PowerShell 的 `Get-FileHash` 核对。启动脚本也会检查包内文件和镜像。可审阅源码和可重建的课程缓存放在 `source.zip`。可在其中查看 `datasets/MANIFEST.md`、各题许可及项目交接记录。

如果 Windows 将 ZIP 标为来自互联网，请先核对 SHA-256，再在可信 ZIP 的「属性」中选择「解除锁定」后重新解压。启动入口仅对自己的 PowerShell 进程使用 RemoteSigned，学校或单位管理的脚本策略仍会生效。

如果启动窗口报错，确认 Docker Desktop 已就绪并查看窗口末尾的诊断。请使用启动器给出的 `127.0.0.1` 地址，以匹配本地演示登录来源。
