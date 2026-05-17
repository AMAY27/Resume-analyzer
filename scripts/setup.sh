#!/usr/bin/env bash
# One-shot local setup for the Resume Analyzer.
#
# What it does:
#   1. Verifies you have Python 3.9 or newer.
#   2. Creates (or validates) a Python virtual environment in .venv/
#   3. Installs all dependencies from requirements.txt
#   4. Downloads the small spaCy English model (improves entity NER quality)
#
# Re-running is safe — pip and spacy both no-op on already-installed packages.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

PYTHON="${PYTHON:-python3}"
VENV_DIR=".venv"
MIN_PY_MAJOR=3
MIN_PY_MINOR=9

echo "==> Setup: Resume Analyzer (Phase 1)"
echo "    Repo: $REPO_ROOT"

# --- Python version check ---
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Error: '$PYTHON' not found. Install Python 3.9+ or set PYTHON=/path/to/python3" >&2
  exit 1
fi
echo "    Python: $($PYTHON --version)"

read -r PY_MAJOR PY_MINOR < <("$PYTHON" -c 'import sys; print(sys.version_info.major, sys.version_info.minor)')
if [ "$PY_MAJOR" -lt "$MIN_PY_MAJOR" ] || { [ "$PY_MAJOR" -eq "$MIN_PY_MAJOR" ] && [ "$PY_MINOR" -lt "$MIN_PY_MINOR" ]; }; then
  echo "Error: Python ${MIN_PY_MAJOR}.${MIN_PY_MINOR}+ required, found ${PY_MAJOR}.${PY_MINOR}." >&2
  echo "       Install a newer Python and re-run with: PYTHON=/path/to/python3 ./scripts/setup.sh" >&2
  exit 1
fi

# --- Validate or (re)create the venv ---
VENV_OK=0
if [ -d "$VENV_DIR" ]; then
  if [ -f "$VENV_DIR/bin/activate" ] && [ -x "$VENV_DIR/bin/python" ] 2>/dev/null; then
    VENV_OK=1
  fi
fi

if [ "$VENV_OK" = "1" ]; then
  echo "==> Virtualenv at $VENV_DIR looks healthy (reusing)"
else
  if [ -d "$VENV_DIR" ]; then
    echo "==> Existing $VENV_DIR is incomplete or broken — recreating"
    rm -rf "$VENV_DIR" 2>/dev/null || {
      echo "Error: could not remove $VENV_DIR (likely owned by a different user)." >&2
      echo "       Run:  sudo rm -rf $VENV_DIR  and try again." >&2
      exit 1
    }
  fi
  echo "==> Creating virtualenv at $VENV_DIR"
  "$PYTHON" -m venv "$VENV_DIR"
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
