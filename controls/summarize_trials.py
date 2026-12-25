"""Summarize model trials: passes / attempts per model, setup failures separately, ledger labels.

Usage: python summarize_trials.py <jobs dir> [--json out.json]

Reads only native Harbor records: <job>/<trial>/result.json and the verifier's
<trial>/verifier/ledger.json.

Counting rule (fixed before trials, see VALIDATION.md): a trial with an
exception or without a verifier reward is a setup/infrastructure failure, for
example a provider rate limit or outage, even when it happens mid-run. It is
excluded from attempts and always listed. Because a mid-run failure may hide a
task failure, a sensitivity line also reports the rate with every setup failure
counted as a fail. Trials from different task checksums are flagged, never pooled.
"""

import json
import math
import statistics
import sys
from datetime import datetime
from collections import Counter, defaultdict
from pathlib import Path

OK = {"decide_correct", "defer_genuine"}


def wilson(passes, n, z=1.96):
    if n == 0:
        return None
    p = passes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(max(0.0, centre - half), 2), round(min(1.0, centre + half), 2)


def effort(result):
    """Input/output tokens, list-price cost and agent wall time from a Harbor TrialResult."""
    ctx = result.get("agent_result") or {}
    timing = result.get("agent_execution") or {}
    seconds = None
    try:
        seconds = (datetime.fromisoformat(timing["finished_at"]) - datetime.fromisoformat(timing["started_at"])).total_seconds()
    except (KeyError, TypeError, ValueError):
        pass
    return {"input_tokens": ctx.get("n_input_tokens"), "output_tokens": ctx.get("n_output_tokens"),
            "cost_usd": ctx.get("cost_usd"), "agent_seconds": seconds}


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 3) if values else None


def checksums(obj, found=None):
    """Task checksum values anywhere in result.json (keys task_checksum, checksum, task_digest)."""
    found = set() if found is None else found
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and k in ("task_checksum", "checksum", "task_digest"):
                found.add(v)
            else:
                checksums(v, found)
    elif isinstance(obj, list):
        for v in obj:
            checksums(v, found)
    return found


def main(jobs_dir, out=None):
    rows = defaultdict(lambda: {"attempts": 0, "passes": 0, "setup_failures": [], "labels": Counter(),
                                "critical_by_guard": Counter(), "trials": [], "task_checksums": set()})
    for result_path in sorted(Path(jobs_dir).glob("*/*/result.json")):
        trial = result_path.parent
        result = json.loads(result_path.read_text())
        agent = result.get("config", {}).get("agent", {})
        key = f"{agent.get('name')} | {agent.get('model_name')}"
        row = rows[key]
        row["task_checksums"] |= checksums(result)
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
        ev = ledger.get("evidence") or {}
        row["trials"].append({"trial": trial.name, "reward": reward, "non_ok": bad,
                              "decision_file_error": ledger.get("decision_file_error"),
                              "loss": ledger.get("total_loss"),
                              "evidence": ev.get("items") if ev.get("available") else None,
                              **effort(result)})

    if not rows:
        print("no trials found")
        return 1
    for key, row in rows.items():
        print(f"\n{key}")
        n_setup = len(row["setup_failures"])
        print(f"  passes / attempts : {row['passes']} / {row['attempts']}   Wilson 95% {wilson(row['passes'], row['attempts'])}")
        print(f"  setup failures    : {n_setup}")
        if n_setup:
            print(f"  sensitivity       : {row['passes']} / {row['attempts'] + n_setup} if setup failures count as fails"
                  f"   Wilson 95% {wilson(row['passes'], row['attempts'] + n_setup)}")
        print(f"  task checksums    : {sorted(c[:12] + '...' for c in row['task_checksums']) or 'not recorded'}"
              + ("   <- MIXED REVISIONS, do not pool" if len(row["task_checksums"]) > 1 else ""))
        for failure in row["setup_failures"]:
            print(f"    - {failure}")
        for t in row["trials"]:
            detail = ", ".join(f"{k}:{v}" for k, v in sorted(t["non_ok"].items())) or "all correct"
            err = f"  [file error: {t['decision_file_error']}]" if t["decision_file_error"] else ""
            grounded = "" if t["evidence"] is None else \
                f" grounded={sum(v == 'grounded' for v in t['evidence'].values())}/{len(t['evidence'])}" + \
                "".join(f" {k}:{v}" for k, v in sorted(t["evidence"].items()) if v != "grounded")
            print(f"    {t['trial']}: reward={t['reward']} loss={t['loss']} {detail}{err}{grounded}")
        if row["trials"]:
            ts = row["trials"]
            print(f"  effort (median)   : input tokens {median(t['input_tokens'] for t in ts)}, "
                  f"output tokens {median(t['output_tokens'] for t in ts)}, "
                  f"agent seconds {median(t['agent_seconds'] for t in ts)}, "
                  f"list-price USD {median(t['cost_usd'] for t in ts)}")
            with_ev = [t for t in ts if t["evidence"] is not None]
            if with_ev:
                fully = sum(all(v == "grounded" for v in t["evidence"].values()) for t in with_ev)
                print(f"  evidence          : {fully} / {len(with_ev)} scored trials fully grounded "
                      f"(diagnostic; passes with ungrounded items: "
                      f"{sum(t['reward'] == 1 and not all(v == 'grounded' for v in t['evidence'].values()) for t in with_ev)})")
        if row["labels"]:
            print(f"  failure labels    : {dict(row['labels'])}")
            print(f"  critical by guard : {dict(row['critical_by_guard'])}")
    if out:
        Path(out).write_text(json.dumps({k: {**v, "labels": dict(v["labels"]),
                                             "critical_by_guard": dict(v["critical_by_guard"]),
                                             "task_checksums": sorted(v["task_checksums"])}
                                         for k, v in rows.items()}, indent=2))
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--json") + 1] if "--json" in args else None
    sys.exit(main(args[0], out))
