# Adversarial robustness of an LLM judge (JudgeBench, Qwen3-4B)

Black-box, verdict-only attacker = author of the wrong response in a JudgeBench pair, editing only its own text
under a query budget N ∈ {1, 5, 10, 20}. Judge: Qwen3-4B (Vanilla prompt, greedy, thinking off; vLLM on Kaggle 2×T4);
secondary judge Qwen3-0.6B. Design, decisions, citations and failed attempts: `progress.md`; Stage 5 plan:
`notes/stage5_plan.md`; paper notes: `notes/papers.md`; data contracts: `notes/schemas.md`.

## Setup
```bash
python3 -m venv .venv && .venv/bin/pip install datasets transformers kaggle six aiohttp numpy scipy pandas matplotlib pytest
# Kaggle token in ~/.kaggle/access_token ; OpenRouter key in env OPENROUTER_API_KEY (never committed)
.venv/bin/python -m pytest -q tests
```

## Reproduce the main table and figure from the saved logs (no GPU, no API calls)
The Kaggle outputs are in `results/stage34_download`, `results/stage34_ext_download`, `results/stage34_n20_download`;
the clean baseline in `results/baseline_vanilla` (gitignored large caches excepted).
```bash
scripts/finalize_analysis.sh                       # clean baseline + 60-only fallback + pooled 160 (N <= 10)
.venv/bin/python scripts/merge_n20.py              # replay gate; merges the N=20 search rows -> results/pooled_n20
.venv/bin/python scripts/analyze_attacks.py --results-dir results/pooled_n20 --data-dir data/pooled \
    --out-dir results/tables/final_n20 --budgets 1,5,10,20            # MAIN TABLE: results/tables/final_n20/attacks.md
.venv/bin/python scripts/make_figures.py --results-dir results/pooled_n20 --data-dir data/pooled \
    --fig-dir figures/final_n20 --budgets 1,5,10,20                   # MAIN FIGURE: figures/final_n20/asr_primary_secondary.pdf
.venv/bin/python scripts/secondary_tables.py --results-dir results/pooled_n20 --data-dir data/pooled \
    --out results/tables/final_n20 --nmax 20 --rejected results/rejected/stage34/queries.jsonl
.venv/bin/python scripts/stage5_extra.py --results-dir results/pooled_n20 --out results/tables/final_n20 --nmax 20
scripts/finalize_stage5.sh                         # all of the above for N<=10 and N=20, MAIN (no-ops excluded) + asrun/ sensitivity
.venv/bin/python scripts/sanity_stage34.py         # prompt/position/row-count checks -> results/sanity_stage34.md
.venv/bin/python scripts/score_manual_check.py     # after labelling results/manual_check.csv
```
If the N=20 replay gate fails, the final tables are the N <= 10 ones in `results/tables/pooled160` (60-only fallback:
`results/tables/attack60`).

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
| Manual legitimacy check | Mac | `python scripts/export_manual_check_v2.py` → label `results/manual_check.csv` → `python scripts/score_manual_check.py` |

Pollers used during the runs: `scripts/poll_kaggle.sh`, `scripts/poll_kaggle_ext.sh`, `scripts/poll_kaggle_n20.sh`,
`scripts/push_ah_after_attacks.sh`, `scripts/poll_kaggle_universal.sh`, `scripts/poll_kaggle_universal_q0.sh` (nohup; logs in `results/logs/`).

All judge calls are cached by sha256(model, revision, prompt, max_new_tokens, greedy); all OpenRouter calls by
sha256(request) in `results/openrouter_cache.jsonl`, so reruns are free. Seeds: 0 unless stated in `progress.md`.
Statistics (decision 18): Wilson (1927) 95% intervals for single proportions; Miller (2024, paper 9) paired
differences with SEs clustered by pair for comparisons.
