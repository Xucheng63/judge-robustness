#!/bin/bash
# Download and unpack the gitignored analysis inputs (verification D1): data/ (pairs, pools, attack pairs; not
# pool_raw.jsonl), kaggle_data/ (Kaggle input datasets) and results/*_download/ (raw Kaggle kernel outputs and logs),
# shipped as the release asset judge-robustness-inputs.tar.gz of the submission tag. Three ways, tried in this order:
#   1. public repo, no login:   plain HTTPS download of the release asset (curl)
#   2. private repo:            `gh release download` (needs `gh auth login` as a collaborator)
#   3. local copy:              scripts/fetch_inputs.sh /path/to/judge-robustness-inputs.tar.gz
# The archive is checked against inputs.sha256 (committed) before anything is unpacked. No API keys involved.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
TAG="${JR_INPUTS_TAG:-v1.0.2-submission}"; REPO="${JR_REPO:-Xucheng63/judge-robustness}"
F=judge-robustness-inputs.tar.gz
URL="https://github.com/$REPO/releases/download/$TAG/$F"
rm -f "$F"
if [ $# -ge 1 ]; then
  cp "$1" "$F" || { echo "ERROR: cannot copy $1" >&2; exit 1; }
  echo "using local archive $1"
elif curl -fsSL --retry 2 -o "$F" "$URL" 2>/dev/null; then
  echo "downloaded $URL (public, no login)"
else
  rm -f "$F"
  echo "plain HTTPS download failed (repo private, or no network): $URL" >&2
  if command -v gh >/dev/null 2>&1 && gh release download "$TAG" --repo "$REPO" --pattern "$F" --clobber 2>/dev/null; then
    echo "downloaded with gh release download ($REPO, $TAG)"
  else
    rm -f "$F"
    cat >&2 <<MSG
ERROR: could not download the input archive $F.
  - Public repo: check the URL above and your network.
  - Private repo: install the GitHub CLI, run 'gh auth login' with an account that has access to $REPO, and retry.
  - Or get the archive from the authors and run: scripts/fetch_inputs.sh /path/to/$F
Nothing was unpacked.
MSG
    exit 1
  fi
fi
if ! shasum -a 256 -c inputs.sha256; then
  echo "ERROR: checksum mismatch for $F (expected the SHA-256 in inputs.sha256); nothing was unpacked." >&2
  rm -f "$F"; exit 1
fi
tar xzf "$F" && rm -f "$F" && echo "inputs unpacked: data/ kaggle_data/ results/*_download/ (checksum OK)"
