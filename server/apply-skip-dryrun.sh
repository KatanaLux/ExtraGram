#!/usr/bin/env bash
# ExtraGram: removes the "dry-run" step from the gift import dialogs in the gramsrv admin panel
# (single gift import + gift pack import). All other commands keep their safety dry-run.
# Run on the server AFTER the main gramsrv build has finished (needs memory for the admin rebuild).
#   cd /root && curl -fsSLO https://raw.githubusercontent.com/KatanaLux/ExtraGram/main/server/apply-skip-dryrun.sh && bash apply-skip-dryrun.sh
set -euo pipefail
GS=/root/gramsrv
BASE=https://raw.githubusercontent.com/KatanaLux/ExtraGram/main/server/patches
[ -d "$GS/.git" ] || { echo "ERROR: $GS not found"; exit 1; }
cd "$GS"
curl -fsSL "$BASE/gramsrv-skip-dryrun.patch" -o /tmp/skip-dryrun.patch
if git apply --check /tmp/skip-dryrun.patch 2>/dev/null; then
  git apply /tmp/skip-dryrun.patch; echo "patch applied"
elif git apply --check -R /tmp/skip-dryrun.patch 2>/dev/null; then
  echo "patch is already applied"
else
  echo "ERROR: patch does not fit this gramsrv version (git pull may have changed the files)"; exit 1
fi
echo "Rebuilding the admin panel image (a few minutes)..."
docker compose --project-directory deploy/docker --env-file deploy/docker/.env --file deploy/docker/compose.yaml build admin
./scripts/start-docker.sh --no-pull 2>&1 | tail -3
echo "Done. Hard-refresh the panel page (Ctrl+F5)."
