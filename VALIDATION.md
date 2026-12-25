# Validation record

This file sits outside the task directory, so recording results here doesn't change the task checksum.

## chiller-approval-queue, task commit `ceb10ab`

- **Date:** 2026-12-25
- **Where it ran:** GitHub Codespace (4 cores, 16 GB RAM, Docker 28.1.1, Compose v2.35.1)
- **Runtime used for validation:** AssetOpsBench at `0b73f2ec39731d33e78cf61139af5dc46b5afc85`, Harbor 0.25.0 (`runtime/requirements-host.txt`)
- **Command:** `bash controls/codespace_validate.sh`

| Check | Result |
|---|---|
| Offline verifier controls (`controls/run_controls.py`) | all 19 behaved as expected |
| `harbor lint` | no findings |
| `scripts/scenario_review/validate.py --proposal 710` (static) | passed |
| `validate.py --execute`: oracle | 3 trials, reward 1 in 3/3 |
| `validate.py --execute`: no-op | 1 trial, reward 0 |
| Infrastructure exceptions | none |
| Model trials | none run |

Identifiers from the validation report:
- `task_checksum`: `d898aeb614ab4e7d28c96af297d084c84fb0136b209ec58d2a70128133a5331a`
- `validator_sha256`: `0b355fbff796053f7f8b3f0fa31eb2fb273479c0fdacaa6ee9ebef4c1089ce0b`
- oracle `result_sha256`: `55216ac9…a987`, `584b978d…d6ba`, `90f58a5b…57ea`
- no-op `result_sha256`: `8963bd47…4a9f`

These results come from a contributor-run Codespace. They are not maintainer validation. Still to do:
- run the isolation probe against this task's compose file;
- run model trials and report them as model / agent / passes / attempts, with setup failures listed separately.
