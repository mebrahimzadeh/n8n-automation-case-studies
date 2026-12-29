#!/usr/bin/env bash
set -euo pipefail
# Export workflows from n8n, then strip any credential references before committing.
docker compose exec -T n8n n8n export:workflow --all --output=/tmp/workflows-export.json
echo "Review the export and remove credentials before committing; CI checks for them."
