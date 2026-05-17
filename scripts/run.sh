#!/usr/bin/env bash
# Convenience wrapper around the CLI.
#
# Usage:
#   ./scripts/run.sh                                  # uses inputs/resume.* + inputs/jd.txt
#   ./scripts/run.sh -r inputs/r.pdf -j inputs/jd.txt
#   ./scripts/run.sh --demo                           # runs on the bundled test fixtures
#   ./scripts/run.sh --json                           # machine-readable output
#
# Any unrecognized args are passed through to `python -m cli.ats`.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Activate the venv if it exists.
if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

RESUME=""
JD=""
EXTRA_ARGS=()
USE_DEMO=0

while [ $# -gt 0 ]; do
  case "$1" in
    --demo)
      USE_DEMO=1
      shift
      ;;
    -r|--resume)
      RESUME="$2"; shift 2
      ;;
    -j|--jd)
      JD="$2"; shift 2
      ;;
    *)
      EXTRA_ARGS+=("$1"); shift
      ;;
  esac
done

if [ "$USE_DEMO" = "1" ]; then
  RESUME="tests/fixtures/sample_resume.txt"
  JD="tests/fixtures/sample_jd.txt"
fi

# Auto-detect resume/JD if not provided.
if [ -z "$RESUME" ]; then
  for candidate in inputs/resume.pdf inputs/resume.docx inputs/resume.txt inputs/resume.md; do
    if [ -f "$candidate" ]; then RESUME="$candidate"; break; fi
  done
fi
if [ -z "$JD" ]; then
  if [ -f "inputs/jd.txt" ]; then JD="inputs/jd.txt"; fi
fi

if [ -z "$RESUME" ] || [ -z "$JD" ]; then
  echo "Error: could not find a resume or JD."
  echo
  echo "Drop your files into inputs/ as:"
  echo "  inputs/resume.pdf   (or .docx / .txt / .md)"
  echo "  inputs/jd.txt"
  echo
  echo "Or specify them explicitly:"
  echo "  ./scripts/run.sh -r path/to/resume.pdf -j path/to/jd.txt"
  echo
  echo "Or try the bundled demo:"
  echo "  ./scripts/run.sh --demo"
  exit 1
fi

echo "==> Resume: $RESUME"
echo "==> JD:     $JD"
echo

# Safe array expansion under `set -u` (macOS bash 3.2 doesn't allow plain
# ${arr[@]} when the array is empty).
python -m cli.ats --resume "$RESUME" --jd "$JD" ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"}
