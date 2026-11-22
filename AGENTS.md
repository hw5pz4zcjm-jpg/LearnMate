# AGENTS.md — LearnMate (copy to D:\LearnMate\repo\AGENTS.md)

## Mission
Build the user-approved LearnMate project from `docs/PROJECT_SPEC.md` and original `Proposal.pdf` in **3 days**, using **OpenSpec**, with a hard overall Codex usage budget of roughly **three weeks of ChatGPT Plus allowance**. Maintain a shippable functional slice and honest evidence.

## Non-negotiable
- User-approved stack: Next.js/TypeScript/shadcn/ui; FastAPI; PostgreSQL/pgvector; bounded, role-separated LangGraph; bilingual Chinese/English; Notion-inspired responsive design.
- Real multi-student data separation, curated fixed NLP question bank, source-grounded RAG, persistent learning record, teacher baseline A/B/C experiments.
- Do not equate token usage included with ChatGPT Plus to external API usage. Never silently initiate a paid API service, purchase credits, or deploy a paid resource.
- Do not fabricate datasets, benchmark accuracy, test success, Git commits, live URLs, or model access. A deterministic fallback must be visibly labelled DEMO, not a real LLM benchmark.
- Do not implement unapproved scope. Keep one active OpenSpec change. Specs first, then tests, implementation, verification, changelog/archive.

## Workflow
1. Before creating anything, inspect `D:\LearnMate` and available disk/memory, and check actual repo status. Never assume this Linux/sandbox workspace is the Windows D drive.
2. Read only the current OpenSpec change, relevant code, `docs/HANDOFF.md`, and necessary references. No repeated full-repo dumps or full-doc rewrites.
3. Plan one bounded vertical slice with explicit acceptance tests. Implement the smallest complete behavior and run its tests.
4. Prefer precise edits over broad refactors; no unnecessary package changes. Validate version and licenses before copying GitHub code.
5. Keep API schema, types, datasets and references traceable. Validate all model outputs with Pydantic and cap retries to one.
6. On failure, capture exact command/error, diagnose, repair, rerun; do not modify tests to conceal failures.
7. At every pause and at least every half-day: `git status`, small commit if valid, update `docs/HANDOFF.md` with commit SHA, changed files, tests and results, next command, blockers.
8. Before cleaning cache or Docker images, inspect exact paths/volumes and preserve user data. Avoid destructive recursive operations.

## Priorities under time/usage pressure
P0: startup/identity → grounded materials/fixed questions → learning loop → persistent state → real functional tests → evaluation. P1: nice visuals, advanced upload types, cloud extras. If usage is low, stop adding features, record handoff and wait for actual reset time shown by Codex. Do not promise automatic resume.

## Deliverable checkpoints
After every change, provide: feature summary, actual tests run and pass/fail counts, commit SHA (if committed), remaining functionality, model/data status, approximate usage constraint (if known), next one change. Review `docs/PROJECT_SPEC.md` for detailed acceptance matrix.
