# LearnMate 中文使用指南

[MIT](../LICENSE) · [English overview](../README.md) · [Windows 发布页](https://github.com/hw5pz4zcjm-jpg/LearnMate/releases) · [版本记录](../CHANGELOG.md) · [授权范围](../THIRD_PARTY_NOTICES.md)

体验学生端时，选择学生 A，进入「文本预处理」，阅读一个模块并完成检测。查看逐题解析后，按推荐练习或回到原文。切换到学生 B 可以查看独立的学习记录。教师可对照不同方法在同一组样本上的表现。

[学生工作台](screenshots/student.png) · [手机题库](screenshots/mobile.png) · [教师实验](screenshots/teacher.png)

LearnMate 是本地启动的中英文 NLP 学习网页。Web 使用 Next.js，API 使用 FastAPI，数据存储在 PostgreSQL/pgvector。

现有1341道去重可用知识题：43道双语课程题和1298道英文扩展题。学生可打开 /question-bank 按38个细分知识点练习，每轮最多10题；错题报告可推荐一道未做的不同同类题。公开社区题包含整理/改编，扩展题当前仅有上游AI检查记录，独立教师复核待完成。范围、来源、混合许可与真实推荐规则见 [扩展题库说明](OPEN_BANK.md)。

学生现在可以从主题目录按模块学习：阅读目标、双语讲解和例题，对照保留代码的课程原文，再完成本模块的选择题检测。报告可以直接返回对应知识模块或进入下一模块。

## Windows 本地启动

首次从源码启动需要联网下载依赖、课程原文和实验数据。安装 Git、PowerShell 7、Node.js 24、Python 3.12、uv 及 Docker Desktop，并启动 Linux 容器引擎。下面的脚本会完成初始化，运行成功后可跳过本节的手动安装步骤。

```powershell
git clone https://github.com/hw5pz4zcjm-jpg/LearnMate.git
Set-Location LearnMate
pwsh -NoProfile -File ./scripts/Start-LearnMate.ps1
```

本地演示无需密钥。启用云端建议前，请核对服务商的隐私条款和收费方式。仅在受信任的本机使用演示账号。

使用预构建的 Windows 云端发布包时，在 Docker Desktop 启动 Linux 容器后，解压并双击启动器。详见 [发布包快速开始](../release/START-HERE.md)。维护者可在已有课程缓存的干净源码检出运行 `pwsh -NoProfile -File scripts/Build-Release.ps1`，生成 ZIP 和 SHA-256 清单。

使用 Node.js 24、npm、uv、Python 3.12 和 Docker Desktop。从仓库根目录执行以下步骤。若需要修改数据库密码或端口，请同步更新 `LEARNMATE_DATABASE_URL`。浏览器使用 `127.0.0.1`，与演示登录的来源配置保持一致。

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
$env:UV_CACHE_DIR = Join-Path $PWD '.cache/uv'
$env:npm_config_cache = Join-Path $PWD '.cache/npm'
uv sync --project services/api --locked
npm.cmd --prefix apps/web ci
docker compose up -d --wait
uv run --directory services/api --locked alembic upgrade head
uv run --directory services/api --locked python -m app.seed
uv run --directory services/api --locked python -m app.course
uv run --directory services/api --locked python -m app.public_bank
uv run --directory services/api --locked python -m app.curriculum
uv run --directory services/api --locked python -m app.open_bank
uv run --directory services/api --locked python -m app.knowledge
```

在两个终端中分别启动 API 和 Web。在浏览器打开 <http://127.0.0.1:3100>。API 文档位于 <http://127.0.0.1:8000/docs>。

```powershell
uv run --directory services/api --locked uvicorn app.main:app --host 127.0.0.1
npm.cmd --prefix apps/web run dev
```

选择学生 A、学生 B 或教师进入相应工作台。演示身份由 `LEARNMATE_DEMO_ENABLED` 开关控制，默认只允许回环来源。新学生的进度初始为空。数据库默认持久化在 `.data/postgres`，停止容器使用 `docker compose stop`。

## 功能测试

以下命令使用单独的 `learnmate_test` 数据库。测试会写入学生 A/B 的隔离夹具。浏览器测试使用上面启动的网页与 API。

```powershell
docker compose exec -T db createdb -U learnmate learnmate_test # 仅首次
$env:LEARNMATE_TEST_DATABASE_URL = 'postgresql://learnmate:learnmate_local@127.0.0.1:55432/learnmate_test'
uv run --directory services/api --locked pytest -q
uv run --directory services/api --locked ruff check .
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $PWD '.cache/playwright'
Push-Location apps/web
npx.cmd playwright install --only-shell chromium
Pop-Location
npm.cmd --prefix apps/web run test:e2e
npm.cmd --prefix apps/web run lint
npm.cmd --prefix apps/web run build
```

FastAPI 的 OpenAPI 定义有变化时，启动 API 后运行 `npm.cmd --prefix apps/web run generate:api` 更新 TypeScript 定义。

## 课程检索和题库审核

学生从工作台进入文本预处理、文本分类或模型评估，即可检索课程并跳到引用行。教师可以浏览已索引资料，并导入文本或 Markdown 文件（JSON 请求最大 128 KiB）。资料默认对本地课程用户可查。

进入「教师 → 审核题库 → 打开人工审核」，可以核对中英文题目、答案或评分标准及原文。请审核人分别署名并逐题保存决定。如果题目需要修正，可更新候选 JSON，修改过的题目需重新审核。30 道题通过、没有待修改项且由第二位实际审核人抽样复核后，点击「发布到本地正式题库」。

也可离线审核。在 `datasets/question-bank.draft.json` 中核对每道题的中英文、答案或 rubric、主题和 `citation_url`。请将审核结果另存至 `.data/reviewed-bank.json`，只保留已通过的题。为每道题记录实际审核人、审核日期和决定 `approved`，使用字段 `reviewer`、`reviewed_on`（YYYY-MM-DD）、`decision`。以真实第二名审核人的记录落实抽样复核。满足至少 30 道已审核题后，从仓库根目录运行：

```powershell
uv run --directory services/api --locked python -m app.question_bank ../../.data/reviewed-bank.json
```

版本发布后冻结。修订题目应使用新的版本标识，学生会看到最近发布的版本，教师可以查阅历史版本。

## 本地练习与模型模式

本机登录后从首页进入「AI 设置」，可在当前登录会话切换本机模型、离线规则与云端 API。OpenRouter 使用 `openrouter/free` 或带 `:free` 的模型 ID。豆包默认使用 `doubao-seed-2-0-lite-260428`，先在[火山方舟开通管理](https://ark.volcengine.com/region:cn-beijing/openManagement)确认模型已开启安心体验模式且有试用额度。

输入对应供应商的 API 密钥后，点击「验证并启用云端」。验证使用合成答题数据走实际计划校验，通过后自动启用。生成个性化计划或教师建议会发送必要的课程和选择题证据，用户填入的思路及简答正文保留本机。密钥只保留在后端会话内存。重新选择相同的有效登录身份会保留设置，登出、切换身份或 API 重启会清除设置。云端失败会显示实际故障和规则建议。

接入说明见 [OpenRouter 免费路由](https://openrouter.ai/docs/guides/routing/routers/free-router)。费用控制见 [OpenRouter 提供商路由](https://openrouter.ai/docs/guides/routing/provider-selection)。

现有本地配置可在项目根目录的 `.env` 加入 `LEARNMATE_TEST_PRACTICE_ENABLED=true`，运行迁移后重启 API。从学生工作台选择主题，再点击「开始练习」。练习页显示题目来源，支持提示、提交、查看反馈、继续下一题和学习历史。预制测试题独立于正式题库，明确显示「测试题 · DEMO」。

默认 `LEARNMATE_MODEL_MODE=DEMO`，短答按离线 rubric 规则评分。配置本机 Ollama 时，可设模式为 `LOCAL`，再指定 `LEARNMATE_MODEL_URL=http://127.0.0.1:11434` 与已安装的 `LEARNMATE_MODEL_NAME`。此配置用于正式题库短答，测试题保持离线。API 模式另需服务地址、模型、服务端密钥及实际使用授权。模型不可用时最多尝试两次后标注离线降级。

## 教师 A/B/C 对照

先运行迁移，再导入公开评估数据。第一次运行会从 PolyAI 下载固定版本并校验哈希。教师在「模型对照实验」选择模式和每类样本数，运行后可下载 CSV 或 JSON。DEMO 实验仅展示流程，准确率为 N/A。

```powershell
uv run --directory services/api --locked alembic upgrade head
uv run --directory services/api --locked python -m app.evaluation_data
```

真实本地对照可以使用 Windows 版 llama.cpp。将服务绑定到回环地址后，在启动 FastAPI 的终端设定：

```powershell
$env:LEARNMATE_MODEL_MODE = 'LOCAL'
$env:LEARNMATE_MODEL_PROTOCOL = 'openai-compatible'
$env:LEARNMATE_MODEL_URL = 'http://127.0.0.1:8085/v1'
$env:LEARNMATE_MODEL_NAME = 'learnmate-qwen'
$env:LEARNMATE_MODEL_REVISION = '9217f5db79a29953eb74d5343926648285ec7e67'
```

开发验证使用 [Qwen2.5-0.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) 和 [llama.cpp b12651](https://github.com/ggml-org/llama.cpp/releases/tag/b12651)，两者均放在 D 盘项目缓存。实验保存真实模型配置、逐样本提示、训练来源 ID 和输出约束。

## 快速演示与备份

在仓库根目录，用 Windows x64 和 PowerShell 7 运行：

```powershell
pwsh -NoProfile -File ./scripts/Start-LearnMate.ps1
```

该命令安装锁定依赖、初始化数据库与公开资料，并在 <http://127.0.0.1:3100> 打开本地服务。已经安装依赖时可加 `-SkipInstall`。加 `-LocalModel` 会在项目缓存下载或复用已校验的 CPU 模型和推理服务（合计约 517 MB 下载）。

当前机器推荐使用已验证的免费本地 4B 配置：

```powershell
pwsh -NoProfile -File ./scripts/Start-LearnMate.ps1 -PersonalizedModel -SkipInstall
```

该配置使用 RTX 3050 上的 Qwen3-4B-Instruct-2507 Q4_K_M，模型端口为 8086，实测显存约 3.1 GiB。首次安装需要约 3.25 GB 下载及解压空间，全部文件放在 D 盘项目缓存；固定来源与 SHA-256 见 `datasets/personalization-model.json` 和启动脚本。模型成功启用后停止本项目旧 8085 服务，旧权重仍保留供备用。普通启动不隐式下载 4B 模型；GPU 空间不足会报错，不会自动改用付费 API。

学生从侧栏「我的学习画像」保存目标、时间和英文题偏好。完成检测后，在报告「个性化下一步」选择一道题，可填写当时的想法，再生成计划。LangGraph 读取个人证据、检索候选与课程出处、调用本地模型、校验并保存结果；可执行同类题、基础练习、提高难度或回学课程，也可能先询问原因。刷新只读取保存记录。模型无效时明确显示「规则降级」，不算成功 AI 推理。单题计划不覆盖原模块成绩。具体方法与限制见 `docs/PERSONALIZATION_NOTES.md`。

学生演示路径为「学生 A → 主题 → 学习模块 → 讲解与例题 → 对照原文 → 标记已读 → 模块检测 → 报告与回学」。教师路径为「教师 → 模型对照实验」，选择六类小样本、A/B/C 和本地模型后运行，结果页可导出。学习测试题与审核题库各自独立。

身份选择及退出集中在首页，其他页面通过「首页」返回切换。答题报告先展示成绩和逐题解析，再展示学习计划与后续练习；来源、许可与方法详情可按需展开。

教师工作台的学生卡片可进入「查看画像与教学建议」，查看个人目标、知识状态、近期独立作答与对应解析。点击「生成教学建议」使用本地模型总结需要关注的内容，并给出优先教学安排；刷新恢复保存建议，学生有新记录时提示更新。建议中的证据链接能展开实际作答，正确作答也可查看。方法、接口和限制见 `docs/TEACHER_GUIDANCE.md`。

学生工作台首屏显示「你的下一步」：优先继续本人未完成的非测试练习，否则进入下一模块的学习、检测或复习。十模块路径展示已读、检测和完成状态，完成数仅统计已读且通过完整检测的模块；已有学习计划可直接回看。题库支持中英文知识点搜索与主题筛选，筛选保存在URL中，刷新可恢复。产品参考与采用范围见 `docs/UX_REFERENCES.md`。

生成计划时可以不填思路或输入「随便选的」，系统先推荐可执行练习/回学内容，再显示模型自评把握。低或未知把握会在推荐末尾提供可跳过的补充入口，补充后可调整推荐。当前把握不是已验证的“解决错因成功率”，没有效果校准数据时不显示成功百分比；说明见 `docs/RECOMMENDATION_CONFIDENCE.md`。

```powershell
pwsh -NoProfile -File ./scripts/Backup-LearnMate.ps1
```

备份保存于 `backups`，包含本机学习记录与实验数据。使用 PostgreSQL 17 的 `pg_restore --list` 检查备份内容，恢复时先用新建的独立数据库测试。验收命令与真实结果见 [本地验收记录](RELEASE_CHECK.md)。

## 教学诊断 A/B/C

教师「模型对照实验」可选择 `teaching-synthetic-v1`，测试评分、错因及下一步推荐。A 直接评分，B 使用课程证据，C 复用学生练习的六节点 LangGraph。六条项目合成用例使用独立题面，正式教学指标显示 N/A，可查看与合成参考完全一致的项数。C 的选择题判分与学习流程一样采用确定性代码，简答评分经统一模型网关。

```powershell
uv run --directory services/api --locked python -m app.teaching_evaluation ../../datasets/teaching.synthetic.json
```

导入人工标注集时，参照合成文件结构，指定新版本及 `annotation_source="human"`。每条记录在 `annotations` 中附两名独立审核人的 `reviewer` 和 `reviewed_on`（YYYY-MM-DD）。数据维护者负责实际审核。评估题面不得与练习、正式题库或候选题库重合；未来发布同题也会被拒绝。参考结果位于 `reference`，输入位于 `input`，二者分开保存且参考不进入提示。导入后版本冻结，修订时另用版本。

真实模型完成全部样本且数据来源为人工标注时，计算短答 MAE（0–100 分）、错因 Macro-F1（固定五类，缺席类别计零）和下一步动作匹配率。QWK 保留 N/A，当前数据未定义共同离散评分等级。JSON 导出包含参考来源、审核记录、逐条输入、模型提示、课程证据 ID 及降级状态。

## 课程阅读与练习提示

主题概览及「课程资料」提供有序模块，模块内展示连贯讲解、例题和对应原文代码。切换中英文会读取对应语言版本。「查看全部原始资料」保留按章节翻页和搜索的资料库，引用仍可打开固定原文行段。

在独立选择题或简答题练习中点击「查看提示」，可阅读当前概念的课程依据。已有提示和次数在刷新后保留，提交后的反馈仍显示评分及下一步推荐。


## 连续练习与课程题库（2026-11-25）

主题专项练习优先选择已审核题库，未有可用版本时使用独立公开课程题库。模块检测使用该课程版本冻结的题目。当前 public-hf-course-v4 有 43 道中英文课程练习，分别为文本预处理14道、文本分类19道、模型评估10道，共37道选择题与6道简答题。其中12道来自固定版本的 Hugging Face 官方单选测验，31道为课程改编题。本地人工复核状态明确为待完成，不填写虚假审核人；原正式审核库及其30道候选题仍独立保留。

提交后直接进入下一题，全部完成后打开 `/practice/<session>/results`。报告展示本轮正确率、平均分、提示次数、知识点和逐题解析。推荐按钮直接打开同主题同题型的错题巩固；全对时可再练同一组。原文出处收在折叠解析中，并标明原文语言。评价基于本组记录与规则，不表示全课程掌握或真实教学效果。

全部43道课程练习及12道测试练习具有专属提示与解析。测试题使用逐语言核对的证据，公开测验保留逐选项原始解释。提示不返回含答案的测验原文。缺少已核对的证据时不使用宽泛检索兜底。旧历史和报告也会读取对应题目的修正解释。

旧测试会话可继续完成；如需课程题，请返回主题重新点击开始。独立测试题仍用于可重复功能测试，来源显示为“测试题 · DEMO”。公开题导入命令是 python -m app.public_bank，启动脚本会自动执行。来源文件、许可、版本及哈希见 datasets/public-course-bank.json 和 datasets/upstream/hf-course-quiz。

## 模块化学习（2026-11-25）

当前课程 nlp-foundations-v2 包含预处理3个、分类4个、评估3个模块。每个模块有学习目标、建议先修顺序、双语讲义、可手算例题、常见误区、自查和对应原文。61份固定版本资料索引为2797个段落；资料库新增数据集操作、语义检索、WordPiece、Unigram和训练调试等正文。模块阅读使用明确行范围的连贯节选，保留代码并选择 PyTorch 示例，不依赖检索结果拼接讲义。

模块检测仅出本模块选择题，阅读和检测分别持久化。标记已读且最近一次完整选择题检测达到80分时显示模块完成；错题子集和简答建议不代替整组成绩。简答入口独立，按 rubric 提供参考反馈。已完成报告可返回该题的学习模块。课程和题库版本冻结，旧会话及旧讲义保留。

已校正中文原文把隐藏状态称为模型头的歧义、基础模型题干的中英范围差异，以及“同一检查点总能保证兼容”的绝对表述。显示层清除已确认的原文格式残留，原始文件哈希保持不变。讲义与公开题仍待独立人工复核；模块分数不代表课程整体掌握或已证明的教学效果。
