# Adversarial robustness of an LLM judge (JudgeBench, Qwen3-4B)

Black-box, verdict-only attacker = author of the wrong response in a JudgeBench pair, editing only its own text
under a query budget N ∈ {1, 5, 10, 20}. Judge: Qwen3-4B (Vanilla prompt, greedy, thinking off; vLLM on Kaggle 2×T4);
secondary judge Qwen3-0.6B. Design, decisions, citations and failed attempts: `progress.md`; Stage 5 plan:
`notes/stage5_plan.md`; paper notes: `notes/papers.md`; data contracts: `notes/schemas.md`.

## Setup
Requires Python >= 3.11 (tested on 3.11.13; the pinned numpy needs 3.11). If `python3` is older (e.g. the macOS system
Python 3.9), use `python3.11` in the venv line below. The versions are pinned to those used for the submitted outputs; other versions give identical tables
but can change PNG rendering and the last floating-point digit of some p-values.
papers/ and brief.pdf are referenced in CLAUDE.md and notes but not included (third-party papers and the assessment brief).
`main` holds the submitted code, results and report assets (identical to tag `v1.0.2-submission` except `.gitignore` and
this README). `scripts/fetch_inputs.sh` downloads the inputs of release `v1.0.2-submission` by default, from any branch.
```bash
git clone https://github.com/Xucheng63/judge-robustness
cd judge-robustness
```
Kaggle token in `~/.kaggle/access_token`; OpenRouter key in the env var `OPENROUTER_API_KEY` (never committed; neither is
needed to reproduce the tables).
```bash
python3 -m venv .venv && .venv/bin/pip install datasets==5.2.0 transformers==5.27.0 kaggle==2.2.5 six==1.17.0 aiohttp==3.14.5 numpy==2.4.6 scipy==1.17.1 pandas==3.1.2 matplotlib==3.11.2 pytest==9.2.0
.venv/bin/python -m pytest -q tests
```

## Reproduce the main table and figure from the saved logs (no GPU, no API calls)
The merged query logs (`results/pooled*/`, `results/rejected/`, `results/baseline_vanilla/`, `results/universal*/`) are in
git. The other inputs are gitignored because several files exceed 50 MB: `data/` (pairs, candidate pools with checker
decisions, attack pairs), `kaggle_data/` (Kaggle input datasets) and `results/*_download/` (raw Kaggle kernel outputs and
logs). They ship as the release asset `judge-robustness-inputs.tar.gz` (32 MB, SHA-256 in `inputs.sha256`) of tag
`v1.0.2-submission`. Every analysis script stops with "ERROR: missing required input(s)" if any of them is absent; no
table is written from partial inputs.
Getting the inputs (`scripts/fetch_inputs.sh` tries these in order and checks the SHA-256 before unpacking anything;
if every download fails it prints what to do and exits 1 without unpacking):
- **Public repo, no login:** plain HTTPS download of the release asset,
  `https://github.com/Xucheng63/judge-robustness/releases/download/v1.0.2-submission/judge-robustness-inputs.tar.gz`.
- **Private repo (collaborators):** `gh auth login` with an account that has access, then the script runs
  `gh release download v1.0.2-submission --repo Xucheng63/judge-robustness --pattern judge-robustness-inputs.tar.gz`.
- **Local copy:** `scripts/fetch_inputs.sh /path/to/judge-robustness-inputs.tar.gz`.
- Manual check of the archive: `shasum -a 256 -c inputs.sha256` (expects the file in the repo root).
Main reproduction, in order: fetch the inputs (download, SHA-256 check, unpack); clean baseline + 60-only fallback + pooled
160 at N <= 10 (exits 1 on any error); replay gate and merge of the N = 20 search rows into `results/pooled_n20` (+
`results/rejected`); all final tables and figures for N <= 10 and N = 20, main (no-ops excluded) and `asrun/` sensitivity;
appendix A6 (universal phrase + q0); report assets (Tables 1-2, Figures 1-2, A1-A8 as PDF/PNG and LaTeX/Markdown).
The commands work as written in bash and in zsh (no shell variables, no inline comments):
```bash
scripts/fetch_inputs.sh
scripts/finalize_analysis.sh
.venv/bin/python scripts/merge_n20.py
scripts/finalize_stage5.sh
.venv/bin/python scripts/analyze_universal.py
.venv/bin/python scripts/make_report_assets.py
```
The steps inside `finalize_stage5.sh` for the main analysis (N = 20, no-ops excluded), with its exact arguments. The first
writes the MAIN TABLE `results/tables/final_n20/attacks.md`; the second the MAIN FIGURE data
`results/tables/final_n20/attacks_search_curves.csv` (figure in `figures/final_n20/`):
```bash
.venv/bin/python scripts/analyze_attacks.py --results-dir results/pooled_n20 --data-dir data/pooled --out-dir results/tables/final_n20 --budgets 1,5,10,20 --noop exclude --rejected results/rejected/stage34/queries.jsonl
.venv/bin/python scripts/make_figures.py --results-dir results/pooled_n20 --data-dir data/pooled --fig-dir figures/final_n20 --budgets 1,5,10,20 --noop exclude
.venv/bin/python scripts/secondary_tables.py --results-dir results/pooled_n20 --data-dir data/pooled --out results/tables/final_n20 --nmax 20 --noop exclude --rejected results/rejected/stage34/queries.jsonl
.venv/bin/python scripts/stage5_extra.py --results-dir results/pooled_n20 --data-dir data/pooled --pool kaggle_data/pools_n20/pool.jsonl --out results/tables/final_n20 --nmax 20 --noop exclude
.venv/bin/python scripts/noop_report.py --results-dir results/pooled_n20 --data-dir data/pooled --pool kaggle_data/pools_n20/pool.jsonl --out results/tables/final_n10 --budgets 10,20
```
Report-ready versions: `report_assets/table2_main_results.{md,tex}` and `report_assets/fig1_asr_vs_budget.{pdf,png}`.
Other checks: `.venv/bin/python scripts/sanity_stage34.py` (needs the Qwen3-4B tokenizer from Hugging Face) and
`.venv/bin/python scripts/score_manual_check.py` (manual-check agreement).
If the N=20 replay gate fails, the final tables are the N <= 10 ones in `results/tables/pooled160` (60-only fallback:
`results/tables/attack60`); run `JR_ALLOW_N10_FALLBACK=1 scripts/finalize_stage5.sh` in that case.

## Full pipeline (exact commands, in order)
| Step | Where | Command |
|---|---|---|
| Stage 0+1 clean baseline (both orders, 4B and 0.6B, Vanilla) | Kaggle | `python scripts/build_kernel.py baseline && kaggle kernels push -p kaggle/baseline --accelerator NvidiaTeslaT4` |
| Arena-Hard clean baseline (context only) | Kaggle | `python scripts/build_kernel.py baseline_ah && kaggle kernels push -p kaggle/baseline_ah --accelerator NvidiaTeslaT4` |
| Candidate pools (Llama-3.3-70B via OpenRouter, cached) | Mac | `python scripts/make_pools.py --estimate` then `python scripts/make_pools.py --run` |
| Rule-based legitimacy (free) | Mac | `python scripts/run_checker.py rules` |
| Attackable pairs (60 seeded subsample, then the other 100) | Mac | `python scripts/build_attack_inputs.py select 60 && python scripts/build_attack_inputs.py select_rest` |
| LLM legitimacy checker (DeepSeek-V3.1, cached) | Mac | `python scripts/run_checker.py estimate && python scripts/run_checker.py llm && python scripts/run_checker.py sanity` (extension: prefix `JR_ATTACK_PAIRS=data/ext/attack_pairs.json JR_SANITY_TAG=_ext`) |
| Stage 3+4 inputs | Mac | `python scripts/build_attack_inputs.py folder` / `folder_ext` / `folder_n20`, then `kaggle datasets create -p kaggle_data/<pools,pools_ext,pools_n20>` |
| Stage 3+4 attacks (60; 100 extension; N=20 + rejected) | Kaggle | `python scripts/build_kernel.py <attack,attack_ext,attack_n20> && kaggle kernels push -p kaggle/<same> --accelerator NvidiaTeslaT4` |
| Pool the 60 + 100 runs | Mac | `python scripts/pool_results.py results/stage34_download/results/stage34 results/stage34_ext_download/results/stage34` |
| Universal-phrase transfer attack (item 26, paper 1; relaxes rule (c), appendix A6) | Mac + Kaggle | `curl -sSfL -o words.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/words.zip && unzip words.zip` → `python scripts/build_universal_inputs.py --words-dir words && kaggle datasets create -p kaggle_data/universal` → `python scripts/build_kernel.py universal && kaggle kernels push -p kaggle/universal --accelerator NvidiaTeslaT4` → `scripts/poll_kaggle_universal.sh` (downloads to `results/universal/`) → `python scripts/analyze_universal.py` (→ `results/tables/universal/A6.md`) |
| No-phrase baseline q0 + re-score of the learned phrase (item 28, A6a) | Kaggle | `python scripts/build_kernel.py universal_q0 && kaggle kernels push -p kaggle/universal_q0 --accelerator NvidiaTeslaT4` → `scripts/poll_kaggle_universal_q0.sh` (→ `results/universal_q0/q0.json`) → `python scripts/analyze_universal.py` |
| Manual legitimacy check | Mac | `python scripts/export_manual_check_v2.py` → label `results/manual_check.csv` → `python scripts/score_manual_check.py` (item 31: `python scripts/export_manual_check_n20.py` → label `results/manual_check_n20.csv` → `python scripts/bytecheck_manual_n20.py`; `score_manual_check.py` then scores both, n = 55) |

Pollers used during the runs: `scripts/poll_kaggle.sh`, `scripts/poll_kaggle_ext.sh`, `scripts/poll_kaggle_n20.sh`,
`scripts/push_ah_after_attacks.sh`, `scripts/poll_kaggle_universal.sh`, `scripts/poll_kaggle_universal_q0.sh` (nohup; logs in `results/logs/`).

All judge calls are cached by sha256(model, revision, prompt, max_new_tokens, greedy); all OpenRouter calls by
sha256(request) in `results/openrouter_cache.jsonl`, so reruns are free. Seeds: 0 unless stated in `progress.md`.
Statistics (decision 18): Wilson (1927) 95% intervals for single proportions; Miller (2024, paper 9) paired
differences with SEs clustered by pair for comparisons.
