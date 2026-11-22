# LearnMate 开发交接

更新于 2026-11-23（北京时间）。当前分支 `main`，已完成 CH‑01，当前活跃变更为 `ch-02-materials-question-bank`，CH‑01 至 CH‑05 的既定开发范围已获授权。运行 `git log -1 --format=%H -- docs/HANDOFF.md` 可取得本交接对应的提交 SHA。

## 本轮成果与证据

- 实际仓库是 `D:\LearnMaterepo\repo`。原始三份 Markdown 保留。已用 SHA-256 确认 `AGENTS.md` 与 `docs/PROJECT_SPEC.md` 各自与源文件一致。项目目录及子目录未发现 `Proposal.pdf`。
- Git 2.53.0 与 OpenSpec 1.15.0 已初始化。OpenSpec 使用 Codex skills 和 `spec-driven` 工作流。`openspec status --change ch-01-foundation-identity` 显示 4/4，`openspec validate ch-01-foundation-identity --strict` 通过。
- Node.js 24.22.1、npm 11.19.1、uv 0.13.6 可用。`uv python find --no-project 3.12` 定位 Python 3.12.16，并已直接验证解释器和 pip。系统默认 Python 为 3.15，CH‑01 使用 uv 选定的 3.12。
- Docker Desktop 从停止状态启动。Docker 客户端和引擎均返回 29.8.2，Compose 为 5.6.0。`docker system df` 返回 6 个活跃容器和 5 个活跃卷，保留原有资源。项目镜像尚未拉取。
- D 盘余 27.00 GiB，C 盘余 10.94 GiB。Docker WSL 虚拟磁盘在 C 盘，合计约 11.43 GiB。检查到的 npm/uv 缓存很小，默认 Hugging Face、Ollama 与 Playwright 缓存目录不存在。启动 Docker 前约有 1.74 GiB 可用物理内存。
- 开发与验证进度见下方阶段记录。未调用付费 API。

## 额度耗尽时暂停与恢复

1. 在额度不足以完成下一小步时即暂停开发。保存改动，运行还能完成的最小相关测试，提交已验证的改动。在本文件记录分支、提交 SHA、未提交文件、实际测试结果、阻断点与下一条命令。已触达硬限制时，以上一次已保存的交接为准。
2. 以暂停时刻为起点，约五小时后检查一次 Codex Usage/重置提示。五小时是复查间隔。界面确认额度恢复后，在同一聊天发送下方续工指令。若仍受限，等待界面显示的实际重置时间，避免反复重试。
3. 续工指令为 “继续 LearnMate。先读 AGENTS.md、docs/HANDOFF.md 和当前 OpenSpec change，核对 Git 状态与上次测试，从交接里的下一条任务恢复。”
4. 额度恢复后沿用本项目既有授权。平台未提供可绑定本项目的额度恢复触发器，续工指令由用户在聊天中发送。

## 开发偏好

优先保证项目能运行并打通功能主流程。避免冗长或重复验证，优先运行当前改动影响的测试，只在结果失效时重跑。每阶段仍执行已批准的关键验收，集中记录实际结果一次。后续 CH‑01 至 CH‑05 可按既定范围连续推进，额外付费、公开发布、破坏性操作与重大架构变更仍需审批。

## CH‑01 实施结果

- Web 已在本机 http://127.0.0.1:3100 启动。原 3000 端口已被占用。完成本地学生 A、学生 B、教师入口、双语、键盘导航和最小工作台。
- 真实 PostgreSQL 已迁移，`vector` 为 0.8.7。重复种子仍为三名固定身份。停止数据库时健康接口返回 503，恢复后返回 200，学生 A 的 ID 保留。
- pytest 6/6、Playwright 2/2、Ruff、前端 ESLint 和生产构建通过。首次 Playwright 运行时浏览器下载尚未完成，下载完成后重新运行通过。
- 下一步为 CH‑02 的固定课程资料、来源引用与题库审核机制。模型仍处于 DEMO，学习题库与实验数据还未导入。
- 续工先运行 `git status --short --branch` 和 `openspec list`，打开活跃变更并从首项未完成任务恢复。后续无需重新申请既定阶段的开发批准。

## CH‑02 实施结果

- 已导入固定版本 Hugging Face NLP Course 的中英文课程资料。生产本地数据库中有 6 份上游资料和 253 个可引用段落。查找文本预处理、分类、评估术语后，引用可落到真实源文件行。
- 学生和教师可检索资料，教师可上传 128 KiB 限额内的 Markdown 或纯文本，并查看已索引资料。题库支持人工审核记录、冻结版本、教师分页和学生题面过滤。MCQ 按固定答案确定性评分。
- 功能验证为 pytest 9/9、Playwright 3/3、Ruff、ESLint、生产构建通过。随后调整课程 Playwright 用例兼容未来正式题库，针对性复跑 1/1 通过。
- 生产本地题库为 0。30 道带真实来源的双语候选题在 `datasets/question-bank.draft.json`。未填写人工审核记录。测试夹具与发布库隔离。
- OpenSpec 当前完成 5/7。阻断点是任务 2.3，需要逐题人工审核且至少两人抽样复核。拿到真实记录后，按 README 执行题库导入，核对 30 道题可用，完成 3.1 并归档，然后按已有授权进入 CH‑03。
- 当前网页地址为 http://127.0.0.1:3100。若进程已停止，按 README 启动。模式为 DEMO，未调用外部付费模型。
