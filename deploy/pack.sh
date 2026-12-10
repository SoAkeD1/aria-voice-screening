#!/bin/bash
# Run on your laptop (Git Bash) from the project folder. Packs the code for the server into
# aria.tar.gz. Only files git knows about (or would add) are packed, so .env, data/, recordings,
# node_modules and other git-ignored files are never included.
set -euo pipefail
cd "$(dirname "$0")/.."
git ls-files -co --exclude-standard -z | tar --null -T - -czf aria.tar.gz
echo "Packed $(git ls-files -co --exclude-standard | wc -l) files into aria.tar.gz ($(du -h aria.tar.gz | cut -f1))"
if tar -tzf aria.tar.gz | grep -qxE '\.env|data/.*'; then echo "STOP: secrets or data got packed"; exit 1; fi
