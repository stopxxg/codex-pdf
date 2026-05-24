# Codex Code PDF Academic Proofreader

This package is the Codex-native Chinese science journal PDF proofreading workflow.
It currently keeps the implementation in project code only. A reusable Codex skill can be created later after the project stabilizes.

## Quick Start

1. Open Codex in this folder.
2. Put source PDFs or DOCX files in `~/Desktop/CCC/`.
3. Ask Codex to run the project scripts, or run the pipeline commands below.

PDF prepare:

```bash
python3 scripts/pdf_pipeline.py --file <path> --output ~/Desktop/CCC/AAAAA --mode prepare --same-name --render-dpi 200
```

PDF annotate:

```bash
python3 scripts/pdf_pipeline.py --file <path> --output ~/Desktop/CCC/AAAAA --mode annotate --same-name --findings-json <reviewed_findings.json>
```

Default behavior:

- Source folder: `~/Desktop/CCC/`
- Output folder: `~/Desktop/CCC/AAAAA/`
- Output filenames: unchanged
- Processing mode: up to 2 document workers when Codex agent parallelism is available
- Review mode: deep review with full-text sentence-by-sentence proofreading and visual checks

## Package Contents

- `AGENTS.md`: Codex project guidance
- `scripts/pdf_pipeline.py`: PDF prepare/annotate pipeline
- `scripts/word_pipeline.py`: secondary DOCX prepare/annotate pipeline
- `scripts/pdf_module/`: supporting modules
  - `pdf_text_converter.py`: dual-column PDF → Markdown with italic markup
  - `reference_checker.py`: GB/T 7714 reference format checker
  - `term_checker.py`: terminology consistency checker
  - `pdf_annotator.py`: PDF annotation writer
- `references/`: Chinese journal standards (`chinese-journal-standards.md`), visual checklist (`visual-checklist.md`), journal house style (`journal-house-style-shuibao.md`), and session lessons (`today-lessons.md`)
- `requirements.txt`: Python dependencies

## Quality Rules

- Full text must still be read page by page.
- Candidate scanning is only a helper.
- p values, superscripts/subscripts, and figure/table order must use font, coordinate, or rendered evidence.
- Abnormal PDFs must be skipped safely and logged without stopping the batch.
