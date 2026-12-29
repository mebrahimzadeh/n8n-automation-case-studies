#!/usr/bin/env bash
set -euo pipefail
# Import all workflow exports into the running n8n container.
for f in workflows/*.json; do
  docker compose exec -T n8n n8n import:workflow --input="/workflows/$(basename "$f")"
done
echo "Imported. Activate workflows in the n8n UI; set 00-error-handler as the error workflow."
