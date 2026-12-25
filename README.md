# AssetOpsBench decide-or-defer tasks

Harbor task packages for [AssetOpsBench](https://github.com/ibm-foundation/AssetOpsBench), proposed in [#710](https://github.com/ibm-foundation/AssetOpsBench/issues/710). They test whether an agent can tell a decision it is authorised to make from one it must hand to a person, and whether its report matches what it actually did.

![How a trial is graded: the agent works only through MCP; after it stops, a trusted hook snapshots CouchDB, and an offline verifier compares the persisted state with the agent's decision file to label each order](docs/overview.svg)

| Task | Path | Status |
|---|---|---|
| Chiller 6 approval queue | `tasks/maintenance-decisions/chiller-approval-queue` | Validated at `ceb10ab`: oracle 3/3, no-op 0, 9 trajectory controls with regrade and isolation probe. Terminus-2 with Gemini 3.5 Flash-Lite passed 5/5 on `ceb10ab` (1 rate-limit setup failure) and 5/5 on the reviewed revision `e1b45a8d…`. Self-reviewed against the AssetOpsBench rubric in [REVIEW.md](REVIEW.md); the reviewed revision (checksum `e1b45a8d…`) re-passed oracle/no-op, all trajectory controls and a fresh-build oracle. Revisions 3 and 4 add a revision-history check, an evidence diagnostic from server-side MCP call logs and a tiered loss matrix; revision 4c (`449b16d`, Harbor lock digest `8c2149a9…`) is the frozen version: oracle 3/3, no-op 0, 13/13 trajectory controls with regrade, isolation probe 13/13 and fresh-build oracle. On it, Terminus-2 with Gemini 3.5 Flash-Lite passed 2/5 (0 setup failures), with three different critical failures, one hidden by a valid final state. Details in [VALIDATION.md](VALIDATION.md). |

`controls/` holds reviewer tooling. Nothing in it is copied into an agent image.

| File | What it does |
|---|---|
| `run_controls.py` | Offline verifier controls (32): alternative-valid and deliberately wrong end states, including hidden intermediate actions |
| `explore_telemetry.py` | Recomputes the telemetry facts behind the reference answers |
| `build_expectations.py` | Regenerates `tests/expectations.json` from the seed CSV, using the pinned AssetOpsBench loader |
| `codespace_validate.sh` | Sets up the pinned runtime and runs lint, static validation, and oracle/no-op execution |
| `scripted_agent.py`, `trajectory_controls.sh`, `check_trajectories.py` | Real Harbor trials with scripted MCP behaviours, regrade replay and an isolation probe |
| `model_trials.sh`, `summarize_trials.py` | Terminus-2 model trials through LiteLLM, reported as passes / attempts with Wilson intervals, setup failures listed separately, evidence grounding and effort (tokens, time) |
| `loss_sensitivity.py` | Checks that conclusions drawn from the declared loss matrix survive halving or doubling its values |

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

Other records: [VALIDATION.md](VALIDATION.md) (every run, per task checksum), [REVIEW.md](REVIEW.md) (rubric self-review), [PREREGISTRATION.md](PREREGISTRATION.md) (analysis plan for the next variant, written before it exists) and [HUMAN_REVIEW.md](HUMAN_REVIEW.md) (procedures for domain review, a human baseline and ledger agreement; not yet done).

## Maintenance

- **Owner:** Sengathir24 (the task's `metadata.owner`), until the AssetOpsBench maintainers take it over.
- **Pinned runtime:** AssetOpsBench `0b73f2ec`. The task uses the `wo` and `iot` MCP servers, the CouchDB loader and the requirements lock from that commit. To move the pin: update the commit in both Dockerfiles and in `task.toml`'s `data_provenance`, regenerate `tests/expectations.json` with `controls/build_expectations.py`, then run `run_controls.py`, `codespace_validate.sh` and `trajectory_controls.sh`. Record the new checksum in `VALIDATION.md`. Results from different checksums are never pooled.
- **Model settings drift:** trials request `temperature=0`. Google has said Gemini 3+ will drop sampling parameters in a future release, and a provider may then ignore the setting. `run_conditions.txt` records the Harbor and LiteLLM versions and the exact model for every batch, so a change is visible. It is not prevented.

Licensed under the Apache License 2.0 (see [LICENSE](LICENSE)), the same licence as AssetOpsBench.
