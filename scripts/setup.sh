#!/usr/bin/env bash
# One-shot local setup for the Resume Analyzer.
#
# What it does:
#   1. Creates a Python virtual environment in .venv/
#   2. Installs all dependencies from requirements.txt
#   3. Downloads the small spaCy English model (improves entity NER quality)
#
# Re-running is safe — pip and spacy both no-op on already-installed packages.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

PYTHON="${PYTHON:-python3}"
VENV_DIR=".venv"

echo "==> Setup: Resume Analyzer (Phase 1)"
echo "    Repo: $REPO_ROOT"
echo "    Python: $($PYTHON --version)"

if [ ! -d "$VENV_DIR" ]; then
  echo "==> Creating virtualenv at $VENV_DIR"
  "$PYTHON" -m venv "$VENV_DIR"
else
  echo "==> Virtualenv already exists at $VENV_DIR (reusing)"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "==> Upgrading pip"
pip install --quiet --upgrade pip

echo "==> Installing requirements (this may take a minute)"
pip install --quiet -r requirements.txt

echo "==> Downloading spaCy en_core_web_sm (optional but recommended)"
python -m spacy download en_core_web_sm || \
  echo "    (spaCy model download failed — the analyzer still works, NER falls back to regex)"

echo
echo "==> Done."
echo "    Activate the venv with:  source .venv/bin/activate"
echo "    Run a quick demo with:   ./scripts/run.sh --demo"
echo "    Run on your inputs:      ./scripts/run.sh"
