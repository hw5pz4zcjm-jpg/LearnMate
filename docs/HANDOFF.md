# LearnMate 开发交接

更新于 2026-11-26（北京时间）。当前分支 `main`。正式发布包见文末及 release/START-HERE.md。CH‑02 的人工审核独立待办。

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
- OpenSpec 当前完成 5/7。阻断点是任务 2.3，需要逐题人工审核且至少两人抽样复核。拿到真实记录后，按 README 执行题库导入，核对 30 道题可用，完成 3.1 并归档。经单独授权，CH‑03 已使用测试题独立开发。
- 当前网页地址为 http://127.0.0.1:3100。若进程已停止，按 README 启动。模式为 DEMO，未调用外部付费模型。

## 前端视觉更新

- 根据用户要求，将首页、学生工作台、课程与教师页面调整为深色工作台。增加清晰的活动导航、课程快捷检索、珊瑚色强调，以及可随系统减少动态效果的过渡动画。
- 本轮验证为 ESLint、Next.js 生产构建、Playwright 3/3。另预览 1440 像素桌面和 390 像素手机课程页，检查快捷检索、无横向溢出和减少动态效果。
- 本轮是独立的前端调整，CH‑02 仍等待真实题库审核记录。

## 题库版本修正

- 题库现按实际发布顺序选择学生当前版本。教师可查看历史版本，重复导入不会提升旧版本优先级。PostgreSQL 测试覆盖先发布 v9、再发布 v10，内容测试 3/3、Ruff 和本地迁移及教师接口检查通过。CH‑02 仍需人工审核记录。

## CH‑03 自适应练习

- 用户已授权用本地测试题先实施 CH‑03。三个主题各有四道明确标记的测试练习，与 CH‑02 候选稿、正式题库和评估集独立。
- 六节点 LangGraph 记录真实流程。MCQ 使用固定答案，短答使用 rubric。无提示答对提高掌握度和难度，连续答错引导基础练习。会话、尝试、掌握度和节点轨迹写入 PostgreSQL。提交幂等，学生数据按会话身份隔离。
- 主流程验证为 pytest 12/12、Playwright 4/4。最后的历史详情更改重跑相关 pytest 2/2 和手机 Playwright 1/1。Ruff、ESLint 和生产构建通过。用已保存练习完成一次实际 API 进程重启并核对原记录 ID。
- 当前仅运行 DEMO。LOCAL/API 接口可配置，降级与最大重试用 mock 验证，尚无真实模型实验，未调用付费服务。
- 本地体验路径为 http://127.0.0.1:3100 → 学生 → 课程主题 → 开始练习。旧的开发配置可按 README 打开本地测试题。
- CH‑02 正式题库仍待真实审核。CH‑04 已在随后一轮完成。

## CH‑04 公开数据与对照评估

- Hugging Face 课程扩充到 12 份资料和 659 个原文段落。PostgreSQL 导入 PolyAI BANKING77 的 10,003 条训练行和 3,080 条测试行，共 77 类。源版本、许可和哈希见 datasets/MANIFEST.md。
- 教师面板支持 A/B/C 对照和 CSV/JSON，沿用登录鉴权。B/C 仅检索已隔离的训练集，测试标签只参与比较和展示。DEMO 的准确率显示 N/A。
- 使用本地 CPU 的 Qwen2.5-0.5B-Instruct Q4_K_M。初次真实运行 e5ad4898-1bf7-43fb-928f-61334e357b99 因无效标签部分完成。加入统一 JSON Schema 约束后的运行 be45cc2b-2a43-4716-8b90-0ef3bb14a49a 在固定六条样本上完成 18 项预测。A 为 3/6，B 为 6/6，C 为 6/6。结果仅适用于该六类小样本。
- 教师面板保留两次运行。第二次 JSON 和 CSV 已导出到本地 .cache。教学错因、下一步和简答指标缺少相应真值，均为 N/A。
- pytest 13/13，教师 Playwright 1/1，Ruff、ESLint 和生产构建均通过。CH‑02 候选题仍待人工审核。后续直接推进 CH‑05 的本地验收。

## CH‑05 本地演示交付

- Windows 本地启动、可选免费 CPU 推理和 PostgreSQL 备份脚本已验证。学生、教师、桌面及 390 像素手机演示已完成；Web 入口为 http://127.0.0.1:3100。
- 验收为 pytest 13/13、Playwright 5/5、Ruff、ESLint、生产构建。备份实际恢复到独立库，项目数据库停止时 HTTP 503，恢复后保留原真实实验的 18 条预测。完整证据见 docs/RELEASE_CHECK.md。
- CH‑02 仍等真实审核记录。拿到审核文件后按 README 入库并完成 CH‑02 的 2.3、3.1。公开托管需要单独授权。

## CH‑02 网页审核交接

- 已接通 http://127.0.0.1:3100/teacher/questions/review。选择教师后可逐题并排核查双语、答案或 rubric、固定原文，保存实际署名和意见。发布要求所有本批 30 道题通过、无待修改项，并至少一题完成两名实际审核人的抽样复核。
- 审核绑定题目和出处的内容指纹。统一署名格式避免同名变体被重复计算。发布前验证网页显示的出处与索引原文一致。测试数据库验证完整发布、幂等冻结和学生答案保密。
- pytest 14/14、审核页面的 390 像素 Playwright 场景 1/1、Ruff、ESLint 和 Next.js 构建通过。
- 实际审核状态为 0/30，正式题库为空。OpenSpec 为 6/8，下一步是 2.4 的实名或真实署名审核。审核人在页面完成记录并发布后，核对正式题目数、进行 3.1 最终验收并归档。

## 2026-11-24 题型与学习布局

- 课程概览提供选择题、简答题和资料入口。新的练习会话固定题型，Agent 后续只选择同类题。继续学习显示类型，答题页展示类型、进度和返回入口。历史混合会话保持可恢复。
- 新增会话题型迁移。pytest 15/15、Playwright 7/7、Ruff、ESLint 和生产构建通过。预览了 1440 像素桌面及 390 像素手机布局。
- 审核流程仍可独立进行，测试练习无需等待审核。接下来补齐教师的实际学习记录汇总。

## 2026-11-24 教师学习汇总

- 教师工作台按学生展示实际作答数、平均得分和最近活动，按主题及题型展示分组数据。测试练习明确标注。学生和访客无法访问汇总。
- PostgreSQL 验证保存一次 100 分记录后均分及次数准确，未作答学生均分为空。pytest 16/16，角色浏览器测试 2/2，Ruff、ESLint 和生产构建通过。
- 当前可用功能包括独立选择题、简答题、原文检索、进度、历史、教师汇总、资料导入、人工审核及真实 A/B/C 实验。CH‑02 仍待实际审核人的决定，审核齐备后继续发布与归档。额度余额当前工具不可读取。

## 2026-11-24 CH‑04 教学对照与 CH‑05 回归

- 已完成 ch-04-teaching-evaluation。原 BANKING77 对照继续可用，教师面板新增教学诊断数据集、A 直接评分、B 课程检索及 C 学习 LangGraph。六条合成用例独立于展示题库，人工标注导入也已支持，题面重合时双向阻止发布和导入。
- 真实本机运行 45517f63-e939-45c6-919f-da9bd1edd7bc 因 rubric 数量不匹配出现 C 降级，保留部分完成记录。增加 rubric 数量约束后，运行 9fc56790-88bf-4ce6-aec0-4d66e17ee485 完成 A/B/C 各 6 条有效输出。与合成参考完全一致的数量分别为 0、0、2。正式教学指标为 N/A，结果仅用于流程检查。
- 当前数据是 synthetic，未声称人工标注。JSON 和 CSV 证据位于 .cache/teaching-evaluation-final.json、.cache/teaching-evaluation-final.csv，教师页面可下载同样结果。
- pytest 19/19，Playwright 8/8，Ruff、ESLint、生产构建通过。手机结果页面已检查 390 像素无横向溢出。新数据库备份为 backups/learnmate-20261124-104036-b3bf16fb.dump（579000 字节）。
- CH‑02 审核为独立内容待办，不阻断后续工程工作。CH‑03 学习闭环、CH‑04 分类与教学对照、CH‑05 本地交付均已有可运行版本及验收。后续沿用已授权范围，按具体功能缺口或问题继续，公开托管仍需独立授权。

## 2026-11-24 课程章节阅读

- 课程资料页增加按当前主题、当前语言列出的章节目录。每页阅读六条按原文行号排序的段落，保留完整课程与行段链接。支持下一页、返回及切换语言。
- 来源及段落接口有登录保护并检查主题与语言。新增数据库功能测试通过，手机阅读及既有资料搜索浏览器测试 2/2。Ruff、ESLint 和生产构建通过。

## 2026-11-24 有原文依据的练习提示

- 提示可显示当前题目的固定证据或相关课程原文，带精确来源链接，刷新后恢复已有提示。接口沿用学生会话鉴权，响应不返回答案键或评分 rubric；缺少证据时保留通用提示。
- pytest 20/20，手机练习与课程阅读场景 3/3，Ruff、ESLint 和生产构建通过。本次不增加模型调用。
- 课程资料现可按章节直接阅读、分页和检索，再进入分开的选择题与简答题。正式题库审核独立保留，后续工程任务继续按已有授权推进。

## 2026-11-24 提交质量核查

已将真实实现、内容与实验缺口记录于 docs/SUBMISSION_READINESS.md。修复测试选择题正确答案总在第一位的问题，保持会话刷新顺序和评分合同。教师评分细则尚待用户提供。
本轮定向后端回归 4/4、手机练习浏览器测试 2/2、Ruff 通过。


## 2026-11-25 连续练习、整组报告与课程题

用户要求修复推荐外链、逐题中断、无完整评价，并追加全量修复不相关解析/提示及日常题源。本轮按既有自动批准完成 ch-03-continuous-practice。

- 逐题提交后直接进入下一题，进度持久化；完成后进入 /practice/<id>/results。报告显示实际正确率、平均分、提示次数、概念分组和逐题解析。引用在折叠原文中独立呈现，标明语言，推荐按钮直接开启错题巩固；全对可再练原题组。
- 巩固会话持久化 question_ids/source_session_id，保留版本与题型，重复启动复用未完成组。模糊短答也允许本轮结束，旧会话与学习记录保留。断网响应丢失可幂等重试，过期题409同步服务器当前状态。
- 日常入口已接入 public-hf-course-v2，共43道双语课程练习（预处理14、分类19、评估10；37选择、6简答）。13道为官方测验，30道为公开课程改编，明确 local_review=pending。正式人工审核库仍独立，候选题审核未完成，未伪造审核人。旧测试会话保留；回课程新开即可使用课程题。
- 所有43道课程题与12道测试题补充专属提示/解释。原始测验保留逐选项解释，并核对固定原文、哈希、许可和答案键。测试题使用逐语言精确证据；改编题保留核对出处。旧历史/报告也读取修正后的解释与证据，缺证据时不返回宽泛检索替代。
- 新增迁移0011/0012已应用，公开题库与原审核库分开冻结。Windows启动脚本和README加入 app.public_bank；导入已验证幂等。新增解释字段采用兼容序列化，原冻结教学数据集可继续导入。公开题与教学评估题面进行双向隔离。
- 独立只读审查发现长简答超过600字的报告失败，已先用测试重现并改为独立2000字答案类型，保留完整作答，覆盖报告及巩固。
- 最终后端 pytest 27/27、Ruff、ESLint、Next生产构建通过。浏览器3个连续/手机/双语/重试场景与1个正常公开课程整轮场景分别通过。真实截图为 .cache/practice-report-mobile.png 和 desktop.png。截图成绩来自脚本按固定答案进行界面验收，不是AI性能或真实学生效果。
- 应用入口仍为 http://127.0.0.1:3100，API 8000，现有免费CPU模型8085。未新增依赖或付费调用。提交质量和来源清单已更新。

续工读取本节和最新Git记录；CH-02真实人工审核仍为独立内容待办，不阻断工程。研究型主动诊断尚未实现；当前可继续收集真实审核与教学评估数据。请勿将本轮UI脚本结果当作学习效果。

本轮数据库备份：backups/learnmate-20261125-014128-e68ea16c.dump，650518字节。OpenSpec已同步至 practice-session-review 并归档为2026-11-25-ch-03-continuous-practice。

本轮已验证实现提交：58b24e4（continuous course practice and grounded session reports）。上游原始文件已设置 -text 保留字节，并核对 Git 暂存区内的题源及许可哈希。

## 2026-11-25 模块化学习交接（当前状态）

本轮 change 为 ch-03-modular-learning。当前 nlp-foundations-v2 + public-hf-course-v4，旧课程v1及旧题库/会话保留。10个双语模块（预处理3、分类4、评估3）串起目标、讲解、手算例题、误区、自查、对应原文及限定选择题检测。43题全部唯一归属；短答独立，评分为参考，不计模块通过。16份固定原文共859检索段；模块阅读按26段固定范围保留代码，不用检索碎片拼接讲义。

关键路径：学生 → /learn/preprocessing → 词元、词表与输入ID → 原文 → 已读 → 3题模块检测 → 报告 → 返回讲义或建议继续。每题可返回其所属模块。阅读和检测隔离保存；最近完整检测≥80且已读才完成，错题子集满分不替代整组成绩。教师可预览讲义，不写学生进度。

新增 app/curriculum.py、learning_routes.py、0013迁移、20份双语讲义及冻结清单、Markdown组件和模块页；practice/report保留模块与版本。启动脚本增加 python -m app.curriculum。新依赖仅 react-markdown10.1.0、remark-gfm4.0.1（MIT），不执行MDX。课程内容使用 -text 保留哈希，注册后冻结。

准确性修正：中文原文隐藏状态/模型头混淆用讲义显式纠正；中文基础模型题范围补齐；检查点兼容题改为有条件的课程改编；上游原题逐选项解析核对固定源文件；原文重复代码标记及行号残留只在显示层清除。当前公开题为12上游+31改编，人工审核待完成。只读审查所发现的题干范围问题已用失败/通过回归解决。

最终 pytest35/35、Ruff、ESLint、生产构建通过。本轮全量Playwright13/13通过，最终版本再定向2/2模块场景通过。截图 .cache/module-lesson-mobile.png 和 desktop.png。UI固定答案不代表模型性能。测试夹具只重置 learnmate_test 的演示学生数据，修复重复运行受上次测试残留影响的问题。

API8000、Web3100、本地模型8085继续运行。最新备份 backups/learnmate-20261125-023805-463c2f2f.dump，754499字节。本轮未付费、未公开发布、未清理用户数据。代码提交及OpenSpec归档记录见本节后续。

下一项有价值的工作是由真实教师逐模块核查讲义及30题候选并留署名审核，再收集独立学生作答和试用反馈。CH-02人工审核保持6/8；不伪造审核与教学效果。当前本地演示身份、轻量检索和小模型能力限制仍见 SUBMISSION_READINESS.md。恢复时先读本节及最新git log，不重做已通过的全部检查。

OpenSpec已同步 modular-curriculum 并归档至 openspec/changes/archive/2026-11-25-ch-03-modular-learning；14项主规格严格校验通过。Git暂存的两个课程版本共42个讲义/题库文件哈希均与冻结清单一致。

本轮已验证实现提交：ca2fde3（source-grounded modules to learning and assessment）。规格已归档，后续先进行实际内容审核和学生试用，不重复构建同一模块。

## 2026-11-25 千题扩展与错因推荐（当前续工入口）
当前open-ml-recall-v2新增1101道英文单选/判断，32个细分skill；加43道原课程题，共1144道去重知识题。题库Web页 http://127.0.0.1:3100/question-bank ，每轮≤10题。学生侧边栏和课程概览都有入口。现有Web架构、手机响应式保留，没有开发原生手机App。

公开固定源为ml-recall提交75dab4b8e0f0d65fff03404744ec45f0df7bc756，含Hugging Face/Microsoft/Google/D2L/MMLU等社区整理改编及原创题；全1101题仅有上游AI检查，界面明确英文原题和独立人审待完成。混合许可逐题保留，含NC/SA，当前仅本地非商业课程使用。数据哈希、出处、答案与解释对照见datasets/open-bank，方法见docs/OPEN_BANK.md。33道缺图题已排除，旧v1快照和已存会话保留，不计重复题量。

新增app/open_bank.py、open_practice.py、remediation.py、0014迁移，复用会话和评分。LangGraph诊断保存所选错误选项解释；候选同skill、不同原题、非同文、非该学生已答。按错项解释词项重合优先，再按难度和稳定ID；缺乏具体依据时标“同知识点”，缺题明确说明。原题订正和不同题推荐分开，单题子会话不改变模块完整检测。多个待完成推荐先预留候选，完成其中一道后仍可恢复其他推荐。

冻结数据持久化到open_question_banks；JSONB用排序键计算稳定哈希。启动脚本增加python -m app.open_bank；正常启动无需模型生成题。英文长解析不截断，Markdown/数学可信模式关闭；源题要求不打乱的选项保持原序。旧题面不返回空origin，保留原接口契约。

最终完整pytest44/44。全量浏览器14/15通过，数学脚本缺Origin被403后修正脚本，定向2/2通过。ESLint、生产构建、Ruff通过，npm audit 0漏洞。只读审查两个P2均已用失败/通过回归修复。截图.cache/remediation-mobile.png、open-bank-math-mobile.png，固定答案仅工程验收。备份learnmate-20261125-121320-91724ec1.dump为2156624字节。未付费、未公开部署、未删除用户数据。

下一步优先真实教师复核新旧题库及讲义、补充误区人工标签、真实学生试用；不要将规则匹配称为LLM精准诊断或宣称100%知识正确。原CH-02仍6/8等待真实审核，后续从本节恢复，避免重复全量验证。归档及Git提交记录在本节后续。

补充核查：核心课程的句对/GLUE/数据划分/padding增加知识子项约束，不能仅因同大类推荐无关任务；新增失败/通过测试。英文长题来源说明默认折叠，题面显示英文与AI检查标签，操作按钮不再吸底覆盖正文；浏览器新增不遮挡断言。

本轮已验证实现提交：6f6573c（public knowledge bank and mistake-based new-question practice）。OpenSpec已归档2026-11-25-ch-03-open-bank-remediation，16项主规格严格校验通过。Git暂存的当前题库、原始题目记录和许可文件哈希已核对。最终Web两项推荐/数学场景及不遮挡断言通过，ESLint和生产构建通过。

## 2026-11-25 个性化Agent与4B升级（当前续工入口）

本轮 ch-03-personalized-agent 的5项任务已完成。新增迁移0015、app/knowledge.py、personalized_context.py、personalized_graph.py、personalized_routes.py及双语学习画像/报告计划。BKT分skill保存独立、提示和重复题证据；首次启动回填144条观察，随后回填0条。历史按时间重放，参数未拟合，不代表真实学生掌握真值。原作答、成绩和题库不改写。

学生进入 http://127.0.0.1:3100/learning-profile 保存目标、分钟预算和英文偏好。完成模块/普通练习后，在报告「个性化下一步」选题、填写可选自述并生成计划。真实四节点LangGraph读取个人证据、受限检索课程和至多5个固定候选、调用本地模型、验证并保存；展示基础/同类/提高/回学/澄清、理由、可能误区、个人快照、出处和模型轨迹。执行进入指定单题或真实课程；刷新不推理、重复执行恢复、已答/已占用返回409，单题不替代完整模块分数。

用户核查安全拦截并明确要求继续后，固定模型及两个CUDA包逐一通过SHA-256，未修改安全软件配置或放行规则。免费本地Qwen3-4B-Instruct-2507 Q4_K_M revision a06e946bb6b655725eafa393f4a9745d460374c9 已在8086运行，GPU显存约3119 MiB。启动命令为 pwsh -NoProfile -File scripts/Start-LearnMate.ps1 -PersonalizedModel -SkipInstall。API8000与Web3100正常；旧0.5B/8085已停止，旧权重保留备用。下载与运行方法见README、datasets/personalization-model.json和PERSONALIZATION_NOTES。

实际4B首次计划因advance没有题号进入明确规则降级，已先失败/通过修复输出schema为必填候选，并强调当前作答事实优先于历史概率。最终真实计划 b8cf82db-1d79-47f3-a663-fb7f3245215a 为local_model，模型learnmate-personalizer，similar目标hf-c2-q9已执行；完整本地证据.cache/live-4b-learning-plan.json，截图.cache/personalized-plan-mobile.png。这证明真实推理与执行链路，不是教学准确率。浏览器固定答案操作污染了本地演示账户历史，不能拿这些记录作真实学生实验。

验证：本轮完整pytest53/53；最终模型schema/提示修改后定向知识、模型、计划数据库测试9/9，Ruff通过。完整Playwright16/16，最终4B修复后个性化场景再定向1/1通过，含390像素无溢出及单题不覆盖原0分。ESLint和生产构建通过。只读审查三项P2（历史回填顺序、缓存缺少活动/知识快照、分配与执行锁不一致）均通过失败/通过回归修复；实际并发数据库测试验证409防重复分配。

只清理本项目npm缓存585551338字节及已解压CUDA压缩包/下载探针751832172字节，合计1337383510字节。未删除运行库、模型、学习数据及旧备份；D盘当次余72.34 GiB。新数据库备份backups/learnmate-20261125-164458-b7ad2b6c.dump为2226115字节，PGDMP头检查通过；本轮没有重复整库恢复演练。

后续优先：真实教师复核题库/讲义；以独立学生记录校准知识/难度参数；用独立人工标注测试诊断与动作质量。当前1144道知识题、10模块保持原范围，1101道扩展题仅上游AI检查，CH-02仍6/8等待真实人审。不要将候选词项检索称为语义重排，不宣称LLM每次一定给出准确教学建议。API最多两次本地推理，失败显示规则降级，无付费调用或公开部署。

恢复先看本节、最新git log和openspec list，不重复读取全套文档或重跑未受影响测试。已完成本轮工程切片，后续内容审核及真实教学效果需要真实证据。提交和归档记录在本节后续补充。

本轮已验证功能提交171f55d（persistent personalized learning agent and local 4B runtime）。规格已同步至openspec/specs/personalized-learning，变更归档至openspec/changes/archive/2026-11-25-ch-03-personalized-agent；17项主规格严格校验全部通过。当前未归档项只剩CH-02人工审核6/8。后续提交仅保存本段交接与归档文件，不再重复已通过的产品测试。

## 2026-11-25 学习体验与教师画像（当前续工入口）

本轮change为ch-05-teacher-insights-ux，完成用户四项要求。学习正文精简重复审核、许可、估计及实现说明，详细事实保留于可展开来源/方法；来源和完整解析未删除。报告顺序为成绩概览→逐题解析（首道错题默认展开）→个性化计划→原题订正→折叠同类备选→知识点表现。删除重复错题列表及逐题重复评分元信息。首页是唯一身份选择/退出入口，其他页面顶部显示当前身份，通过首页导航切换。

教师工作台学生卡片增加「查看画像与教学建议」，地址/teacher/students/student-a或student-b。新增teacher_profiles.py、0016_teacher_insights迁移及双语详情页。教师只读查看该学生偏好、BKT状态、各知识点最近最多5次独立作答（含正确/错误）、固定正确解析及错项反馈、已有课程入口。学生/访客拒绝访问，非学生目标404；不修改学生记录。

「生成教学建议」显式调用免费本地4B模型，概括最多3个关注知识点，优先给出1项详细教学安排。最多500输出tokens、单次13秒、最多2次；知识点和attempt_id白名单校验。相同证据指纹复用，新记录标过期，GET不推理；读取优先当前指纹，恢复旧偏好后刷新保持对应缓存。专用教师/学生组合锁不锁住学生提交。建议链接按真实证据ID展开作答，含正确作答。方法见docs/TEACHER_GUIDANCE.md。

质量修复：人工检查发现只传错项“No, that's the normalization step.”会让模型混淆预分词和归一化，已为教师建议及学生计划补齐完整正确解析并升级缓存版本，明确区分否定反馈。模型800tokens截断及两次请求超过Web代理限时，改为一次优先安排及500tokens/13秒。长解析由600字短类型改用4000字内容类型。只读审查3项P2（跨知识点窗口挤掉错答、旧偏好缓存刷新错误、正确证据无法查看）均用失败/通过回归修复；70道真实测试库API作答验证跨知识点窗口。

本轮完整pytest56/56及Playwright18/18通过；之后正确解析/长内容修复相关10项通过，最终审查修复后教师6/6通过，最终教师手机/双语/精确证据展开1/1通过，学生规划新输入浏览器1/1通过。最终Ruff、ESLint、Next.js生产构建与变更严格校验通过。未重跑未受影响的全量测试，不将新增后的59项称为一次全量通过。

真实4B教师建议c3978bca-2a09-425c-b83b-51fca719e540，source=local_model，已保存.cache/live-teacher-guidance.json；最终教师浏览器约11.9秒完成，截图.cache/teacher-profile-mobile.png和desktop.png，报告截图.cache/focused-report-mobile.png。新备份backups/learnmate-20261125-175619-ae16f7ae.dump为2260175字节，PGDMP头检查通过，本轮不重复恢复演练。API8000/Web3100/模型8086可用，无付费API、公开发布或数据清理。

后续仍优先真实教师内容审核与独立学生试用。当前关注阈值0.6和BKT未校准，模型建议需教师核查，演示账户的脚本作答不能用于真实教学效果结论。CH-02继续6/8，不伪造审核。恢复先读本节和git log，按用户偏好避免重复验证。提交与归档编号在本节后续。

本轮功能提交cd55b83（streamline learning reports and add evidence-based teacher guidance）。focused-learning和teacher-student-profiles主规格已同步，归档openspec/changes/archive/2026-11-25-ch-05-teacher-insights-ux，19项主规格严格校验全部通过；剩余未归档仅CH-02人工审核6/8。后续提交仅保存本段交接与规格归档，不重复产品测试。

## 2026-11-25 引导式工作台与可搜索题库（当前续工入口）

change为ch-05-guided-study-home。阅读Codecademy、Brilliant、Khan Academy官方产品说明，采用最近课程续学、有序路径及跨页面进度原则；具体链接和取舍见docs/UX_REFERENCES.md，没有声称登录后产品全流程实测或复制品牌资产。

新增GET /api/students/me/study-home与study_home.py，只读汇总当前冻结课程的10个ModuleCard、已读/通过/完成数、本人最近未完成非测试会话和最近保存计划。学生401/403边界与数据隔离有效，GET不写入或调用模型。导航优先续答，否则按目录进入首个未完成模块：已读待检测、完整检测未通过回学、全部完成转扩展练习。复用progress_for，子集满分不替代原完整检测，旧规则掌握分和原始概念ID不再充当工作台进度。

新增study-dashboard.tsx、guided-study.css，首屏主行动和进度，三主题模块路径，已保存计划入口及实际模型/规则来源。普通导航按记录选择，不包装为新AI规划。报告增加#personalized-plan锚点；计划仍需显式执行并受原接口校验。保留深色风格、主题入口、双语、减少动态效果和手机适配。

新增searchable-question-bank.tsx：32个知识点按中英文名称、ID和主题即时筛选，查询和主题写入URL，刷新及切换语言保留；无匹配可清除。仅搜索目录，不宣称1101道题全文检索；不请求答案、不增加模型或数据依赖。保留英文题源与审核/许可详情。

验证：新增后端2项先404失败后通过，最终相关后端8/8（学习汇总、模块、计划）通过，Ruff通过。新增手机浏览器2/2（首屏主行动、十模块、续答刷新、双语、搜索、主题、URL、空态、清除）及受影响的原有8/8（身份/原文/模块/计划/同类题/数学）通过，共10个不同浏览器场景。ESLint、TypeScript和生产构建通过。一次只读审查未发现P1/P2。未重复运行无关全量，不声称本轮完整61项后端或20项浏览器均已全跑。

桌面/手机截图.cache/guided-dashboard-desktop.png、guided-dashboard-mobile.png及searchable-bank-mobile.png已保存并核对布局。新备份backups/learnmate-20261125-214737-ce850b7b.dump为2265157字节，PGDMP头校验通过；本轮不重复恢复。D盘当次余71.85GiB，无新依赖、迁移、模型下载、付费调用、公开发布或数据清理。

后续优先真实课程内容复核与独立学生试用，CH-02仍6/8。模型、题库与BKT的既有限制不变。恢复先读本节和最新git log，不重做已通过验证；提交与规格归档编号在后续补充。

本轮功能提交7b636a4（guide study continuation and searchable skill directory）。guided-study主规格已同步，归档openspec/changes/archive/2026-11-25-ch-05-guided-study-home，20项主规格严格校验全部通过。剩余未归档仅CH-02人工审核6/8。后续交接提交仅记录本段与归档，不重复产品测试。

## 2026-11-26 先推荐再自愿补充

change为ch-03-recommend-before-clarify。用户明确成功指“推荐解决错因”，不是下题答对。已实现推荐优先和未校准有效性把握；没有效果核验数据，真实成功概率仍不可估，API固定probability=null/calibrated=false，不能称为已计算的成功率。说明在docs/RECOMMENDATION_CONFIDENCE.md。

动态schema根据可行动内容限制选择，有候选/讲义/本人解析时不接受clarify，即使思路为空或“随便选的”也先推荐。新增answer_review_url，只链接已完成本人报告，缺新题可回看固定解析，不用无关外链代替。当前题解析锚点执行和刷新可展开；权限、评分、单题成绩边界保持。

LangGraph新增assess_recommendation第五节点，模型一次返回活动和low/medium/high自评及双语理由，第五节点只整理保存。失败为unknown并明确规则来源，低/未知时invite_more_context=true。500tokens/13秒/最多2次；不新增模型调用。UI先呈现活动、把握和执行按钮，再在最末提供补充/暂不补充；补充后显式生成新计划。当前得分/历史独立记录分开，BKT百分比移到详情。

兼容旧计划无评估字段；旧clarify-only在界面不再形成必须补充的门槛。新缓存版本personalized-plan-v3-recommend-first-grounded使相同输入可获得新流程，旧记录不删改。刷新读取保存结果，无推理。

验证：后端相关10/10（图与真实PostgreSQL计划接口）通过，包含模糊原因、非法clarify回退、无候选解析执行、概率空值、高把握不追问、补充重生成、幂等、隔离及成绩边界。最终4项手机浏览器通过：原报告顺序、原个人规划、新真实4B猜测推荐、DEMO低/未知把握末尾补充及解析执行。ESLint、Ruff、生产构建及变更严格校验通过，一次只读审查无P1/P2。按用户偏好仅验证相关项，不重复无关全量。

真实4B计划b526007d-305b-4888-93cd-6f968c0f5181，输入“我是随便选的”，给出foundation、模型自评medium，没有强制追问；完整证据.cache/live-recommend-first-plan.json，截图.cache/recommend-first-mobile.png。DEMO用例明确离线，仅验证低把握交互，不计AI表现。备份backups/learnmate-20261126-105930-280d7bfe.dump为2277943字节，PGDMP检查通过，本轮不重复恢复。D盘余71.85GiB，无迁移、新依赖、付费调用或数据清理。

后续需要真实教师核验错因、独立后测和足够样本才可校准推荐解决问题的概率；当前仅保存数据契约和原计划/执行关联，没有完成因果概率计算。CH-02人审仍6/8。恢复先读本节和最新git log，不重复文档和已通过测试。提交/归档编号在后续补充。

本轮功能提交d49350d（recommend before optional clarification and disclose assessment uncertainty）。personalized-learning增量已同步，原要求与Purpose保留；归档openspec/changes/archive/2026-11-26-ch-03-recommend-before-clarify，20项主规格严格校验通过。仅CH-02人审6/8仍未归档。后续提交仅保存本段与归档，不重复产品测试。

## 2026-11-26 学习资料与题库扩容

用户要求只丰富可学习内容。本轮HF固定版本中英文正文16→61份（新增45），可检索原文859→2797段；包括数据集操作、FAISS语义检索、WordPiece、Unigram、分词器训练、Token分类与训练调试。原十模块、20份讲义和43道双语检测题保持冻结。官方中英第一章目录不同，逐语言选择有效正文，排除英语独立测验。下载脚本核对固定提交Git blob及SHA-256，导入继续核对SHA-256。

扩展库open-ml-recall-v3为1298题/38技能，比v2新增197题/6技能：聚类21、决策树与集成42、线性代数34、优化57、网络结构20、模型解释23。加43道原课程题共1341道去重知识题。每题保留固定答案、完整原解析、来源行链接、逐题许可；1298题均仅上游claude检查，独立教师复核待完成，英文原题不冒充双语翻译。v1/v2快照保留，测试逐字段确认v2全部1101题完整包含于v3。

真实learnmate数据库已重复导入，第二次题库新增0、段落计数不变。导入前111个学习会话ID/绑定版本全部保留；重载API后实际读取已有v2会话成功。新增六类目录可开始练习，聚类整轮答错后可执行未做的同skill不同题推荐；测试使用DEMO验证流程，不产生AI教学性能数据。原个性化4B服务配置保留，没有付费调用、新依赖或迁移。

验证：相关pytest 14/14（资料、转换忠实、冻结、六主题练习、推荐、隔离）；手机浏览器4/4（新增主题练习、新WordPiece双语原文、目录筛选/恢复、阅读翻页），390px无横向溢出。Ruff、ESLint、Next.js生产构建通过；一次只读审查未发现重要问题。证据.cache/content-expansion-import.json和.cache/expanded-course-mobile.png。按偏好不重复无关全量验证。

扩容前备份backups/learnmate-20261126-115551-81380666.dump；扩容后backups/learnmate-20261126-120057-3fef3d01.dump（3589393字节，PGDMP检查通过）。D盘实际余约71.7GiB，不做数据清理。内容来源与许可详见datasets/MANIFEST.md和docs/OPEN_BANK.md。体验http://127.0.0.1:3100/question-bank；原文从课程→课程资料→查看全部原始资料进入。

后续只需完成真实教师复核与学生效果验证；不把工程完成冒充人审或真实教学效果。CH-02原人审仍6/8。功能提交e92fee3，本轮OpenSpec ch-02-expand-learning-content的两个新增要求同步至course-reading及extended-question-bank，保留原Purpose和全部既有要求；归档路径openspec/changes/archive/2026-11-26-ch-02-expand-learning-content。续工先读本节及最新git log，避免重复已通过测试。

## 2026-11-26 正式发布包：暂停时的历史记录

状态：用户说“先暂停记忆目前进度，等会我会给你重新开始指令”。立即暂停，不自动继续、不安排重试或定时恢复；只有用户重新开始后继续。既有Web/API/数据库/8086模型不停止、不删改。正式发布ZIP尚未生成，不可声称已经交付。

已批准目标：Windows x64接收者只准备Docker Desktop，解压离线基础包即可启动生产Web/API/独立PostgreSQL，附完整源码、课程题库、许可、SHA-256、启动/停止与中文说明；可选独立4B CPU AI包，基础模式明确DEMO。不打包个人学习记录/.env，不用付费API，不公开发布。端口默认3100、验收用3310，内部网络禁止外连，独立命名卷保留记录。继续沿用用户减少重复验证、自动批准普通开发的偏好。

本轮OpenSpec为openspec/changes/ch-05-portable-release，proposal/design/specs/tasks齐全，严格校验已通过，5项任务未标完成。唯一改动能力为local-demo-release的3个ADDED要求；specs指令rules未配置，后续归档复用已读取规则。计划docs/superpowers/plans/2026-11-26-portable-release.md。CH-02人审6/8继续单独待办，不误归档。

已保存代码：services/api/app/release_init.py（启动先检查HF/BANKING77离线文件及哈希，迁移并复用既有导入器，事务幂等）；tests/test_release_init.py；.dockerignore白名单；release/Dockerfile.api、Dockerfile.web、compose.yaml；apps/web/next.config.ts仅LEARNMATE_STANDALONE=1启用standalone。课程快照和上游实际在datasets/curriculum、datasets/upstream，已修正最初误写的两个COPY。

验证：先RED缺模块，随后发布离线数据检查pytest 3/3通过（正常、缺失、篡改且不得联网），Ruff针对新Python两文件通过。API镜像已实际构建成功learnmate-api:release-candidate，image inspect ID为sha256:ed4c74fef48d0a0e8411ed9788440a7613503acc4c4cea8f303819e04a08946c；日志.cache/release-api-build.log和.cache/release-api-build-error.log。尚未构建Web镜像，未运行发布Compose、启动/停止/打包脚本和真实用户流程；不得把3项小测试视作发布验收完成。

已下载固定基础镜像python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64和node:24.22.1-bookworm-slim@sha256:be8204d4bd327363357f532187b752ff62759c31bedf98e9e18fc08c9cbd605c。官方模型server-b12651标签不存在；已查询官方server多平台清单，选Linux amd64固定ghcr.io/ggml-org/llama.cpp:server@sha256:8088e24a4a458a35eea1b6b9e9c333876da2a0cf4c77ca8e79fcab7cc4a097c8（不冒充b12651）。后台pull进程23048按暂停要求停止，镜像尚未完整生成，下载层保留；下次先inspect再决定是否重启同一固定pull。日志.cache/release-model-pull*.log。API构建进程19584在暂停前已自然完成，无后台本轮任务需继续。

可选权重复用.cache/models/qwen3-4b-instruct-2507-q4_k_m.gguf；固定来源、2497281120字节及SHA见datasets/personalization-model.json。计划模型容器CPU、私网端口8080，不映射宿主，不影响正在运行的Windows GPU模型。需实际CPU推理验证并说明速度；模型包生成尚未开始。

恢复后的下一步：先git status/log、Docker镜像及C/D剩余空间；不要重跑已通过无关测试。构建Web候选镜像，再实现release/Common.ps1、Start/Stop脚本、cmd入口和Build-Release.ps1，白名单输出releases目录并加入.gitignore；生成源码ZIP、镜像tar、清单。先在路径含空格的新目录、3310端口、独立项目名与卷验收：空白学生/1341题/61资料/10模块、答题报告、隔离、持久化、损坏包拒绝/端口冲突，浏览器只跑相关项；完成可选CPU AI真实验证。一次只读审查后提交交付物信息、同步规格归档。未测试的Compose/镜像配置可能仍有问题，应以真实启动结果修复，禁止假报成功。

空间初查D约71.65GiB、C约10.03GiB空闲；Docker已有其他活跃项目，不做全局prune、删卷或目录清理。源码WIP与本节一并提交，准确提交号用git log -1获取。之前稳定功能提交e92fee3、归档5a9a359，供核对；不回滚覆盖用户文件。

## 2026-11-26 正式发布包：恢复后的交付

用户发出“继续”后完成 release/START-HERE.md 与 scripts/Build-Release.ps1。正式产物为 releases/LearnMate-0.1.0-7147e2ba 中的 LearnMate-Windows-x64.zip（350942656 字节）、LearnMate-AI-CPU-x64.zip（2928219173 字节）、START-HERE.md 和 SHA256SUMS.txt。包内源代码提交 7147e2ba，外层目录提供实际 SHA-256。基础包包含三张 amd64 镜像、课程和评估数据与源码。可选包含同版 Qwen3-4B GGUF 与固定 Linux CPU llama.cpp b12723 镜像和许可。

本机最终基础 ZIP 在带空格的新目录完成导入三个镜像、创建新 PostgreSQL 卷并用实际 Windows PowerShell 5.1 双击入口启动。使用 3311 端口，48.4 秒至网页与 API 就绪。日志确认 66 个固定资源文件、61 篇资料、2797 段、1341 题和十模块。离线数据 pytest 3/3 与 Ruff 通过，两个生产镜像构建完成。发布候选入口在独立 3310 端口走查空白学生、阅读、聚类整轮练习及评分、学生隔离、教师 A/B/C DEMO、390px 手机双语页面。验证端口冲突、文件损坏和缺失可选 AI 包会报错退出。停止后以 AI 入口重启，原成绩保留。

实际 CPU 计划在 3310 从发布候选容器生成，结果 decision_source=local_model，耗时 107.9 秒，证据 .cache/release/cpu-learning-plan.json。正式 AI ZIP 复用同一已验证的模型权重和镜像，完成同版本清单和哈希校验。没有由这次推理推断真实教学效果。两组验收容器已停止，原开发网页 3100 返回 HTTP 200、API 数据库就绪且 LOCAL 模式可用。目标仅本机演示，独立教师复核与真实教学效果验证仍待完成。

## 2026-11-26 本机 AI 设置

用户明确要求本机网页加入 API 选择，暂不重新打包。首页登录后打开 http://127.0.0.1:3100/ai-settings，选择本机、离线规则或 OpenRouter 免费 API。连接测试只发送示例，验证通过后仍须点击应用。只允许 openrouter/free 或格式有效的 :free 模型，固定 OpenRouter HTTPS 地址，零价上限、不收集路由限制、单次请求、Pydantic 结果校验。密钥只保存在当前登录的后端内存。退出、切换身份或重启清除；付费模型在网络请求前拒绝。

会话设置只影响显式生成的学生计划、教师建议。云端发送必要的结构化练习证据，不发送填入的错因或简答正文，教师作答引用使用临时别名，再映射到本地。界面和保存记录区分本地、云端及规则来源。现有 GPU 8086 保留为本机模式，课程、判分、教师实验与原 ZIP 沿用已有设置。API 已重载，本机健康检查显示 LOCAL。

验证：18 项相关 pytest 通过，补上云端生成限流降级检查后 2 项专项 pytest 再通过；Ruff、ESLint、TypeScript、Next.js 生产构建及 390px 浏览器专项 1/1 通过。模拟外部响应走通学生计划和教师建议、密钥隔离、授权、零价约束和降级。未使用真实供应商密钥或产生付费调用。实际外部连通性由用户在本机页面输入自己的密钥后测试。已进行一次只读审查。变更为 ch-03-session-ai-settings。

## 2026-11-26 报告显示真实模型来源

用户报告 OpenRouter 生成时页面显示本地。只读查到截图会话保存的唯一计划确实是 LOCAL、local_model、learnmate-personalizer，未降级。第一次加载文案原来固定为本地；现有日志不足以确定当时为何有效设置是本地，也无法把用户估计的五秒归给云端。

报告使用新增只读状态接口同时获取当前会话下一次实际使用的模式及已保存计划。等待文案随模式变化，旧计划保留真实角标。生成提交核对本人刚看到的模式与模型，不一致返回 409 并更新待用模式，等用户重新确认后才开始推理。兼容原读取接口和已保存计划。重载了本机 API，随后需在原登录重新验证并应用 OpenRouter 密钥。

针对性后端 6/6、390px 浏览器 1/1、Ruff、ESLint、TypeScript 通过。后端覆盖旧规则计划与下一次云端并存、密钥配置发生变化后不推理、再次按云端配置执行和限流降级。供应商响应为替身，浏览器验收使用本机规则及配置切换，不产生外部调用。未重新打包。OpenSpec 为 ch-03-accurate-model-source。

## 2026-11-26 免费云端兼容与诊断

前一份截图记录是本机模型。用户随后在公开课报告的新作答保存的是 API/openrouter/free、rule_fallback，证明第二次已选云端但没有有效模型结果。旧网关没有保存细分失败原因，不能回溯判断究竟是无端点、限流或无效响应。查询 OpenRouter 公开模型目录仅使用匿名 GET，没有使用或保存用户发到聊天里的密钥。已提醒用户撤销该密钥并在本机页面输入新密钥。

网关保留固定 HTTPS 路由、免费模型、零价上限和数据收集限制。404、结构不兼容或返回结构无法验证时，剩余时间内可尝试一次通用 JSON；仍校验 JSON 结构、候选及出处。密钥拒绝、限流、网络异常与超时不自动重试。保存固定故障分类，连接测试、报告与教师页面显示同类诊断，不保存上游原文。更新网关缓存版本以便旧云端降级可以重新生成。报告内打开设置后可沿受限的报告链接返回，不需要重选身份。

本机 API 已重载。专项 pytest 13/13、移动浏览器 1/1、Ruff、ESLint 与 TypeScript 通过。用替身复现 404 无端点、JSON 规则校验、401 与 429；实际新密钥的调用能力须在页面验证。未重新打发布包。变更 ch-03-openrouter-route-recovery。


## 2026-11-26 云端启用与计划校验

本机日志显示一次设置云端后又发生登录请求，随后保存了本机计划。旧代码重登任一身份均会换掉会话，日志无法确认该次所选身份。新增同一有效身份重登复用会话，切换身份仍隔离。后续两条云端计划分别因为结构无效和上游限制回退规则，旧记录无法确认日配额已耗尽。

设置页改为一次「验证并启用云端」，用合成练习数据走完整学生计划生成和校验；成功后启用已验证的模型和 JSON 格式，失败保留当前模式。能够识别的账户限制、分钟或每日配额和供应商共享限流分别提示。未识别的 429 显示通用限流。仍限制零价，不发送学生真实答题数据作测试。新增替代供应商前可参考 Groq 官方限流和结构化输出文档，本次未接入或调用新供应商。

本机 API 已重载。后端专项 17/17、浏览器 2/2、Ruff、ESLint、TypeScript 通过。云端响应使用替身，无真实外部推理、无付费调用。未重新打包。OpenSpec 为 ch-03-verified-cloud-selection。


## 2026-11-26 豆包（火山方舟）接入

本机 AI 设置新增豆包，默认豆包 Seed Lite `doubao-seed-2-0-lite-260428`，支持使用方舟提供的同系列文本模型 ID。方舟北京 Chat API 使用 JSON Object 和非思考模式，复用合成计划校验、学生与教师建议及来源记录。方舟拒绝访问、模型不可用、响应无效、试用暂停会显示对应状态。方舟安心体验模式由用户在方舟开通并确认，测试只发送合成数据。API 密钥保存在当前登录的后端内存中。

后端 18/18、浏览器 3/3、Ruff、ESLint、TypeScript 通过。本机 API 已重载，数据库健康且 AI 设置页返回 200。未使用真实豆包账号发请求。下一步是在本机 AI 设置中选豆包、录入方舟密钥并验证，随后返回报告验证实际模型。OpenSpec 变更 ch-03-doubao-advice。


## 2026-11-26 方舟 Seed 2.1 Lite 调用诊断

官方模型 `doubao-seed-2-1-lite-260915` 同时支持 Responses 和 Chat API。本机到方舟的无凭据请求返回 401，确认网络可达。旧日志记录到输入 422 与进入验证后的 200，但无法回溯具体方舟状态。新增方舟模型建议、密钥和模型 ID 等输入提示，以及方舟未开通、模型 ID 权限限制和参数拒绝的固定分类。日志只记录通过格式校验的模型 ID 和结果类别。仍使用原来的合成计划及校验。

后端 22/22、浏览器 3/3、Ruff、ESLint、TypeScript 通过。本机 API 已重载。测试使用替身，没有持真实密钥发出推理请求。下一步在本机设置选择与方舟一样的模型 ID，使用新密钥点击验证。OpenSpec 为 ch-03-ark-failure-diagnostics。


## 2026-11-26 Windows 云端发布包

交付 `releases/LearnMate-0.1.0-4416b925/LearnMate-Cloud-Windows-x64.zip`（351059769 字节），源码提交 `4416b925`，同目录有 SHA256SUMS.txt 与快速开始。包内只有 API、Web、PostgreSQL/pgvector 三个镜像和公共数据。默认离线规则，AI 设置可选豆包与 OpenRouter。启动需要 Windows x64、已运行 Docker Desktop（Linux 容器）。从干净源码检出使用 `pwsh -NoProfile -File scripts/Build-Release.ps1` 重建。

带空格的新目录从 ZIP 导入镜像并通过 Windows 启动入口运行，3100 占用后自动切至 3101，31.7 秒就绪。确认仅 Web 发布回环端口，API 的实际 GET 连通 OpenRouter（200）与方舟（无凭据 401）。打包 API 与独立数据库中用替身跑通两个供应商的计划验证和正式推荐，未发送带真实密钥的推理。浏览器验证 390px 双语、两家供应商和输入报错。启动验收覆盖课程原文、整轮评分、学生隔离、教师 A/B/C DEMO 与停止重启后成绩保留。另有后端测试 25/25、Compose 配置、TypeScript 和 ESLint 通过。接收者在 AI 设置填写自己的密钥验证实际推理。之前的发布包保留。OpenSpec 为 ch-05-cloud-windows-release。

## 2026-12-15 Public repository

Base 9c59ee4. Documentation commit 6c418fc adds the English overview, Chinese guide, three demo screenshots, MIT license, content notices, community guides and link checker. A separate workflow runs the same offline selection as the local checks. The application and question/answer data are unchanged. No inference calls were made.

Local verification passed for 12 offline tests, Ruff, ESLint, TypeScript and 53 relative documentation links. Docker was unavailable for a new integration run. The Windows ZIP from 4416b925 passed SHA-256 and CRC verification. Keep historical figures tied to their test dates. Next, check the GitHub Actions run and release assets. CH-02 still needs independent human review.
