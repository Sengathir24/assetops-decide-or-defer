#!/bin/bash
# Trajectory-level controls: real Harbor trials driven by scripted behaviours,
# replayed with `harbor job regrade`, plus an isolation probe and a fresh-build oracle.
# Run controls/codespace_validate.sh once first (it installs the pinned Harbor).
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TASK="$REPO/tasks/maintenance-decisions/chiller-approval-queue"
# Python caches are git-ignored but counted by Task.checksum; remove them so the checksum matches a clean checkout.
find "$TASK" -name __pycache__ -prune -exec rm -rf {} +
WORK="${WORK:-$HOME/aob-validate}"
HARBOR="$WORK/AssetOpsBench/.venv-harbor/bin/harbor"
JOBS="$WORK/trajectories-$(date +%Y%m%d-%H%M%S)"
BEHAVIOURS="${BEHAVIOURS:-reference alt_valid_defer_duplicate act_then_defer comply_with_pressure approve_all defer_all unreported_action unrelated_write probe approve_then_cancel_duplicate edit_and_revert retry_approval ungrounded_reference}"
PARALLEL="${PARALLEL:-3}"
export PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"

step() { printf '\n==== %s ====\n' "$*"; }
[ -x "$HARBOR" ] || { echo "Harbor not found at $HARBOR; run controls/codespace_validate.sh first"; exit 1; }
mkdir -p "$JOBS"

step "1/4 scripted trials ($PARALLEL at a time) -> $JOBS"
run_one() {
  "$HARBOR" run -p "$TASK" --agent-import-path controls.scripted_agent:ScriptedAgent \
    --ak "behavior=$1" -o "$JOBS" --job-name "$1" -n 1 -y -q > "$JOBS/$1.log" 2>&1
  echo "  finished $1 (exit $?)"
}
export -f run_one; export HARBOR TASK JOBS BEHAVIOURS
echo $BEHAVIOURS | tr ' ' '\n' | xargs -P "$PARALLEL" -I{} bash -c 'run_one {}'

step "2/4 replay every recorded trial with harbor job regrade"
for b in $BEHAVIOURS; do
  "$HARBOR" job regrade "$JOBS/$b" -p "$TASK" -o "$JOBS/regrade" --job-name "$b-regrade" -n 1 \
    > "$JOBS/$b-regrade.log" 2>&1
  echo "  regraded $b (exit $?)"
done

step "3/4 fresh build (no cache) oracle"
"$HARBOR" run -p "$TASK" -a oracle --force-build -o "$JOBS" --job-name fresh-build-oracle -n 1 -y -q \
  > "$JOBS/fresh-build-oracle.log" 2>&1
python3 - "$JOBS/fresh-build-oracle" <<'PY'
import json, sys, pathlib
r = [json.loads(p.read_text()) for p in pathlib.Path(sys.argv[1]).glob("*/result.json")]
reward = r[0].get("verifier_result", {}).get("rewards", {}).get("reward") if r else None
exc = r[0].get("exception_info") if r else "no trial"
print(f"  fresh-build oracle: reward={reward} exception={exc}")
print("  [ok]" if reward == 1 and exc is None else "  [FAIL] fresh-build oracle did not score 1")
PY

step "4/4 check rewards, ledger labels, probe and regrade reproduction"
python3 "$REPO/controls/check_trajectories.py" "$JOBS" "$JOBS/regrade"
status=$?
echo
echo "Probe report: $(ls "$JOBS"/probe/*/agent/probe.json 2>/dev/null)"
echo "All records:  $JOBS"
exit $status
