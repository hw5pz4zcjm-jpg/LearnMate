# Public repository checks

These maintenance checks cover how LearnMate is distributed. The open CH-02 teaching review stays separate. Publishing the repository does not approve the draft questions.

- A visitor can identify the project, see genuine demo screens and choose a source or packaged setup.
- English and Chinese instructions link to one another. Repository-relative links must work on case-sensitive systems.
- Evidence and licensing notices stay traceable. The source snapshot and checksums of a release must match the distributed files.
- A checkout can run lint, type checks, and selected offline tests without credentials or a database. Integration tests use only an isolated test database.
- No real student records, secrets, model files or release archives enter Git.

Run `python scripts/check_docs.py` from the root. The check uses tracked paths so it also catches links that work only in a maintainer's local checkout. For publication, verify the release tag, asset names, digest and anonymous access separately.
