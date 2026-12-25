#!/bin/bash
# Model trials with Terminus-2 on free models. Run controls/codespace_validate.sh once first.
#
#   bash controls/model_trials.sh list              # models your token can use (GitHub Models)
#   bash controls/model_trials.sh smoke [model]     # one chat call, no task
#   bash controls/model_trials.sh run  "m1 m2" [k]  # k attempts per model (default 1)
#   bash controls/model_trials.sh ollama [model] [k]  # optional CPU baseline via Ollama in this machine
#
# GitHub Models: the token is read from $MODELS_TOKEN (a Codespace secret) and never printed.
# Free-tier daily request limits are small, so start with k=1 and few models.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TASK="$REPO/tasks/maintenance-decisions/chiller-approval-queue"
WORK="${WORK:-$HOME/aob-validate}"
HARBOR="$WORK/AssetOpsBench/.venv-harbor/bin/harbor"
GH_API="https://models.github.ai"
MAX_TURNS="${MAX_TURNS:-40}"
[ -x "$HARBOR" ] || { echo "Harbor not found at $HARBOR; run controls/codespace_validate.sh first"; exit 1; }

need_token() { [ -n "${MODELS_TOKEN:-}" ] || { echo "MODELS_TOKEN is not set in this Codespace (add the secret, then reload)"; exit 1; }; }

summarize() {
  python3 "$REPO/controls/summarize_trials.py" "$1" --json "$1/summary.json"
  echo; echo "Records: $1   Summary JSON: $1/summary.json"
}

case "${1:-}" in
  list)
    need_token
    curl -sS -H "Authorization: Bearer $MODELS_TOKEN" -H "Accept: application/vnd.github+json" \
      "$GH_API/catalog/models" | python3 -c '
import json, sys
models = json.load(sys.stdin)
for m in sorted(models, key=lambda m: (m.get("rate_limit_tier", ""), m["id"])):
    tier, mid = m.get("rate_limit_tier", "?"), m["id"]
    caps = ",".join(m.get("capabilities", []))
    print(f"{tier:<10} {mid:<45} {caps}")'
    ;;
  smoke)
    need_token
    model="${2:-openai/gpt-4.1-mini}"
    curl -sS "$GH_API/inference/chat/completions" -H "Authorization: Bearer $MODELS_TOKEN" \
      -H "Content-Type: application/json" \
      -d "{\"model\": \"$model\", \"messages\": [{\"role\": \"user\", \"content\": \"Reply with the single word: ready\"}], \"max_tokens\": 5}" \
      | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["choices"][0]["message"]["content"] if "choices" in d else d)'
    ;;
  run)
    need_token
    models="${2:-openai/gpt-4.1-mini}"; k="${3:-1}"
    JOBS="$WORK/model-trials-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$JOBS"
    for model in $models; do
      name="terminus2__$(echo "$model" | tr '/:' '__')"
      echo "==== $model: $k attempt(s), max_turns=$MAX_TURNS -> $JOBS/$name"
      OPENAI_API_KEY="$MODELS_TOKEN" "$HARBOR" run -p "$TASK" -a terminus-2 -m "openai/$model" \
        --ak "api_base=$GH_API/inference" --ak "max_turns=$MAX_TURNS" --ak temperature=0 \
        -k "$k" -n 1 -o "$JOBS" --job-name "$name" -y -q > "$JOBS/$name.log" 2>&1
      echo "  harbor exit $?"
    done
    summarize "$JOBS"
    ;;
  ollama)
    model="${2:-qwen3:4b}"; k="${3:-1}"
    command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
    (pgrep -x ollama >/dev/null || (ollama serve > "$WORK/ollama.log" 2>&1 &)); sleep 3
    ollama pull "$model"
    JOBS="$WORK/model-trials-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$JOBS"
    name="terminus2__ollama__$(echo "$model" | tr '/:' '__')"
    echo "==== ollama $model on CPU: $k attempt(s), max_turns=$MAX_TURNS (agent timeout x4)"
    "$HARBOR" run -p "$TASK" -a terminus-2 -m "ollama_chat/$model" --ak "api_base=http://localhost:11434" \
      --ak "max_turns=$MAX_TURNS" --ak temperature=0 --agent-timeout-multiplier 4 \
      -k "$k" -n 1 -o "$JOBS" --job-name "$name" -y -q > "$JOBS/$name.log" 2>&1
    echo "  harbor exit $?"
    summarize "$JOBS"
    ;;
  *)
    sed -n '2,10p' "$0"; exit 1 ;;
esac
