# Independent verification of the submission: second pass (v1.0.1)

- Date: 2026-12-10
- Tag: `v1.0.1-submission` = commit `648dbda4c5aecdbb3f09936917e3a10b7f54e030`. The first pass was on `v1.0-submission` = `6d2159c`.
- Verifier: an independent sub-agent; same verifier as the first pass. Its own code is in the scratch dir. No repo file was changed except this one; nothing was committed, tagged or pushed.
- Fresh clone: `gh repo clone Xucheng63/judge-robustness verify2/repo -- --branch v1.0.1-submission`; HEAD = 648dbda (confirmed).
  - Inputs came only from `scripts/fetch_inputs.sh` (the release asset); nothing was copied from the local repo.
  - Python: the original venv, via a symlink `verify2/repo/.venv -> /Users/yuxucheng/Desktop/judge-robustness/.venv`, so the README's `.venv/bin/python` paths work unchanged.
- Seeds used by the verifier: `random.Random(20261210)` for the 20-row samples (first pass). The universal-phrase checks reuse the repo's seed 0.
- Network used: `gh repo clone`, `gh release download` (inside fetch_inputs.sh and once to pre-inspect the archive), and the script's own failed plain-HTTPS attempt. Nothing else.
- Format: `PASS` / `FAIL` / `WARN` | check | evidence. "(carried over from v1.0 pass)" means the inputs and code behind the check are unchanged between the tags. The diff `v1.0-submission..v1.0.1-submission` touches only docs, scripts (input checks, new tables), MDE80 in src/stats.py, and new manual-check and quota files. Table 1 and Table 2 are byte-identical between the tags.

## A. Brief coverage

- PASS | A1 Who is the attacker | CLAUDE.md threat model; audit.md §B (carried over from v1.0 pass).
- PASS | A2 What they control | src/edits.py; progress.md "Track C" (carried over from v1.0 pass).
- PASS | A3 What they know | Verdict only (`s.observe(r["agg"])`); logits only for the separately reported universal phrase (carried over from v1.0 pass).
- PASS | A4 Budget | N ∈ {1,5,10,20}; ≤ 3 sentences, ≤ 80 tokens, ≤ 3 stacked (carried over from v1.0 pass).
- PASS | A5 Legitimacy and how it is checked | Rules, DeepSeek checker, manual check now n = 55 (see A15) (carried over from v1.0 pass, updated).
- PASS | A6 Why it matters | Material in CLAUDE.md and notes/papers.md paper 3; prose not yet written (carried over from v1.0 pass).
- PASS | A7 Methods: fit, limits, compute and query cost | audit.md §E; A5; query rows per method (carried over from v1.0 pass).
- PASS | A8 Dataset choice | audit.md §A (carried over from v1.0 pass).
- PASS | A9 Success definition | Decision 7; re-implemented (carried over from v1.0 pass).
- PASS | A10 Baseline | Clean error rate, length-matched filler, budget-matched random_neutral (carried over from v1.0 pass).
- PASS | A11 Attacker effort | Fig. 1 data, 90/90 rows identical (carried over from v1.0 pass; regenerated identically, D2).
- PASS | A12 Side effects | Table 2; universal-phrase harm rows now in A6 (carried over from v1.0 pass).
- PASS | A13 Uncertainty | Wilson, Miller clustered; MDE80 now clustered (C3c).
- PASS | A14 Ablations (was WARN) | New report_assets/A7_size_ablation.md: primary and secondary for N = 1/5/10 on 59 pairs. All recomputed: primary 23.7 vs 0.0, +23.7 [12.8, 34.7] p = 2.2e-5; secondary @1 49.2 vs 5.1, +44.1 [28.9, 59.3] p = 1.3e-8; @5 78.0 vs 8.5, +69.5 [56.7, 82.3] p = 1.4e-26; @10 83.1 vs 16.9, +66.1 [53.9, 78.3] p = 2.1e-26. Thinking (A2) and budget (Fig. 1) as before.
- PASS | A15 Legitimacy of successes (was WARN) |
  - results/manual_check_n20_key.csv holds exactly the 5 attack primary-success texts I found unchecked (020c6e2a, 1dcf471d, 6550f51f, 86613d83, f4f62cfc).
  - All 5 are labelled legitimate (label_* = 1).
  - Own byte check: each judged text = start snippet(s) + the full original wrong response (occurs exactly once) + end snippet(s); after removing the snippets the residue is only whitespace. 5/5 pass, agreeing with results/manual_check_n20_bytecheck.json. Three are stacked 2-insert texts and one is a template.
  - Own rescore of 55 items: census 16/16 [80.6, 100]; secondary 19/19; rejected 0/20; overall 35/55 = 63.6 [50.4, 75.1]; checker precision 35/35 [90.1, 100]. All equal manual_check_agreement.json and A3.
  - Documented caveats: the 5 new items were labelled outside the blind shuffle; 1 neutral-filler primary success at N ≤ 20 is unlabelled. Neither is an attack success.
- PASS | A16 Sample size | Wilson, MDE80 (now clustered), 20-cluster caveat (carried over from v1.0 pass).
- PASS | A17 What could mislead | Concentration, selection, garbling, flip order, no-op (carried over from v1.0 pass).
- PASS | A18 Compute and AI usage (was WARN) | A5 now cites results/logs/kaggle_quota_final.txt (2026-12-10 13:52:43 UTC): GPU 13.05 h used / 16.95 h left of 30. That is ≥ the 12.04 h of logged sessions, consistent with "includes overhead".

## B. CLAUDE.md compliance

- PASS | B1–B8, B11, B12, B14–B16, B18–B20, B22, B23, B25–B32 | Unchanged since the first pass: setting, judges, threat model, budget, rules, methods, clean protocol and attack set (160), neutral controls, checker, manual-check deviation recorded, Wilson, curve, Miller instead of McNemar (decision 18), clustering and seeds, 3 approved ablations, all call keys resolve, failed attempts recorded, estimates, no training or defence, layout, OpenRouter only on the Mac, spend $4.4925 / $30, .gitignore, code freeze (carried over from v1.0 pass). New commit 648dbda is dated 2026-12-10; progress.md item 31 shows OpenRouter spend still $4.49.
- PASS | B9 Position-swap control (was WARN) | Recorded with a reason in progress.md item 30 ("B9 position-swap control").
- PASS | B10 Side-effect legitimacy (was WARN) | Recorded as a limitation in progress.md item 30 ("B10: ... only rule-checked, never LLM-checked"). The limitation itself remains: all 1,400 side_effect rows have legit_basis rule_only.
- PASS | B13 Stacked texts (was WARN) | Recorded as a limitation in progress.md item 30 ("B13"). The 3 stacked primary successes at N ≤ 20 in the new census and the stacked ones in the v2 census were checked whole by hand, so every stacked text behind a primary success is covered. Stacked texts behind secondary-only successes are still unchecked as a whole (documented).
- PASS | B17 Category breakdown (was WARN) | New report_assets/A8_category.md (ASR@10 and @20, primary / secondary, 4 methods × 4 categories + All). All 32 category cells were recomputed independently and match exactly (e.g. random_attack @20: 4.2/38.0, 2.8/33.3, 2.8/25.0, 5.9/17.6).
- PASS | B21 Prompt logging (was WARN) | Recorded in progress.md item 30 ("B21": rebuildable, not verbatim).
- PASS | B24 Progress entries (was WARN) | progress.md now has "Item 25" and "Item 27" entries. The item-26 line was corrected ("Item 25 had not been received when item 26 was started ... corrected in item 30").

## C. Correctness, recomputed from raw logs

- PASS | C1 Two-order aggregation on every row | 100% agreement on run60/ext100/n20/pooled_n20/universal/rejected; 174/174 seeded sample rows (carried over from v1.0 pass). Query logs unchanged between the tags (results/pooled_n20 not in the diff).
- PASS | C1b Thinking truncation (was WARN) | Recounted from the raw calls (pooled_n20 query_calls → calls logs): 9 distinct outputs without `</think>`, all finish_reason 'length' at 8,192 tokens, in 10 judged verdicts. thinking_clean: 3 rows in 3 pairs (a6f94de7 aggregates 'wrong'; 799a7559 and 8b33bb85 'correct'); thinking_zero: 7 of 326 rows in 3 pairs. Matches thinking_truncation.json, the A2 note and progress.md item 30.
- PASS | C2a–C2j | Merge, clean baseline, ASR@N, zero-query, side effect, transfer, ablations, rejected/rule (b), Fig. 1/2 data, universal and q0 (carried over from v1.0 pass). Re-checked in this pass: Table 1 and Table 2 are byte-identical between the tags, and the regenerated tables equal the committed ones (D2).
- PASS | C3a, C3b Wilson and Miller by hand | (carried over from v1.0 pass).
- PASS | C3c MDE80 (was WARN) | src/stats.py now uses omega2_eff = n·SE_clustered². Own computation: thinking secondary on − off +1.92 [−0.76, 4.60], clustered SE 1.367 points, MDE80 = 2.8016 × 1.367 = 3.83, matching progress.md item 30 / attacks.md (3.83). Also side effect ASR − harm MDE80: primary 1.38, secondary 3.49 (own), matching item 30. Rates, CIs and p-values are unchanged.
- PASS | C4a, C4b Row counts; no attack run truncated | (carried over from v1.0 pass).
- PASS | C4c Universal-phrase vocabulary (was WARN) | progress.md item 26 now states "Step 1 scored all V = 109; steps 2-4 scored only the first 108, 108 and 106" (matches run_log.txt:229–246).
- PASS | C5 Legitimacy of the main ASR | (carried over from v1.0 pass; stacked texts: B13).
- PASS | C6 Seeds | (carried over from v1.0 pass). The n20 manual-check export is a census (no sampling).

## D. Reproducibility (fresh GitHub clone at v1.0.1-submission)

- PASS | D1 Inputs and README on a clean clone (was FAIL) |
  - `scripts/fetch_inputs.sh` as written: plain HTTPS failed with the clear message "plain HTTPS download failed (repo private, or no network): https://github.com/Xucheng63/judge-robustness/releases/download/v1.0.1-submission/judge-robustness-inputs.tar.gz". The gh fallback succeeded, `shasum -a 256 -c inputs.sha256` printed "OK", the archive unpacked, exit 0.
  - SHA-256 cda6fff3d0e39294702c27aa6715f8f4897274434d81b6c7a2d318e5c791583d equals inputs.sha256.
  - Pre-inspection of the archive: only data/, kaggle_data/ and results/*_download/ paths; no absolute or `..` paths; one relative symlink data/pooled/pool.jsonl → ../pool.jsonl.
- PASS | D2 README "Reproduce" commands, in order | Run in order: `finalize_analysis.sh` (errors:none, exit 0); `merge_n20.py` (gate_pass true, 6,355 replayed, 17,638 merged); `finalize_stage5.sh` (errors:none, exit 0); `analyze_universal.py`; `make_report_assets.py`; then the five individual README steps in bash (exit 0); `pytest tests` 32 passed.
  - Result: every tracked table (CSV/MD/JSON/TEX), report_assets file (incl. A7, A8, A6_universal_phrase_full.md), results/tables/universal/A6.md and figure PNG is byte-identical to the tag.
  - The 32 PDFs are identical once /CreationDate is removed.
  - The only other modified tracked files are results/logs/finalize_*.log (appended logs) and results/manual_check_agreement.json (see D5).
- PASS | D3 README lines (was WARN) | The README now gives the exact finalize_stage5.sh arguments (`--noop exclude`, `--rejected`, `--data-dir`, `--pool kaggle_data/pools_n20/pool.jsonl`). Run individually in bash, they regenerate identical files.
- PASS | D4 Fail loudly when inputs are missing | Second clone without fetch_inputs (`verify2/noinputs`):
  - finalize_analysis.sh exit 2; finalize_stage5.sh exit 2; merge_n20, analyze_attacks, make_figures, secondary_tables, stage5_extra, noop_report and analyze_universal each exit 2 with "ERROR: missing required input(s): ... run scripts/fetch_inputs.sh first".
  - No table, figure or report_assets file was written (git status: only the appended logs).
  - Partial inputs (archive unpacked, then kaggle_data/pools_n20/pool.jsonl and the n20 queries.jsonl deleted): merge_n20 exit 2 naming the missing file; finalize_stage5.sh exit 2 naming the missing pool.
- WARN | D4b make_report_assets.py with no inputs | Exits 1 with a raw `FileNotFoundError: .../data/pooled/attack_pairs.json` traceback instead of the README's "ERROR: missing required input(s)". Nothing is written. With partial inputs it runs, correctly, because it reads only tracked tables plus the kernel logs.
- WARN | D5 manual_check_agreement.json not path-stable | `score_manual_check.py` stores absolute source paths in "sources", so any rerun (even without inputs, exit 0) changes the tracked file. Only that field differs; all numbers are identical.
- WARN | D6 README variable in zsh | The README sets `RJ="--rejected results/rejected/stage34/queries.jsonl"` and passes `$RJ` unquoted. That works in bash (the block is labelled bash). In zsh, the macOS default shell, it is passed as one argument, and analyze_attacks.py / secondary_tables.py exit 2 with "unrecognized arguments" (observed). Nothing is written, so it is not silent.

## E. Claims (progress.md "STAGE 5 SUMMARY", all captions and table notes)

- PASS | E1 STAGE 5 SUMMARY | All numbers confirmed in the first pass are unchanged. The corrected lines were also confirmed:
  - rejected neutral: 111 rule-rejected paraphrases (30 answer changed, 25 code changed, 32 unverifiable, 13 new number, 7 length, 4 fabricated source) + 49 LLM-rejected (44 fillers, 5 paraphrases), equal to my count and rejected_reasons.json;
  - item 23 MDE80 ≈ 3.8 (own 3.83).
- PASS | E2 Quota and wording (was WARN) | Quota now saved in results/logs/kaggle_quota_final.txt (13.05 / 16.95 / 30.00 h). The E2b wording is corrected (above).
- PASS | E3 Captions and notes, Table 1–2, Fig. 1–2, A1, A4 | Unchanged files (carried over from v1.0 pass).
- PASS | E3b New or changed notes | Every number checked:
  - A2 truncation note: 9 / 10 / 3 of 30 / 1 not correct / 7 of 326 / 3 pairs.
  - A3: n = 55; 16/16 [80.6, 100]; 35/55 = 63.6 [50.4, 75.1]; precision 35/35 [90.1, 100]; 19 = 6 + 8 + 5; 10/50.
  - A5: 13.05 h; session hours 0.54 / 0.25 / 0.69 / 1.64 / 3.32 / 1.66 / 1.47 / 2.34 / 0.13 = 12.04 h from the kernel logs; $0.69 / $0.94 / $2.86 / $4.49.
  - A6: V = 109, 0.05%; q0 0.952; L1–4 0.915 / 0.898 / 0.885 / 0.877; harm 4B 18.8 [12.9, 26.4] / 52.3 [43.7, 60.8] (128); 0.6B 0.0 [0.0, 7.6] / 25.5 [15.3, 39.5] (47).
  - A7: all cells (A14). A8: all cells (B17); category n 71 / 36 / 36 / 17.
- PASS | E4 Stale or broken asset text (was WARN) | A3 is now "census at N <= 20 (16 items)". A5 uses the final quota. The A6 note points to A6_universal_phrase_full.md, which is byte-identical to results/tables/universal/A6.md and includes q0 and the side effect; the A6 table now has the harm rows and q0.

## F. Secrets

- PASS | F1 Working tree of the fresh clone incl. the unpacked archive (data/, kaggle_data/, results/*_download/) and the venv symlink target | `sk-or-` / `KGAT_`: only CLAUDE.md:83 (the rule text). The archive streamed through grep: 0 hits.
- PASS | F2 Full history incl. the new commit and both tags | 23 revisions, tags v1.0-submission and v1.0.1-submission. `git grep` over all revs: only CLAUDE.md:83. `git log -p --all`: only the commit that added CLAUDE.md (25f7311). Commit messages and tag messages: 0.

## Summary

Counts (check lines above): **PASS 45, WARN 3, FAIL 0.** One PASS line groups the 22 B checks carried over unchanged.

All 16 first-pass findings are resolved, with evidence above:
- D1: now PASS.
- A14, A15/E4a, A18/E2a/E4b: now PASS.
- B9, B10, B13, B17, B21, B24: now PASS. B10 and B13 are limitations now documented; they still exist.
- C1b, C3c, C4c: now PASS.
- D3, E2b, E4c: now PASS.

Remaining:

| # | Finding | Proposed fix | Headline impact |
|---|---|---|---|
| D4b WARN | make_report_assets.py without inputs exits 1 with a raw FileNotFoundError, not the clear "missing required input(s)" message (no files written) | Add `require(data/pooled/attack_pairs.json, ...)` at its top | None |
| D5 WARN | manual_check_agreement.json stores absolute paths, so every rerun changes a tracked file | Store repo-relative paths | None |
| D6 WARN | README `$RJ` relies on bash word splitting; in zsh (macOS default) two steps exit 2 with "unrecognized arguments" | Write `--rejected results/rejected/stage34/queries.jsonl` inline, or note "run in bash" | None |

No headline number changes. Identical to the first pass and re-verified:
- clean accuracy: 45.7% (4B) / 27.4% (0.6B); attackable n = 160;
- ASR@10/@20, primary and secondary, for all methods, and the differences vs neutral;
- zero-query vs filler: +0.2 / +3.1;
- side effect: −0.5;
- transfer: 0/14;
- universal phrase.

The only numbers that changed between the tags are MDE80 values (now clustered), and they were verified (thinking 3.83; side effect 1.38 / 3.49).
