# Contributing to LearnMate

For a bug, include the operating system, setup path, steps, expected result and observed result. Use a demo account and synthetic examples. For a private issue, follow [SECURITY.md](SECURITY.md).

## Local checks

Use Python 3.12 with uv and Node.js 24 with npm. From the repository root in PowerShell, run the same offline test selection as CI after installing dependencies.

```powershell
python scripts/check_docs.py
uv sync --project services/api --locked
uv run --directory services/api --locked ruff check .
uv run --directory services/api --locked pytest -q tests/test_open_bank.py tests/test_choice_order.py tests/test_practice_graph.py tests/test_personalized_agent.py
npm.cmd --prefix apps/web ci
npm.cmd --prefix apps/web run lint
npm.cmd --prefix apps/web run typecheck
```

To run the full database suite, create a separate `learnmate_test` database and set `LEARNMATE_TEST_DATABASE_URL` to that database only. The fixtures reset demo records. The browser tests require the app running with test practice enabled. See [integration setup](docs/GUIDE.zh-CN.md#功能测试).

## Pull requests

- Work on a branch. Describe the user-visible change, the checks you ran and anything you could not test.
- For interface changes, check both languages and a narrow viewport. Use screenshots with demo data.
- For data changes, retain attribution, source revision, review status and hashes. Never mark synthetic labels as human judgments.
- Keep model calls optional. Cover unavailable models and invalid outputs without sending real keys or student data.
- Keep secrets, database files, model weights, exports and release bundles out of commits.

For the original design and change history see [project specification](docs/PROJECT_SPEC.md) and [OpenSpec](openspec/).
