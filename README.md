# LearnMate

LearnMate 是本地启动的中英文 NLP 学习网页。Web 使用 Next.js，API 使用 FastAPI，数据存储在 PostgreSQL/pgvector。

## Windows 本地启动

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
```

在两个终端中分别启动 API 和 Web。在浏览器打开 http://127.0.0.1:3100。API 文档位于 http://127.0.0.1:8000/docs。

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
