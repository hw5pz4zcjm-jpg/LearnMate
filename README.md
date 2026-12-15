# LearnMate

**Learn natural language processing in English or Chinese, one mistake at a time.** Read a lesson, try a short quiz, then follow the evidence behind a missed answer to the relevant passage or another practice question.

[中文使用指南](docs/GUIDE.zh-CN.md) · [Windows releases](https://github.com/hw5pz4zcjm-jpg/LearnMate/releases) · [Data sources](datasets/MANIFEST.md) · [Contributing](CONTRIBUTING.md)

![Student A can resume an unfinished quiz and see progress across three learning stages](docs/screenshots/student.png)

## Try a lesson

1. Choose **Student A** and open **Tokens, vocabulary and input IDs**. Switch languages to compare explanations and the cited course text.
2. Complete the module quiz. Open a missed question to review the explanation, then try the suggested activity. Switch to **Student B** to see a separate learning history.
3. Choose **Teacher** to inspect student progress or compare direct classification, retrieval and an agent workflow on the same sample.

| What you can explore | Included content |
| --- | --- |
| Core course | 10 bilingual modules covering preprocessing, classification and evaluation, with 43 questions |
| [Mobile practice](docs/screenshots/mobile.png) | 1,298 additional English questions across 38 skills, up to 10 per round |
| [Teacher experiments](docs/screenshots/teacher.png) | BANKING77 classification and six synthetic teaching cases |

## Run locally on Windows

**Packaged demo.** Start Docker Desktop in Linux container mode. From [Releases](https://github.com/hw5pz4zcjm-jpg/LearnMate/releases), download the Windows x64 package and `SHA256SUMS.txt`. Compare the hash with `Get-FileHash .\LearnMate-Cloud-Windows-x64.zip`, extract the entire ZIP and double-click `Start-LearnMate.cmd`. Use `Stop-LearnMate.cmd` to stop the services. See the [packaged setup guide](release/START-HERE.md) for ports and storage.

**From source.** Install Git, PowerShell 7, Node.js 24 with npm, Python 3.12, uv and Docker Desktop. Start Docker Desktop in Linux container mode. The first run downloads dependencies, public course material and evaluation data.

```powershell
git clone https://github.com/hw5pz4zcjm-jpg/LearnMate.git
Set-Location LearnMate
pwsh -NoProfile -File ./scripts/Start-LearnMate.ps1
```

Open <http://127.0.0.1:3100>. The development API reference is at <http://127.0.0.1:8000/docs>. Use the loopback address for demo sign-in. The [Chinese guide](docs/GUIDE.zh-CN.md) covers manual startup, local models, testing and backups.

**No API key is needed for the demo.** By default, deterministic rules handle practice. Optional model settings allow a local model or a user-configured cloud provider. Cloud requests can send learning evidence to that provider and may incur charges. Keep the demo on a trusted local machine. See [security guidance](SECURITY.md).

## How an answer becomes a recommendation

```mermaid
flowchart TD
    UI["Next.js student and teacher views"] --> API["FastAPI session and role checks"]
    API --> Practice["Practice graph"]
    API --> Plan["Personalized learning graph"]
    Practice <--> DB[("PostgreSQL and pgvector")]
    Plan <--> DB
    Sources["Pinned lessons and question banks"] --> DB
    Plan --> Model["Optional model gateway"]
    Model --> Check["Validate activity and evidence"]
    Check --> DB
```

The [practice graph](services/api/app/practice_graph.py) handles intake, retrieval, grading, diagnosis, planning and explanation. Multiple-choice answers use fixed keys. The [personalization graph](services/api/app/personalized_graph.py) reads learner state, retrieves candidates, proposes a plan, validates it and assesses confidence. When the model fails, the interface identifies the fallback.

## Evidence and limits

The [recorded local experiment](docs/RELEASE_CHECK.md) used six BANKING77 examples. Direct classification matched 3 of 6 labels, retrieval and the agent each matched 6 of 6. This small check exercises the pipeline. It cannot establish general accuracy or learning gains. The six teaching cases are synthetic. Model confidence is [uncalibrated](docs/RECOMMENDATION_CONFIDENCE.md), and independent review of the practice material is pending.

## Development and reuse

See the [test commands](CONTRIBUTING.md), [release history](CHANGELOG.md), [MIT License](LICENSE) and [third-party content terms](THIRD_PARTY_NOTICES.md). The [extended bank](docs/OPEN_BANK.md) includes material with noncommercial and share-alike conditions. Check each item's origin before reuse.
