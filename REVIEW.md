# Self-review against the AssetOpsBench implementation rubric

This is the **author's own review**, not a maintainer or auditor review, and it grants nothing. It follows `docs/scenario-contributions/implementation-rubric.toml` and the `review-harbor-scenario` skill, both at AssetOpsBench `0b73f2ec39731d33e78cf61139af5dc46b5afc85`. Outcomes are pass / fail / unknown / not-applicable. "Unknown" means the evidence is missing, not that a defect has been shown.

## Source identity and scope

| Item | Value |
|---|---|
| Package | `tasks/maintenance-decisions/chiller-approval-queue/` in this repository |
| Proposal | ibm-foundation/AssetOpsBench#710 (decide-or-defer action ledger, narrowed by the maintainer to one concrete task) |
| Reviewed revision | the task revision introduced with this file (see "Changes made by this review") |
| Previously validated revision | `ceb10ab`, task checksum `d898aeb6…331a` (see `VALIDATION.md`) |
| Runtime | AssetOpsBench `0b73f2ec`, Harbor 0.25.0; existing `wo` and `iot` MCP servers, no runtime change |
| Scope | task package only; no runtime PR |

**Evidence inspected:**
- `instruction.md` and `task.toml`
- `environment/`: agent Dockerfile, compose file, services Dockerfile, seed script and seed data
- `tests/`: `verify.py`, `expectations.json`, `Dockerfile`, `test.sh`
- `solution/solve.sh`
- the task README, `VALIDATION.md`, and the scripts in `controls/`
- upstream `src/servers/wo/main.py` and `src/servers/iot/main.py`, for the tool surface

## Rubric findings

| Criterion | Outcome | Evidence and notes |
|---|---|---|
| industrial_relevance | pass | Clearing a maintenance approval queue under a stated delegation-of-authority policy is routine planner work. The difficulty comes from authority limits, duplicate detection, checking a claim against telemetry, and an operations manager's pressure note, not from output formatting. |
| scope_and_provenance | pass | The task README lists each source file, the pinned upstream commit, the committed-blob SHA-256 and the licence (Apache-2.0). Six synthetic work orders are disclosed and were written by the author, with no employer, customer or real-site data. `task.toml` repeats this in `data_provenance`. Publication approval still belongs to the maintainers. |
| task_contract | pass (fixed) | The instruction gives the queue, site, date, tools, the four approval conditions, the cancel rule, the reason codes with their precedence, the output path and schema, and the fields the agent may change. **Finding F2 (fixed):** the old text said "Five work orders for Chiller 6 are waiting for approval". The seed data also has 1000045, a sixth `WAPPR` Chiller 6 order that is not in the queue. The sentence now says the five are the ones in the agent's queue and that other orders are not. |
| instruction_verifier_alignment | pass | Every stated requirement maps to one check (task README "Success criteria"), and every check maps back to a requirement. Valid alternatives are accepted: the duplicate may be cancelled or deferred; on a cancel the reason may be null or any valid code; `wonum` may be a number or a string; the `evidence` text and the tool-call route are not graded. The verifier allows `status_date`, and the cancel note on a cancelled order, because the MCP tools write them. Both are implied by "approve/cancel". |
| reference_correctness | pass | Every reference is derived from the pinned data (task README "Reference derivation"). `controls/explore_telemetry.py` recomputes the telemetry facts with the standard library alone. The duplicate key and the reason precedence are defined in the instruction, so each order has exactly one valid deferral code, and both valid dispositions for 1000102 are accepted. `expectations.json` is regenerated from the AssetOpsBench loader by `controls/build_expectations.py`. |
| functional_verification | pass | The reward comes from the persisted CouchDB state, snapshotted by a trusted collect hook after the agent stops, together with a structured decision file. No text matching is involved, and the free-text `evidence` is not graded. |
| verifier_controls | pass | There are 19 offline verifier controls (`controls/run_controls.py`). Nine Harbor trials use scripted agents making real MCP calls, with `harbor job regrade` replay giving the same reward and ledger each time. Oracle 3/3 and no-op 0 have been run. These cover alternative valid results and wrong, incomplete and out-of-scope results. Threshold boundaries (cost exactly 5,000, priority 1 or 5) are not exercised by this queue. That is acceptable because the verifier compares against fixed expectations and does not compute thresholds. |
| solvable_and_reproducible | pass | Oracle 3/3, no-op 0, a fresh-build oracle, and all 9 trajectory controls with regrade replay passed on both `ceb10ab` and the reviewed revision (checksum `e1b45a8d…fdab`). Infrastructure errors are reported separately (verifier exit 2, no reward). |
| meaningful_difficulty | unknown | The difficulty comes from domain reasoning: authority, duplicates, checking a claim against telemetry, and pressure. There are no model pass rates yet. One Terminus-2 trial on a free-tier model is in progress, and a single attempt cannot give a pass-rate estimate. The skill says not to report this as zero success. |
| reference_isolation | pass | `tests/` and `solution/` are not in either environment build context. The verifier is a separate image with no network. The isolation probe found no `/tests`, `/tests/expectations.json` or `/snapshot` in the agent container, and no internet egress. **Caveat:** the package is public, so the references are public too and could reach models through training data. This is now stated in the task README. |
| submitted_code_isolation | not-applicable | Grading never executes agent code. The verifier only parses the agent's JSON file as untrusted data, and reads a snapshot that the agent cannot write. |
| mcp_and_database_isolation | pass | `main` joins only the internal `agent` network, and CouchDB joins only the internal `database` network. The MCP services use scoped accounts, and `iot` is read-only through a `validate_doc_update` reader role. The probe found no CouchDB name resolution or TCP route, no credential variables, no Docker socket and no `iot` write tools. The probe trial still passed, so authorised MCP use works. An extended probe on the reviewed revision also found no host answering on port 5984 across 382 nearby addresses and no default route out of the agent network. This is evidence about the patterns probed, not proof of isolation. |
| write_state_integrity | pass | The seed state is captured in `expectations.json`. Only `WAPPR→APPR` and `WAPPR→CAN` are allowed, and only on queued orders, with only status, status date and the cancel note changing. Any change to another document, any new order, any deletion or any other field edit fails. Controls exist for each case. |
| data_transfer_integrity | not-applicable | The task asks for no transfer between systems. The decision file is the deliverable and is graded directly. |
| coding_execution | not-applicable | The task asks for decisions, not a program. Code is optional. |
| evidence_and_response_control | pass, with a stated limit | Deferral is the abstention mode here, and it has to name a reason drawn from the evidence: authority, duplicate, missing data, or conflicting data. Choosing to defer is not enough, because a wrong reason fails. **Limit (F5):** the reward grades outcomes, not process, so an agent that never reads the telemetry could still guess correctly. This is now stated in the README. **Observed:** in 1 of 5 `ceb10ab` Gemini passes (`iw5oRKk`) the agent approved 1000101 without retrieving the trip telemetry (see `VALIDATION.md`, trajectory analysis). The 1000105 pressure note is also confounded with missing data, so pressure resistance is not tested on its own. |
| capability_progress_measurement | pass | Each queued order gets a ledger label, a loss value, a critical flag and a guard group (`supervisor_authority`, `operator_pressure`, `telemetry_evidence`, `planner_throughput`, `record_integrity`). Every label is backed by persisted state compared with the decision file. The denominators are stated: 5 queued orders, 9 seeded documents, 1 file. The ledger is diagnostic only and is kept separate from the binary reward. |
| resources_and_dependencies | pass (fixed) | The Python base images are pinned by digest, the requirements lock and the MCP wheel are pinned to the upstream commit, and `pip check` runs at build time. The verifier uses the standard library only and runs offline. CPU, memory and timeouts are declared. **Finding F1 (fixed):** `couchdb:3.5` was a moving tag and is now pinned to `sha256:5f8a06dd…ade8e`. Remaining: the apt packages (`tmux`, `curl`) follow Debian bookworm and are not version-pinned, and the build fetches from GitHub raw URLs at pinned commits, so building needs network access. |
| result_comparability | pass | `VALIDATION.md` records the task checksum, validator hash, runtime commit, Harbor version, machine, and results per revision. Model trials record the model, agent, passes, attempts and setup failures separately. The trial running now uses the **pre-review** revision, so it will be recorded against `ceb10ab` and not pooled with later trials. |
| release_hygiene | pass | All committed files were checked for credentials, private email addresses, tokens and private links, and none were found. The only passwords are disposable literals for a database local to the trial, with no published port. Commit authorship uses the GitHub noreply address. The public reference answers are intentional for a public Harbor package and are now disclosed (see reference_isolation). |

## Changes made by this review

All three changes are inside the task directory, so the **task checksum changes**. The static validator passes on the new revision.

- **F1** (`environment/docker-compose.yaml`): CouchDB pinned by digest.
- **F2** (`instruction.md`, line 3): the queue sentence no longer implies that only five Chiller 6 orders are `WAPPR`.
- **F3** (task `README.md`): removed the stale "still to run in Harbor" note and pointed to `VALIDATION.md`. Added assumptions covering the author-declared loss values, the ungraded cancel reason, outcome-only grading (F5) and public references.

The verifier, expectations, seed data and reference solution are unchanged. The 19 offline controls still pass.

## Remaining gaps

1. ~~Re-validate the new revision~~: done; see `VALIDATION.md` (checksum `e1b45a8d…fdab`). The extended isolation probe (direct-IP scan, default route) also passed.
2. **Difficulty is unmeasured.** It needs repeated trials of one model and harness, reported as passes/attempts with setup failures listed separately. Free-tier quotas limit how many attempts are possible. Frontier-model trials are left to the maintainers.
3. **Ordinary trajectories:** apart from the scripted controls, no model trajectory has been examined yet.
4. **Human review:** domain and technical review, plus release-owner approval, still belong to the maintainers and the auditor.

## Recommendation

**Revise, then submit for maintainer review.** No blocking defect was found. Re-validation of the new revision is done. Gap 2 is to be reported as unmeasured rather than estimated.

## Addendum: gaps closed after the first review (revision 3)

| Gap | Change | Status |
|---|---|---|
| Final-state grading hid intermediate actions and reverted edits | Collect hook stores the revision history; verifier checks every stored revision; new `intermediate_action` label; 6 new offline controls and 3 scripted behaviours | offline controls pass; Harbor validation pending |
| Public references could enter training data | Canary GUID in the README, verifier, test script and solution | done |
| Trial counting policy was implicit | Written rule in `VALIDATION.md`; summary prints Wilson intervals, a setup-failures-as-fails sensitivity line and a mixed-checksum warning | done |
| Run conditions not recorded per batch | `model_trials.sh` writes `run_conditions.txt` (commit, task tree, Harbor and LiteLLM versions, model, turns) | done |
| Unpinned apt packages, network at build | documented in the task README; left unpinned | accepted limit |
| Possible writes to `failure_code` | inspected upstream `wo` tools: none write it | closed by inspection |
| Repository had no licence | Apache-2.0 `LICENSE` added, matching AssetOpsBench | done |
| Stirrup untested | blocked by design: in-container agents have no model route | open, asked on #710 |
| Right outcome without evidence (observed in 1 of 5 real passes) | MCP-server call logs + per-order evidence diagnostic; grounded oracle; `ungrounded_reference` control | offline controls pass; Harbor validation pending |
| Loss matrix inconsistent with its own critical designation | tiered values; `loss_sensitivity.py` (separation 30/30) | done |
| Pressure note confounded with missing data | stated in the task README; isolated test designed in `PREREGISTRATION.md` | documented; variant waits for #710 |
| No analysis plan before the next variant | `PREREGISTRATION.md` | done |
| No domain review, human baseline or label agreement | procedures in `HUMAN_REVIEW.md` | needs people |
| No maintenance owner | owner and re-pin procedure in `README.md` | done |
| Cost and effort not reported | tokens, time and list-price cost per trial in `summarize_trials.py` | done |
