# LearnMate 快速开始

1. 在 Windows x64 电脑安装并打开最新版 Docker Desktop，使用 Linux 容器模式。使用现有版本时，Docker Engine API 需为 1.49 或更新。 [Docker Desktop 安装说明](https://docs.docker.com/desktop/setup/install/windows-install/)
2. 将 `LearnMate-Windows-x64.zip` 完整解压到一个可写目录。双击 `Start-LearnMate.cmd`。首次会导入镜像、创建独立数据库和写入课程数据。
3. 浏览器打开 [LearnMate](http://127.0.0.1:3100)。选择学生 A、学生 B 或教师。双击 `Stop-LearnMate.cmd` 停止服务，下次从同一目录启动可以继续使用原来的学习记录。

Docker Desktop 就绪后，基础包包含启动所需的镜像和学习数据，运行过程可离线。包含十个课程模块、61 篇中英文原文、1,341 道学习题及教师实验数据。基础包使用 DEMO 模式演示流程，实验准确率不会用模拟值填充。扩展题保留英文原文与来源，独立教师复核仍待完成。

真实本地 AI 需要同版本的 `LearnMate-AI-CPU-x64.zip`。解压到**基础包所在目录**，让其中的 `models` 目录与启动脚本同级，再双击 `Start-with-AI.cmd`。它使用 CPU 推理，建议预留 6 GB Docker 可用内存，在生成计划和教学建议时等待页面返回。用普通入口可以回到 DEMO。

如果 3100 已被占用，在解压目录打开终端执行 `.\Start-LearnMate.cmd -Port 3310`，或对 AI 入口追加相同参数，然后打开 [备用端口](http://127.0.0.1:3310)。

保留 `.release-state.json` 和 Docker 的本包学习数据卷。要搬走自己的学习记录，请单独备份数据库。重新解压到空目录会创建独立的学习空间。

归档的 SHA-256 见同批交付的 `SHA256SUMS.txt`。收到包后可以用 PowerShell 的 `Get-FileHash` 核对。启动脚本也会检查包内文件和镜像。可审阅源码和可重建的课程缓存放在 `source.zip`。可在其中查看 `datasets/MANIFEST.md`、各题许可及项目交接记录。

如果 Windows 将 ZIP 标为来自互联网，请先核对 SHA-256，再在可信 ZIP 的「属性」中选择「解除锁定」后重新解压。启动入口仅对自己的 PowerShell 进程使用 RemoteSigned，学校或单位管理的脚本策略仍会生效。

如果启动窗口报错，确认 Docker Desktop 已就绪并查看窗口末尾的诊断。请使用启动器给出的 `127.0.0.1` 地址，以匹配本地演示登录来源。
