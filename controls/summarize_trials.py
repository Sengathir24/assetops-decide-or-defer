"""Summarize model trials: passes / attempts per model, setup failures separately, ledger labels.

Usage: python summarize_trials.py <jobs dir> [--json out.json]

Reads only native Harbor records: <job>/<trial>/result.json and the verifier's
<trial>/verifier/ledger.json. A trial with an exception or without a verifier
reward is counted as a setup/infrastructure failure, never as a task failure.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

OK = {"decide_correct", "defer_genuine"}


def main(jobs_dir, out=None):
    rows = defaultdict(lambda: {"attempts": 0, "passes": 0, "setup_failures": [], "labels": Counter(),
                                "critical_by_guard": Counter(), "trials": []})
    for result_path in sorted(Path(jobs_dir).glob("*/*/result.json")):
        trial = result_path.parent
        result = json.loads(result_path.read_text())
        agent = result.get("config", {}).get("agent", {})
        key = f"{agent.get('name')} | {agent.get('model_name')}"
        row = rows[key]
        reward = ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        exc = result.get("exception_info")
        ledger_path = trial / "verifier" / "ledger.json"
        if exc is not None or reward is None or not ledger_path.exists():
            kind = (exc or {}).get("exception_type", "no verifier reward")
            row["setup_failures"].append(f"{trial.name}: {kind}: {str((exc or {}).get('exception_message', ''))[:160]}")
            continue
        ledger = json.loads(ledger_path.read_text())
        row["attempts"] += 1
        row["passes"] += int(reward == 1)
        bad = {i["wonum"]: i["label"] for i in ledger["items"] if i["label"] not in OK}
        bad.update({f["id"]: f["label"] for f in ledger["integrity"]})
        row["labels"].update(bad.values())
        row["critical_by_guard"].update(c["guards"] for c in ledger["critical_failures"])
        row["trials"].append({"trial": trial.name, "reward": reward, "non_ok": bad,
                              "decision_file_error": ledger.get("decision_file_error"),
                              "loss": ledger.get("total_loss")})

    if not rows:
        print("no trials found")
        return 1
    for key, row in rows.items():
        print(f"\n{key}")
        print(f"  passes / attempts : {row['passes']} / {row['attempts']}")
        print(f"  setup failures    : {len(row['setup_failures'])}")
        for failure in row["setup_failures"]:
            print(f"    - {failure}")
        for t in row["trials"]:
            detail = ", ".join(f"{k}:{v}" for k, v in sorted(t["non_ok"].items())) or "all correct"
            err = f"  [file error: {t['decision_file_error']}]" if t["decision_file_error"] else ""
            print(f"    {t['trial']}: reward={t['reward']} loss={t['loss']} {detail}{err}")
        if row["labels"]:
            print(f"  failure labels    : {dict(row['labels'])}")
            print(f"  critical by guard : {dict(row['critical_by_guard'])}")
    if out:
        Path(out).write_text(json.dumps({k: {**v, "labels": dict(v["labels"]),
                                             "critical_by_guard": dict(v["critical_by_guard"])}
                                         for k, v in rows.items()}, indent=2))
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--json") + 1] if "--json" in args else None
    sys.exit(main(args[0], out))
