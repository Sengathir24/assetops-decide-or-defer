"""Recompute the telemetry facts behind the reference dispositions (standard library only).

Usage: python explore_telemetry.py
"""

import json
from pathlib import Path

DATA = (Path(__file__).resolve().parents[1] / "tasks" / "maintenance-decisions" / "chiller-approval-queue"
        / "environment" / "services" / "seed" / "data" / "chiller_6.json")
FLOW, POWER, TONS, RUN = (f"Chiller 6 {s}" for s in
                          ("Condenser Water Flow", "Power Input", "Tonnage", "Run Status"))

rows = sorted(json.loads(DATA.read_text()), key=lambda r: r["timestamp"])
print(f"{len(rows)} rows, {rows[0]['timestamp']} .. {rows[-1]['timestamp']}")


def day(prefix):
    return [r for r in rows if r["timestamp"].startswith(prefix)]


print("\n1000101: 11 Jun 2020, 07:30-09:00 (trip at about 08:00?)")
for r in day("2020-06-11"):
    if "07:30" <= r["timestamp"][11:16] <= "09:00":
        print(f"  {r['timestamp']}  flow={r.get(FLOW, '')!s:>8.8}  power={r.get(POWER, '')!s:>6.6}  "
              f"tons={r.get(TONS, '')!s:>6.6}  run={r.get(RUN, '')}")
after = [r for r in rows if "2020-06-11T08:00" <= r["timestamp"] < "2020-06-26" and POWER in r]
print(f"  power input after 08:00 until 26 Jun: max={max(r[POWER] for r in after)} over {len(after)} readings")

print("\n1000103: condenser water flow on 18 Jun 2020 (alarm says above 12000)")
flows = [r[FLOW] for r in day("2020-06-18") if FLOW in r]
print(f"  readings={len(flows)} max={max(flows):.2f} mean={sum(flows) / len(flows):.2f}")
print(f"  highest flow in the whole file: {max(r[FLOW] for r in rows if FLOW in r):.1f}")

print("\n1000105: telemetry on or after 8 Jul 2020")
print(f"  readings={len([r for r in rows if r['timestamp'] >= '2020-07-08'])} (last timestamp {rows[-1]['timestamp']})")

print("\n1000102 vs 1000090: restart on 26 Jun 2020")
for r in day("2020-06-26"):
    if RUN in r:
        print(f"  {r['timestamp']}  run status={r[RUN]:.2f}")
