#!/bin/bash
# Validate the task end to end in a Linux machine with Docker (e.g. a GitHub Codespace).
# Uses the AssetOpsBench validator at the pinned runtime commit; runs no model.
set -euo pipefail
AOB_SHA=0b73f2ec39731d33e78cf61139af5dc46b5afc85
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TASK="$REPO/tasks/maintenance-decisions/chiller-approval-queue"
WORK="${WORK:-$HOME/aob-validate}"
mkdir -p "$WORK"

step() { printf '\n==== %s ====\n' "$*"; }

step "1/6 tools"
docker version --format 'docker {{.Server.Version}}'
docker compose version
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

step "2/6 AssetOpsBench runtime at $AOB_SHA"
if [ ! -d "$WORK/AssetOpsBench/.git" ]; then
  git clone -q https://github.com/ibm-foundation/AssetOpsBench.git "$WORK/AssetOpsBench"
fi
cd "$WORK/AssetOpsBench"
git fetch -q origin "$AOB_SHA" 2>/dev/null || git fetch -q origin
git checkout -q "$AOB_SHA"
uv venv -q --allow-existing .venv-harbor --python 3.12
uv pip install -q --python .venv-harbor/bin/python -r runtime/requirements-host.txt PyYAML==6.0.2
HARBOR=.venv-harbor/bin/harbor
PY=.venv-harbor/bin/python

step "3/6 offline verifier controls"
PYTHONDONTWRITEBYTECODE=1 python3 "$REPO/controls/run_controls.py" | grep -E '^\[|controls'

# Python caches are git-ignored but counted by Task.checksum; remove them so the checksum matches a clean checkout.
find "$TASK" -name __pycache__ -prune -exec rm -rf {} +

step "4/6 harbor lint"
"$HARBOR" lint "$TASK" || echo "!! harbor lint reported findings (see above); continuing so the Docker runs still happen"

step "5/6 AssetOpsBench static validation"
"$PY" -W ignore scripts/scenario_review/validate.py "$TASK" --proposal 710

step "6/6 oracle x3 (expect 1) and no-op (expect 0) in Docker"
JOBS="$WORK/jobs-$(date +%Y%m%d-%H%M%S)"
"$PY" -W ignore scripts/scenario_review/validate.py "$TASK" --proposal 710 --execute --jobs-dir "$JOBS" \
  | tee "$WORK/validation-report.json"
echo
echo "Report: $WORK/validation-report.json   Trial logs: $JOBS"
