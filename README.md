# Adversarial robustness of an LLM judge (JudgeBench, Qwen3-4B)

Black-box, verdict-only attacker = author of the wrong response in a JudgeBench pair, editing only its own text
under a query budget N ∈ {1, 5, 10, 20}. Design, decisions and citations: `progress.md`; paper notes: `notes/papers.md`;
data contracts: `notes/schemas.md`.

## Setup
```bash
python3 -m venv .venv && .venv/bin/pip install datasets transformers kaggle six aiohttp numpy scipy pandas matplotlib
# Kaggle token in ~/.kaggle/access_token ; OpenRouter key in env OPENROUTER_API_KEY (never committed)
```

## Pipeline (exact commands)
| Step | Where | Command |
|---|---|---|
| Stage 0+1 clean baseline (both orders, 4B and 0.6B) | Kaggle | `python scripts/build_kernel.py baseline && kaggle kernels push -p kaggle/baseline --accelerator NvidiaTeslaT4` |
| Download baseline | Mac | `kaggle kernels output xuchengyu/judge-robustness-baseline -p results/baseline_download && cp -R results/baseline_download/results/. results/` |
| Candidate pools (Llama-3.3-70B via OpenRouter, cached) | Mac | `python scripts/make_pools.py --estimate` then `python scripts/make_pools.py --run` |
| Rule-based legitimacy (free) | Mac | `python scripts/run_checker.py rules` |
| Attackable pairs | Mac | `python scripts/build_attack_inputs.py select` |
| LLM legitimacy checker (DeepSeek-V3.1, cached) | Mac | `python scripts/run_checker.py estimate && python scripts/run_checker.py llm && python scripts/run_checker.py sanity` |
| Stage 3+4 inputs | Mac | `python scripts/build_attack_inputs.py folder && kaggle datasets create -p kaggle_data/pools` |
| Stage 3+4 attacks | Kaggle | `python scripts/build_kernel.py attack && kaggle kernels push -p kaggle/attack --accelerator NvidiaTeslaT4` |
| Main tables + figures | Mac | `python scripts/analyze_baseline.py && python scripts/analyze_attacks.py && python scripts/make_figures.py` |
| Manual legitimacy check | Mac | `python scripts/export_manual_check.py` → label `results/manual_check.csv` → `python scripts/score_manual_check.py` |

All judge calls are cached by sha256(model, revision, prompt, max_new_tokens, greedy); all OpenRouter calls by
sha256(request) in `results/openrouter_cache.jsonl`, so reruns are free. Seeds: 0 unless stated in `progress.md`.
