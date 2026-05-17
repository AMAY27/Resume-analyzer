# Resume Analyzer

A classical-algorithm ATS that scores a resume against a job description the
same way Taleo, Workday, iCIMS, and Greenhouse do — so you can see exactly
what an ATS sees before you submit.

## What it does

1. Parses your resume (`.pdf`, `.docx`, `.txt`) preserving layout signals.
2. Segments it into canonical sections (Summary / Experience / Education /
   Skills / Projects / Certifications).
3. Extracts skills, job titles, date ranges, degree level, and contact info.
4. Parses the JD into required vs preferred buckets and detects knockouts
   (work auth, security clearance, onsite).
5. Scores the resume on five components with explainable weights:

   | Component   | Weight | What it measures                                |
   | ----------- | -----: | ----------------------------------------------- |
   | Skill match |  45%   | weighted required (70%) + preferred (30%) hits  |
   | TF-IDF      |  20%   | bigram cosine similarity with anti-stuffing     |
   | Title       |  15%   | exact + fuzzy + seniority delta                 |
   | Experience  |  10%   | total years vs JD years required                |
   | Education   |  10%   | degree level vs JD requirement                  |

6. Generates actionable suggestions: missing required/preferred skills,
   title gap, formatting warnings (tables/multi-column/non-standard
   headers), and weak-bullet rewrites.

---

## Try It Locally (5 steps)

### Prerequisites

- **Python 3.9 or newer** (3.10+ recommended). Check with `python3 --version`.
  - On macOS, install a newer version via Homebrew: `brew install python@3.11`,
    then run setup with `PYTHON=python3.11 ./scripts/setup.sh`.
- **git** (for cloning).
- **macOS or Linux.** Windows users: run the bash scripts under WSL, or
  invoke `python -m cli.ats ...` directly from PowerShell after manually
  setting up the venv.

### 1. Clone and enter the repo

```bash
git clone https://github.com/AMAY27/Resume-analyzer.git
cd Resume-analyzer
```

### 2. Run the setup script

```bash
./scripts/setup.sh
```

This creates a virtualenv in `.venv/`, installs all dependencies, and
downloads the small spaCy English model. Safe to re-run.

If you prefer to do it manually:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm   # optional, improves NER
```

### 3. Verify the install with the bundled demo

```bash
./scripts/run.sh --demo
```

This runs the analyzer against `tests/fixtures/sample_resume.txt` +
`tests/fixtures/sample_jd.txt` and should print a score around **73/100**
with a full breakdown. If you see this, everything is wired up correctly.

### 4. Drop your real resume + JD into `inputs/`

```
inputs/
├── resume.pdf      ← your resume (.pdf, .docx, .txt, or .md)
└── jd.txt          ← the job description as plain text
```

The `inputs/` folder is gitignored, so your personal documents never get
committed.

### 5. Run the analyzer on your real files

```bash
./scripts/run.sh
```

The script auto-detects `inputs/resume.{pdf,docx,txt,md}` and
`inputs/jd.txt`. To override, pass `-r` and `-j`:

```bash
./scripts/run.sh -r path/to/my_resume.pdf -j path/to/some_jd.txt
```

You'll get a rendered report with the final score, per-component breakdown,
matched/missing skills, detected entities, and actionable suggestions.

For machine-readable output (useful for diffing two runs):

```bash
./scripts/run.sh --json > report.json
```

---

## Troubleshooting

Real issues we hit during setup, with fixes.

**`./scripts/setup.sh: .venv/bin/activate: No such file or directory`**

Your `.venv/` directory exists but is corrupted or partial (often because
it was created by a different user or a previous failed install).

```bash
rm -rf .venv && ./scripts/setup.sh
```

If `rm` fails with a permission error (files owned by another user):

```bash
sudo rm -rf .venv && ./scripts/setup.sh
```

The setup script now also detects this case automatically on re-run.

**`Python 3.9+ required, found 3.x`**

Install a newer Python and tell the setup script where it is:

```bash
brew install python@3.11                    # macOS
sudo apt install python3.11 python3.11-venv # Debian/Ubuntu
PYTHON=python3.11 ./scripts/setup.sh
```

**`ModuleNotFoundError: No module named 'pdfplumber'` (or similar)**

You're running outside the virtualenv. Either:

```bash
source .venv/bin/activate
python -m cli.ats --resume ... --jd ...
```

…or just use `./scripts/run.sh`, which activates the venv for you.

**`./scripts/run.sh: EXTRA_ARGS[@]: unbound variable`**

You're on an older bash (typically macOS's bash 3.2) and have an outdated
copy of `run.sh`. Pull the latest:

```bash
git pull
```

The current script uses a parameter-expansion form that's safe under
`set -u` with empty arrays.

**`Error: spaCy model download failed`**

Non-fatal. The analyzer still works — entity extraction falls back to
regex-only mode. To install the model later:

```bash
source .venv/bin/activate
python -m spacy download en_core_web_sm
```

**Numpy / SciPy install hangs or fails to build on macOS**

You're missing Xcode Command Line Tools (needed for native compilation
when no prebuilt wheel matches your Python).

```bash
xcode-select --install
```

Then re-run `./scripts/setup.sh`.

**The score on my real resume looks low (under 50/100)**

Check the `Skills Gap` table in the report — most low scores come from
the skill_match component (45% of the total). The fix is usually one of:

1. Add JD-required skills to your Skills section *if you have them*.
2. Make sure your resume sections use canonical names (`Skills`,
   `Experience`, `Education`) — non-standard headings get bucketed as
   "unknown" and their content doesn't count toward category scores.
3. If you're a strong fit but score low, your resume's TF-IDF cosine with
   the JD is probably under 0.15. Mirror more of the JD's actual phrasing
   in your summary and bullets (not just listing the skills, but using
   them in context).

---

## CLI reference

```bash
python -m cli.ats --resume <path>        --jd <path>            # file inputs
python -m cli.ats --resume <path>        --jd-text "<string>"   # inline JD
python -m cli.ats --resume <path>        --jd <path> --json     # JSON output
python -m cli.ats --resume <path>        --jd <path> --enforce-knockouts
```

`--enforce-knockouts` zeroes the final score when the JD has a knockout
criterion (work auth, security clearance, onsite) that the resume doesn't
satisfy — closer to how real ATS actually behave, but off by default so
you can see *why* you'd be rejected, not just *that* you would be.

## Library use

```python
from analyzer.pipeline import analyze

report = analyze("inputs/resume.pdf", open("inputs/jd.txt").read())
print(report.final_score)
print(report.breakdown["component_scores"])
for s in report.suggestions:
    print(f"[{s.severity}] {s.message}")
```

## Project structure

```
analyzer/
├── parsers/        # PDF, DOCX, text normalizer
├── segmenter/      # canonical-section classifier
├── extractor/      # skills, entities, dates, contact
├── jd_analyzer/    # JD parsing + knockout detection
├── scorer/         # 5 sub-scorers + weighted aggregator
├── suggester/      # gap finder, formatting warnings, bullet rewrites
├── data/           # skills taxonomy, headings dictionary, titles
└── pipeline.py     # end-to-end orchestrator
cli/ats.py          # CLI entry point
scripts/            # setup.sh + run.sh
inputs/             # your resume + JD go here (gitignored)
tests/              # 39 tests covering each module + end-to-end
```

## Testing

```bash
source .venv/bin/activate
pytest tests/ -v
```

## Roadmap

- **Phase 1 (this branch):** Core analyzer + CLI ✓
- **Phase 2:** Flask API + React/TypeScript frontend
- **Phase 3:** Suggestion polish (rewrite-with-LLM optional)
- **Phase 4:** LinkedIn JD ingestion, cover letter generator
