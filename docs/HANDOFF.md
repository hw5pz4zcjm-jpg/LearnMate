# LearnMate 开发交接

更新于 2026-11-23（北京时间）。当前分支 `main`，活跃变更 `ch-01-foundation-identity`，状态为待用户批准。运行 `git log -1 --format=%H -- docs/HANDOFF.md` 可取得本交接对应的提交 SHA。

## 本轮成果与证据

- 实际仓库是 `D:\LearnMaterepo\repo`。原始三份 Markdown 保留。已用 SHA-256 确认 `AGENTS.md` 与 `docs/PROJECT_SPEC.md` 各自与源文件一致。项目目录及子目录未发现 `Proposal.pdf`。
- Git 2.53.0 与 OpenSpec 1.15.0 已初始化。OpenSpec 使用 Codex skills 和 `spec-driven` 工作流。`openspec status --change ch-01-foundation-identity` 显示 4/4，`openspec validate ch-01-foundation-identity --strict` 通过。
- Node.js 24.22.1、npm 11.19.1、uv 0.13.6 可用。`uv python find --no-project 3.12` 定位 Python 3.12.16，并已直接验证解释器和 pip。系统默认 Python 为 3.15，CH‑01 使用 uv 选定的 3.12。
- Docker Desktop 从停止状态启动。Docker 客户端和引擎均返回 29.8.2，Compose 为 5.6.0。`docker system df` 返回 6 个活跃容器和 5 个活跃卷，保留原有资源。项目镜像尚未拉取。
- D 盘余 27.00 GiB，C 盘余 10.94 GiB。Docker WSL 虚拟磁盘在 C 盘，合计约 11.43 GiB。检查到的 npm/uv 缓存很小，默认 Hugging Face、Ollama 与 Playwright 缓存目录不存在。启动 Docker 前约有 1.74 GiB 可用物理内存。
- 此轮只验证环境、文档与 OpenSpec。产品代码待审批，pytest/Playwright 未运行。尚未配置模型或导入资料，未调用付费 API。

## 续工入口

用户批准后在 `D:\LearnMaterepo\repo` 执行 `git status --short --branch`，再用 `$openspec-apply-change` 打开 `ch-01-foundation-identity`，从 `tasks.md` 中 1.1 开始。若默认 Windows 沙箱仍报 `CreateProcessWithLogonW failed: 1920`，先验证当前权限，再使用经审查的项目内命令。

## 额度耗尽时暂停与恢复

1. 在额度不足以完成下一小步时即暂停开发。保存改动，运行还能完成的最小相关测试，提交已验证的改动。在本文件记录分支、提交 SHA、未提交文件、实际测试结果、阻断点与下一条命令。已触达硬限制时，以上一次已保存的交接为准。
2. 以暂停时刻为起点，约五小时后检查一次 Codex Usage/重置提示。五小时是复查间隔。界面确认额度恢复后，在同一聊天发送下方续工指令。若仍受限，等待界面显示的实际重置时间，避免反复重试。
3. 续工指令为 “继续 LearnMate。先读 AGENTS.md、docs/HANDOFF.md 和当前 OpenSpec change，核对 Git 状态与上次测试，从交接里的下一条任务恢复。”
4. 在审批或其他阻断期间，额度恢复后仍沿用已有审批状态。
