# Security and privacy

LearnMate is a local teaching prototype. The demo account selector is designed for a trusted device. Do not expose the demo services to a public network or use them for real student records.

## Report a concern

Use **Security → Report a vulnerability** on GitHub if available. If that control is absent, open an issue requesting a private contact channel without including technical details. Wait for a private channel before sharing a reproduction. Include the commit or release, affected setup and impact using synthetic data. Do not attach keys, database dumps or unredacted logs.

## Safe operation

- Keep the default loopback bindings. Use your own local database password and update the database URL to match.
- Keep local configuration in `.env`. The values in `.env.example` are development examples.
- Cloud advice is optional. Check the provider's pricing and privacy terms before enabling it. Sign out to clear session credentials. Revoke any exposed key at the provider.
- Keep backups, exported results and learning histories private. Verify release hashes before running launchers.
