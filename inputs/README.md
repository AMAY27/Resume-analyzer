# Inputs

Drop your **resume** and **job description** here, then run the analyzer.

- The contents of this folder are gitignored (except this README and
  `.gitkeep`), so your personal documents never get committed.
- Supported resume formats: `.pdf`, `.docx`, `.txt`, `.md`.
- The JD can be a `.txt` file, or you can pass it inline with `--jd-text`.

## Suggested filenames

```
inputs/
├── resume.pdf      ← your resume (any of .pdf, .docx, .txt)
└── jd.txt          ← the job description as plain text
```

## Quick test

From the repo root:

```bash
./scripts/run.sh
# or explicitly
python -m cli.ats --resume inputs/resume.pdf --jd inputs/jd.txt
```

For multiple JDs (compare offers, iterate on rewrites), name them:

```
inputs/
├── resume_v1.pdf
├── resume_v2.pdf
├── jd_company_a.txt
└── jd_company_b.txt
```

Then:

```bash
python -m cli.ats --resume inputs/resume_v2.pdf --jd inputs/jd_company_b.txt
```
