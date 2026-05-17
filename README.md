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
