"""Entry for the Arena-Hard Stage 0+1 kernel (Xucheng 2026-12-09: Arena-Hard Stage 1 for 4B and 0.6B on vLLM).
Runs in parallel with baseline v2 (Vanilla main + HF agreement check), so the Vanilla hedge and HF check are skipped here."""
import os

os.environ["JR_MAIN_PROMPT"] = "arena_hard"
os.environ["JR_SKIP_HEDGE"] = "1"
os.environ["JR_SKIP_HFMATCH"] = "1"


def main():
    import baseline_kernel
    baseline_kernel.MAIN_PROMPT = "arena_hard"
    baseline_kernel.main()
