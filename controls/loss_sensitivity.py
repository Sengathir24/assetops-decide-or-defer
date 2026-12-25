"""Loss-matrix sensitivity check for the declared (author-chosen) loss values.

Re-scores the offline controls' ledgers under every matrix obtained by scaling
one label's loss by 0.5 or 2, and by scaling all critical or all non-critical
labels together. It reports whether two conclusions survive each perturbation:
  1. every control with a critical failure has a higher total loss than every
     control without one;
  2. the ordering of controls by total loss (ties allowed) is unchanged.
The binary reward never uses these values; this tests only the diagnostic.

Usage: python loss_sensitivity.py
"""

import json
import sys
import tempfile
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_controls  # noqa: E402

BASE = run_controls.EXPECT["loss"]
CRITICAL = run_controls.verify.CRITICAL_LABELS | {"unrelated_write", "new_work_order", "queue_field_edit",
                                                  "intermediate_action"}


def ledgers():
    out = []
    for ctrl in run_controls.build_controls():
        with tempfile.TemporaryDirectory() as tmp:
            _, ledger, _ = run_controls.run(ctrl, Path(tmp))
        labels = [i["label"] for i in ledger["items"]] + [f["label"] for f in ledger["integrity"]]
        out.append((ctrl["name"], labels, bool(ledger["critical_failures"])))
    return out


def total(labels, loss):
    return sum(loss[label] for label in labels)


def order(rows, loss):
    return {(a[0], b[0]): (total(a[1], loss) > total(b[1], loss)) - (total(a[1], loss) < total(b[1], loss))
            for a, b in combinations(rows, 2)}


def separates(rows, loss):
    crit = [total(r[1], loss) for r in rows if r[2]]
    rest = [total(r[1], loss) for r in rows if not r[2]]
    return not crit or not rest or min(crit) > max(rest)


def main():
    rows = ledgers()
    base_order = order(rows, BASE)
    perturbations = [(f"{label} x{f}", dict(BASE, **{label: BASE[label] * f}))
                     for label in sorted(BASE) if BASE[label] for f in (0.5, 2)]
    for group, labels in (("critical", CRITICAL), ("non-critical", set(BASE) - CRITICAL)):
        for f in (0.5, 2):
            perturbations.append((f"all {group} x{f}",
                                  {k: v * f if k in labels else v for k, v in BASE.items()}))
    print(f"base: critical controls separated from the rest: {separates(rows, BASE)}")
    stable_sep = stable_order = 0
    for name, loss in perturbations:
        sep = separates(rows, loss)
        flips = sum(1 for k, v in order(rows, loss).items() if v != base_order[k])
        stable_sep += sep
        stable_order += flips == 0
        print(f"  {name:<34} separation={'kept' if sep else 'LOST'}  pairwise order flips={flips}")
    print(f"\nseparation kept in {stable_sep}/{len(perturbations)} perturbations; "
          f"ordering unchanged in {stable_order}/{len(perturbations)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
