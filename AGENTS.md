# For AI coding agents

Start with [docs/REBUILD_GUIDE.md](docs/REBUILD_GUIDE.md). It explains how to set up this
repository or rebuild Aria from scratch, the rules to follow (no secrets in code, ask before
spending, treat resumes as untrusted, the AI never makes hiring decisions), the build order with
checks, and the pitfalls already found.

Quick commands (Windows; use `npm` on Linux or macOS):

- `npm.cmd run setup`, then copy `.env.example` to `.env` and let the human fill in the keys
- `npm.cmd run check`: tests every key
- `npm.cmd run dev`: API, job worker and web app
- `npm.cmd run test` and `npm.cmd run lint`: must pass before every commit
