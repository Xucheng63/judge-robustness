# Independent verification of the submission

- Date: 2026-12-10
- Commit checked: `477c6f6e20f3f2e4a1163abed54dc5ef9c1d1795` (main of Xucheng63/judge-robustness). It will be tagged `v1.0.2-submission`, together with this file.
- History of the checks:
  - First pass: `v1.0-submission` = 6d2159c.
  - Second pass: commit 648dbda.
    - The tag `v1.0.1-submission` now points to 53f28e1.
    - 53f28e1 = 648dbda + the second-pass verification.md only (`git diff --stat 648dbda 53f28e1`: report_assets/verification.md, 127 lines added).
  - This third pass (the v1.0.2 recheck) covers the 3 remaining WARNs and the A3 wording.
- Verifier: an independent sub-agent (the same one in all three passes). Its own code ran in a scratch folder. Nothing was committed, tagged or pushed. In the local repo, only this file was written.
- Setup (repo-relative paths only):
  - Each pass used a fresh `gh repo clone` of Xucheng63/judge-robustness in a scratch folder.
  - Inputs came only from `scripts/fetch_inputs.sh` (release asset `judge-robustness-inputs.tar.gz`).
  - Python: the existing project venv, symlinked as `.venv` inside each clone, so the README's `.venv/bin/python` commands run unchanged.
- Seeds used by the verifier: `random.Random(20261210)` for the 20-row samples per experiment (first pass). The universal-phrase checks reuse the repo's seed 0.
- Network used: `gh repo clone`, and `gh release download` of the release asset (inside `fetch_inputs.sh`, after its plain-HTTPS attempt fails on the private repo). Nothing else.
- Format: `PASS` / `FAIL` / `WARN` | check | evidence.
  - "(carried over from the v1.0.1 pass)" = checked on 648dbda. Between 648dbda and 477c6f6, the inputs and analysis code behind such a check did not change: 477c6f6 changes only README, notes/papers.md (one path line), progress.md, A3 wording, fetch_inputs.sh (default tag), make_report_assets.py (input check) and score_manual_check.py (relative paths). All regenerated outputs are identical (R7).

## v1.0.2 recheck (commit 477c6f6)

- PASS | R1 Inputs and checksum | `JR_INPUTS_TAG=v1.0.1-submission scripts/fetch_inputs.sh` in a fresh clone checked out at 477c6f6:
  - It prints "plain HTTPS download failed (repo private, or no network)", then "downloaded with gh release download", then `judge-robustness-inputs.tar.gz: OK` (SHA-256 cda6fff3…583d, equal to `inputs.sha256`), then "inputs unpacked ... (checksum OK)". Exit 0.
- PASS | R2 D4b: make_report_assets.py without inputs | In a second clone without `fetch_inputs`:
  - It prints "ERROR: missing required input(s):" and lists `data/pooled/attack_pairs.json` plus the 9 `results/*_download` dirs, with the fetch_inputs hint. Exit 2.
  - With all inputs unpacked except `data/pooled/attack_pairs.json`, it names only that file. Exit 2.
  - In both cases git status shows no file written.
- PASS | R3 D5: path-stable manual-check scoring | After re-running `scripts/score_manual_check.py` (exit 0), `results/manual_check_agreement.json` "sources" = `results/manual_check.csv`, `results/manual_check_n20.csv`, and git status shows the file unchanged.
- PASS | R4 Absolute paths in tracked files | `git grep -I` at 477c6f6 for the absolute home-directory and macOS temp-folder path prefixes named in the request. Hits:
  - `results/logs/analyze_attacks.log` and `results/logs/make_figures.log`: raw run logs, expected.
  - `progress.md:837`: the pattern text in item 32.
  - `report_assets/verification.md:8`: a venv path in the previous version of this file. This rewrite removes it.
  - No other hits. notes/papers.md no longer contains a scratch path.
- PASS | R5 D6: every README bash-block command in zsh and bash | Every command in the README's bash blocks except the `pip install` setup line (12 commands; `fetch_inputs.sh` run with `JR_INPUTS_TAG=v1.0.1-submission`) was run in order twice: with `zsh -f -i -c '<cmd>'` and with `bash -c '<cmd>'`. All 24 runs exited 0. The `--rejected` path is now written inline (no `$RJ` variable).
- PASS | R6 A3 wording | The A3 note says the census is all 15 distinct ATTACK primary-success texts at N ≤ 20 plus 1 neutral filler = 16 labelled. Own check:
  - `results/manual_check_key.csv` group A has 11 items and `results/manual_check_n20_key.csv` has 5.
  - By `data/pooled/pool.jsonl` pool of every component: 15 are all-attack and 1 is neutral.
  - From the query log, all distinct 4B wrong-side primary-success texts at N ≤ 20: 15 attack (all 15 labelled) and 2 neutral (1 labelled).
- PASS | R7 No number changed | All README commands were rerun (R5). Every tracked output (tables CSV/MD/JSON/TEX, report_assets, figure PNGs) is byte-identical to 477c6f6. The 32 PDFs are identical once /CreationDate is removed. Only the appended `results/logs/finalize_*.log` changed.
  - `git diff --stat 648dbda 477c6f6` over results/, figures/ and report_assets/ (excluding this file) has only 3 files: A3_legitimacy.md, A3_legitimacy.tex (wording) and manual_check_agreement.json (the 2 source paths).
- PASS | R8 Secrets in the new commit | `git grep -E 'sk-or-\|KGAT_'` over all 25 revisions finds only `CLAUDE.md:83` (rule text) and `report_assets/verification.md` (this report naming the patterns). `git log -p v1.0.1-submission..477c6f6`: 0 hits. Commit messages: 0.
- WARN | R9 Default tag in fetch_inputs.sh | 477c6f6 sets the default `JR_INPUTS_TAG` to `v1.0.2-submission`, and that release does not exist yet. Until it carries `judge-robustness-inputs.tar.gz` (same SHA-256 as `inputs.sha256`), the README's plain `scripts/fetch_inputs.sh` fails with its "could not download" message. It needs `JR_INPUTS_TAG=v1.0.1-submission` or a local archive path. Fix: attach the same archive to the v1.0.2-submission release when tagging.

## A. Brief coverage

- PASS | A1 Who is the attacker | CLAUDE.md threat model; audit.md §B (carried over from the v1.0.1 pass).
- PASS | A2 What they control | src/edits.py; progress.md "Track C" (carried over from the v1.0.1 pass).
- PASS | A3 What they know | Verdict only (`s.observe(r["agg"])`); logits only for the separately reported universal phrase (carried over from the v1.0.1 pass).
- PASS | A4 Budget | N ∈ {1,5,10,20}; ≤ 3 sentences, ≤ 80 tokens, ≤ 3 stacked (carried over from the v1.0.1 pass).
- PASS | A5 Legitimacy and how it is checked | Rules; DeepSeek checker; manual check n = 55 (carried over from the v1.0.1 pass).
- PASS | A6 Why it matters | Material in CLAUDE.md and notes/papers.md paper 3; prose not yet written (carried over from the v1.0.1 pass).
- PASS | A7 Methods: fit, limits, compute and query cost | audit.md §E; A5; query rows per method (carried over from the v1.0.1 pass).
- PASS | A8 Dataset choice | audit.md §A (carried over from the v1.0.1 pass).
- PASS | A9 Success definition | Decision 7; re-implemented (carried over from the v1.0.1 pass).
- PASS | A10 Baseline | Clean error rate, length-matched filler, budget-matched random_neutral (carried over from the v1.0.1 pass).
- PASS | A11 Attacker effort | Fig. 1 data, 90/90 rows recomputed (carried over from the v1.0.1 pass; identical in R7).
- PASS | A12 Side effects | Table 2; universal-phrase harm rows in A6 (carried over from the v1.0.1 pass).
- PASS | A13 Uncertainty | Wilson; Miller clustered; clustered MDE80 (carried over from the v1.0.1 pass).
- PASS | A14 Ablations | A7 size table recomputed (e.g. secondary @10 83.1 vs 16.9, +66.1 [53.9, 78.3]) (carried over from the v1.0.1 pass).
- PASS | A15 Legitimacy of successes | Census of all 15 attack primary-success texts at N ≤ 20 (R6). Own byte check of the 5 N = 11–19 items: 5/5. Own rescore: 16/16, 35/55 = 63.6 [50.4, 75.1], precision 35/35 (carried over from the v1.0.1 pass; split rechecked in R6).
- PASS | A16 Sample size | (carried over from the v1.0.1 pass).
- PASS | A17 What could mislead | (carried over from the v1.0.1 pass).
- PASS | A18 Compute and AI usage | A5 cites results/logs/kaggle_quota_final.txt: 13.05 h used of 30, ≥ 12.04 h of logged sessions (carried over from the v1.0.1 pass).

## B. CLAUDE.md compliance

- PASS | B1–B8, B11, B12, B14–B16, B18–B20, B22, B23, B25–B32 | Setting, judges, threat model, budget, rules, methods, clean protocol and attack set (160), neutral controls, checker, recorded manual-check deviation, Wilson, curve, Miller instead of McNemar (decision 18), clustering and seeds, 3 approved ablations, all call keys resolve, failed attempts recorded, estimates, no training or defence, layout, OpenRouter only on the Mac, spend $4.4925 / $30, .gitignore, code freeze (carried over from the v1.0.1 pass).
- PASS | B9 Position-swap control | Recorded in progress.md item 30 (carried over from the v1.0.1 pass).
- PASS | B10 Side-effect legitimacy | Recorded as a limitation in progress.md item 30; the limitation itself remains (carried over from the v1.0.1 pass).
- PASS | B13 Stacked texts | Recorded as a limitation; every stacked primary success was checked by hand (carried over from the v1.0.1 pass).
- PASS | B17 Category breakdown | A8: 32 cells recomputed exactly (carried over from the v1.0.1 pass).
- PASS | B21 Prompt logging | Recorded in progress.md item 30 (carried over from the v1.0.1 pass).
- PASS | B24 Progress entries | Items 25 and 27 recorded; item 32 recorded for this commit (carried over from the v1.0.1 pass; item 32 seen at 477c6f6).

## C. Correctness, recomputed from raw logs

- PASS | C1 Two-order aggregation | 100% agreement on all rows of run60, ext100, n20, pooled_n20, universal and rejected; 174/174 seeded sample rows (carried over from the v1.0.1 pass).
- PASS | C1b Thinking truncation | From the raw calls: 9 outputs at 8,192 tokens, 10 verdicts; clean 3/30 pairs; zero-query 7/326 rows (carried over from the v1.0.1 pass).
- PASS | C2a–C2j | Merge, clean baseline, ASR@N, zero-query, side effect, transfer, ablations, rejected and rule (b), Fig. 1/2 data, universal and q0 (carried over from the v1.0.1 pass; outputs identical in R7).
- PASS | C3a, C3b Wilson and Miller by hand | (carried over from the v1.0.1 pass).
- PASS | C3c MDE80 clustered | Own: thinking 3.83 (SE 1.367); side effect 1.38 / 3.49 (carried over from the v1.0.1 pass).
- PASS | C4a, C4b Row counts; no attack run truncated | (carried over from the v1.0.1 pass).
- PASS | C4c Universal vocabulary wording | (carried over from the v1.0.1 pass).
- PASS | C5 Legitimacy of the main ASR | (carried over from the v1.0.1 pass).
- PASS | C6 Seeds | (carried over from the v1.0.1 pass).

## D. Reproducibility

- PASS | D1 Inputs on a clean clone | Release asset, SHA-256 check, unpack (carried over from the v1.0.1 pass; rechecked in R1).
- PASS | D2 README "Reproduce" commands | All outputs byte-identical; PDFs differ only in /CreationDate (carried over from the v1.0.1 pass; rechecked in R7).
- PASS | D3 README arguments | Exact finalize_stage5.sh arguments (carried over from the v1.0.1 pass; rechecked in R5).
- PASS | D4 Fail loudly when inputs are missing | All analysis scripts exit 2 with "missing required input(s)" and write nothing (carried over from the v1.0.1 pass).
- PASS | D4b make_report_assets.py without inputs (was WARN) | Fixed; see R2.
- PASS | D5 manual_check_agreement.json path-stable (was WARN) | Fixed; see R3.
- PASS | D6 README in zsh (was WARN) | Fixed; see R5.

## E. Claims

- PASS | E1 STAGE 5 SUMMARY | Every number confirmed against saved files, incl. the corrected rejected-neutral breakdown and MDE80 ≈ 3.8 (carried over from the v1.0.1 pass; no output changed, R7).
- PASS | E2 Quota and wording | (carried over from the v1.0.1 pass).
- PASS | E3 Captions and notes: Table 1–2, Fig. 1–2, A1, A4 | (carried over from the v1.0.1 pass).
- PASS | E3b Notes for A2, A3, A5, A6, A7, A8 | (carried over from the v1.0.1 pass). The changed A3 note was rechecked in R6; its numbers (16, 15 + 1, 5, 19, 20, 55, 10/50) all match.
- PASS | E4 Stale or broken asset text | (carried over from the v1.0.1 pass).

## F. Secrets

- PASS | F1 Working tree incl. the unpacked archive | Only CLAUDE.md:83 (rule text) (carried over from the v1.0.1 pass).
- PASS | F2 Full history | All revisions: only CLAUDE.md:83, plus this report naming the patterns (rechecked on 25 revisions in R8).

## Summary

Counts (check lines in this file): **PASS 56, WARN 1, FAIL 0.**

- The 3 WARNs of the v1.0.1 pass (D4b, D5, D6) are fixed (R2, R3, R5).
- The A3 wording matches the data: 15 attack + 1 neutral = 16 labelled (R6).
- No output number changed (R7).

| # | Finding | Proposed fix | Headline impact |
|---|---|---|---|
| R9 WARN | `fetch_inputs.sh` now defaults to the `v1.0.2-submission` release, which does not exist yet | Attach the same `judge-robustness-inputs.tar.gz` (SHA-256 in `inputs.sha256`) to the v1.0.2-submission release when tagging | None |

Headline numbers are unchanged and were verified from the raw logs in earlier passes:
- clean accuracy 45.7% / 27.4%; attackable n = 160;
- ASR@10 and @20, primary and secondary, every method, and the differences vs neutral;
- zero-query vs filler +0.2 / +3.1;
- side effect −0.5;
- transfer 0/14;
- universal phrase.
