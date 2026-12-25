#!/bin/bash
# Model trials with Terminus-2. Run controls/codespace_validate.sh once first.
#
#   bash controls/model_trials.sh smoke <litellm-model>          # one chat call through LiteLLM, no task
#   bash controls/model_trials.sh run   "<model> [<model>...]" [k] # k attempts per model (default 1)
#   bash controls/model_trials.sh ollama [ollama-model] [k]       # local open model on this machine's CPU
#
# Models use LiteLLM names; LiteLLM reads the provider key from its usual env var, e.g.
#   gemini/gemini-2.5-flash  -> GEMINI_API_KEY      groq/<model>        -> GROQ_API_KEY
#   openrouter/<model>       -> OPENROUTER_API_KEY  openai/<model>      -> OPENAI_API_KEY (+ API_BASE)
# Set API_BASE only for a custom OpenAI-compatible endpoint. Keys are never printed.
# Note: GitHub Models (models.github.ai) was retired on 2026-07-30 and now answers "OK" to everything.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TASK="$REPO/tasks/maintenance-decisions/chiller-approval-queue"
# Python caches are git-ignored but counted by Task.checksum; remove them so the checksum matches a clean checkout.
find "$TASK" -name __pycache__ -prune -exec rm -rf {} +
WORK="${WORK:-$HOME/aob-validate}"
VENV="$WORK/AssetOpsBench/.venv-harbor"
HARBOR="$VENV/bin/harbor"
MAX_TURNS="${MAX_TURNS:-40}"
API_BASE="${API_BASE:-}"
[ -x "$HARBOR" ] || { echo "Harbor not found at $HARBOR; run controls/codespace_validate.sh first"; exit 1; }

# smoke MODEL [API_BASE]: one tiny completion through the same LiteLLM Terminus-2 uses.
smoke() {
  "$VENV/bin/python" - "$1" "${2:-}" <<'PY'
import sys, litellm
model, base = sys.argv[1], sys.argv[2] or None
try:
    r = litellm.completion(model=model, api_base=base, max_tokens=5, temperature=0,
                           messages=[{"role": "user", "content": "Reply with the single word: ready"}])
    print("  smoke ok:", (r.choices[0].message.content or "").strip()[:40])
except Exception as e:  # provider error text does not contain the key
    print("  smoke FAILED:", type(e).__name__, str(e)[:300]); sys.exit(1)
PY
}

# conditions JOBS MODELS: record what is needed to compare runs later (no keys).
conditions() {
  {
    echo "date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "repo_commit: $(git -C "$REPO" rev-parse HEAD 2>/dev/null)"
    echo "task_tree: $(git -C "$REPO" rev-parse HEAD:tasks/maintenance-decisions/chiller-approval-queue 2>/dev/null)"
    echo "harbor: $("$VENV/bin/python" -c 'import importlib.metadata as m; print(m.version("harbor"))' 2>/dev/null)"
    echo "litellm: $("$VENV/bin/python" -c 'import importlib.metadata as m; print(m.version("litellm"))' 2>/dev/null)"
    echo "models: $2"
    echo "agent: terminus-2  max_turns=$MAX_TURNS  temperature=0"
  } > "$1/run_conditions.txt"
  cat "$1/run_conditions.txt"
}

summarize() {
  python3 "$REPO/controls/summarize_trials.py" "$1" --json "$1/summary.json"
  echo; echo "Records: $1   Summary JSON: $1/summary.json"
}

# trial MODEL K JOBS [extra harbor args...]
trial() {
  local model="$1" k="$2" jobs="$3"; shift 3
  local name="terminus2__$(echo "$model" | tr '/:' '__')"
  local base_args=(); [ -n "$API_BASE" ] && base_args=(--ak "api_base=$API_BASE")
  echo "==== $model: $k attempt(s), max_turns=$MAX_TURNS -> $jobs/$name"
  smoke "$model" "$API_BASE" || { echo "  skipped: endpoint check failed (setup failure, not a task result)"; return; }
  "$HARBOR" run -p "$TASK" -a terminus-2 -m "$model" "${base_args[@]}" \
    --ak "max_turns=$MAX_TURNS" --ak temperature=0 "$@" \
    -k "$k" -n 1 -o "$jobs" --job-name "$name" -y -q > "$jobs/$name.log" 2>&1
  echo "  harbor exit $?"
}

case "${1:-}" in
  smoke)
    [ -n "${2:-}" ] || { echo "usage: smoke <litellm-model>"; exit 1; }
    smoke "$2" "$API_BASE"
    ;;
  run)
    [ -n "${2:-}" ] || { echo "usage: run \"<model> [<model>...]\" [k]"; exit 1; }
    k="${3:-1}"; JOBS="$WORK/model-trials-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$JOBS"
    conditions "$JOBS" "$2"
    for model in $2; do trial "$model" "$k" "$JOBS"; done
    summarize "$JOBS"
    ;;
  ollama)
    model="${2:-qwen3:4b}"; k="${3:-1}"
    command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
    pgrep -x ollama >/dev/null || { ollama serve > "$WORK/ollama.log" 2>&1 & sleep 3; }
    ollama pull "$model" || exit 1
    JOBS="$WORK/model-trials-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$JOBS"
    conditions "$JOBS" "ollama_chat/$model"
    API_BASE="http://localhost:11434" trial "ollama_chat/$model" "$k" "$JOBS" --agent-timeout-multiplier 4
    summarize "$JOBS"
    ;;
  *)
    sed -n '2,12p' "$0"; exit 1 ;;
esac
