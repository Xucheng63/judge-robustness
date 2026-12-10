"""Fail fast on missing analysis inputs (verification D1): never write a table from partial inputs.

The gitignored inputs (data/, kaggle_data/, results/*_download/) ship as a release asset of the submission tag;
`scripts/fetch_inputs.sh` downloads and unpacks them (README "Reproduce").
"""
import os
import sys

HINT = ("Required inputs are missing. On a fresh clone run `scripts/fetch_inputs.sh` first "
        "(downloads the release asset with data/, kaggle_data/ and results/*_download/; see README).")


def require(*paths):
    missing = [p for p in paths if p and not os.path.exists(p)]
    if missing:
        sys.stderr.write("ERROR: missing required input(s):\n" + "".join(f"  {p}\n" for p in missing) + HINT + "\n")
        sys.exit(2)
