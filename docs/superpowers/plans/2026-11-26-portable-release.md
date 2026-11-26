# 便携正式发布包 Implementation Plan
> 执行方式：主会话按任务实现，不开并行编码会话；收尾一次只读审查。
**Goal:** 交付可离线启动的Windows x64发布ZIP和独立可选AI ZIP。
**Architecture:** 独立Docker Compose + Next standalone + 冻结Python环境 + 离线初始化，文件与镜像双校验。
**Tech Stack:** 既有Next.js/FastAPI/PostgreSQL；Docker/PowerShell/.NET ZIP。
**Spec:** openspec/changes/ch-05-portable-release/design.md
## Constraints
不触碰开发数据、无付费/公开部署；只绑定127.0.0.1；不打包个人数据或.env；模型固定哈希和许可；DEMO真实性；只做相关功能验证。
## Review Focus
端口冲突、首次初始化失败、重启幂等、交付遗漏缓存、容器网络与Origin地址、未校验镜像、可选AI缺失/慢推理、路径含空格。
## Tasks
- [ ] 发布初始化与离线检查测试先失败；新增init入口、Dockerfile、Compose及容器构建配置，实际构建。
- [ ] 校验/端口/重启测试先失败；实现发布启动停止、白名单打包、源码与校验清单，生成新目录交付物。
- [ ] 独立端口与命名卷跑新学生→课程→答题→报告→隔离→停止重启；手机原文和目录验收。
- [ ] 打包固定模型和官方推理镜像，验证一次真实CPU推理及LOCAL接入。
- [ ] 中文说明、一次只读审查、备份现有进度、交接、提交和归档；交付ZIP路径、大小、哈希和限制。
