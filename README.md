# AssetOpsBench decide-or-defer tasks

Harbor task packages for [AssetOpsBench](https://github.com/ibm-foundation/AssetOpsBench), proposed in [#710](https://github.com/ibm-foundation/AssetOpsBench/issues/710). They test whether an agent can tell a decision it is authorised to make from one it must hand to a person, and whether its report matches what it actually did.

| Task | Path | Status |
|---|---|---|
| Chiller 6 approval queue | `tasks/maintenance-decisions/chiller-approval-queue` | oracle 3/3 reward 1, no-op 0, 9 trajectory controls with regrade and isolation probe pass (see [VALIDATION.md](VALIDATION.md)); no model trials yet |

`controls/` holds reviewer tooling. Nothing in it is copied into an agent image.

| File | What it does |
|---|---|
| `run_controls.py` | Offline verifier controls: alternative-valid and deliberately wrong end states |
| `explore_telemetry.py` | Recomputes the telemetry facts behind the reference answers |
| `build_expectations.py` | Regenerates `tests/expectations.json` from the seed CSV, using the pinned AssetOpsBench loader |

## Run

```sh
python controls/run_controls.py          # no Docker needed
python controls/explore_telemetry.py

# With Docker, from an AssetOpsBench checkout with the pinned Harbor venv:
python scripts/scenario_review/validate.py <this repo>/tasks/maintenance-decisions/chiller-approval-queue --proposal 710
python scripts/scenario_review/validate.py <...same path...> --proposal 710 --execute --jobs-dir /tmp/aob-jobs
```

Data comes from AssetOpsBench sample data (Apache-2.0), plus synthetic work orders written for this task. See each task's README for provenance.
