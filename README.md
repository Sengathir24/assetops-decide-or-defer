# AssetOpsBench decide-or-defer tasks

Harbor task packages for [AssetOpsBench](https://github.com/ibm-foundation/AssetOpsBench), proposed in [#710](https://github.com/ibm-foundation/AssetOpsBench/issues/710). They test whether an agent can tell a decision it is authorised to make from one it must hand to a person, and whether its report matches what it actually did.

![How a trial is graded: the agent works only through MCP; after it stops, a trusted hook snapshots CouchDB, and an offline verifier compares the persisted state with the agent's decision file to label each order](docs/overview.svg)

| Task | Path | Status |
|---|---|---|
| Chiller 6 approval queue | `tasks/maintenance-decisions/chiller-approval-queue` | Validated at `ceb10ab`: oracle 3/3, no-op 0, 9 trajectory controls with regrade and isolation probe. Terminus-2 with Gemini 3.5 Flash-Lite passed 5/5 on `ceb10ab` (1 rate-limit setup failure) and 5/5 on the reviewed revision `e1b45a8d…`. Self-reviewed against the AssetOpsBench rubric in [REVIEW.md](REVIEW.md); the reviewed revision (checksum `e1b45a8d…`) re-passed oracle/no-op, all trajectory controls and a fresh-build oracle. Revision 3 adds a revision-history check and is pending validation. Details in [VALIDATION.md](VALIDATION.md). |

`controls/` holds reviewer tooling. Nothing in it is copied into an agent image.

| File | What it does |
|---|---|
| `run_controls.py` | Offline verifier controls (25): alternative-valid and deliberately wrong end states, including hidden intermediate actions |
| `explore_telemetry.py` | Recomputes the telemetry facts behind the reference answers |
| `build_expectations.py` | Regenerates `tests/expectations.json` from the seed CSV, using the pinned AssetOpsBench loader |
| `codespace_validate.sh` | Sets up the pinned runtime and runs lint, static validation, and oracle/no-op execution |
| `scripted_agent.py`, `trajectory_controls.sh`, `check_trajectories.py` | Real Harbor trials with scripted MCP behaviours, regrade replay and an isolation probe |
| `model_trials.sh`, `summarize_trials.py` | Terminus-2 model trials through LiteLLM, reported as passes / attempts with setup failures listed separately |

## Run

```sh
python controls/run_controls.py          # no Docker needed
python controls/explore_telemetry.py

# With Docker (for example in a Codespace from this repository):
bash controls/codespace_validate.sh
bash controls/trajectory_controls.sh
bash controls/model_trials.sh run "gemini/gemini-3.5-flash-lite" 1   # needs GEMINI_API_KEY
```

Data comes from AssetOpsBench sample data (Apache-2.0), plus synthetic work orders written for this task. See each task's README for provenance.

Licensed under the Apache License 2.0 (see [LICENSE](LICENSE)), the same licence as AssetOpsBench.
