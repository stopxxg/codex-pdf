# AGENTS.md

This file provides guidance to Codex (Codex.ai/code) when working with code in this repository.

Chinese science journal PDF proofreading workflow. PDF is the core focus; Word (.docx) support exists but is secondary and not under active development.

## Quick Start

- Preferred entrypoint: project scripts in `scripts/`
- Skill status: no project or global PDF proofreading skill is maintained yet; create one later after the project stabilizes
- Input folder: `~/Desktop/CCC/`
- Output folder: `~/Desktop/CCC/AAAAA/` (auto-created)
- Concurrency: 2 sub-agent workers process files in parallel batches
- Default filename policy: keep source filenames unchanged

## Development Commands

Run tests:
```bash
pytest
```

Run a single test file:
```bash
pytest tests/test_reference_checker.py -v
```

Run the PDF pipeline (prepare phase):
```bash
python3 scripts/pdf_pipeline.py --file <path> --output <dir> --mode prepare --same-name --render-dpi 200
```

Run the PDF pipeline (annotate phase):
```bash
python3 scripts/pdf_pipeline.py --file <path> --output <dir> --mode annotate --same-name --findings-json <path>
```

Run the Word pipeline (prepare phase):
```bash
python3 scripts/word_pipeline.py --file <path> --output <dir> --mode prepare --same-name
```

Run the Word pipeline (annotate phase):
```bash
python3 scripts/word_pipeline.py --file <path> --output <dir> --mode annotate --same-name --findings-json <path>
```

Run standalone checkers:
```bash
python3 scripts/pdf_module/reference_checker.py <pdf_path>
python3 scripts/pdf_module/term_checker.py <pdf_path>
```

Install dependencies:
```bash
pip install -r requirements.txt
```

## Architecture

### Dual Pipeline System

The codebase supports two document types with parallel but distinct pipelines:

- **PDF pipeline**: `scripts/pdf_pipeline.py` — uses PyMuPDF for character-level extraction, page rendering, and annotation.
- **Word pipeline**: `scripts/word_pipeline.py` — uses `python-docx` for OOXML parsing and native Word comment insertion.

Both pipelines share a two-phase execution model:
1. **Prepare**: extract text, run deterministic rule detectors, write `review_context.md` and candidate `findings.json`.
2. **Annotate**: read a reviewed findings JSON, validate it, and write annotations back into the document.

### Shared Rules

`scripts/shared_rules.py` houses constants used by both pipelines:
- `TEXT_TARGET_RULES` — exact-string matches (e.g., full-width colons in URLs, duplicated punctuation).
- `REGEX_RULES` — pattern-based matches (e.g., p-value spacing, figure numbering).
- `SUBSCRIPT_PREFIXES` — variable letters that commonly take numeric subscripts.
- `STAT_SYMBOL_PATTERNS` — regex patterns for italic/upright checks on statistical symbols.
- `Finding` dataclass and `dedupe_findings()` helper.

Modifying any of these constants affects both PDF and Word pipelines. Cross-pipeline consistency tests exist in `tests/test_cross_pipeline_consistency.py`.

### PDF Pipeline Deep Dive

**Text extraction** (`scripts/pdf_module/pdf_text_converter.py`, inlined in `pdf_pipeline.py`) reads PyMuPDF `get_text("rawdict")` character-by-character to:
- Detect italic, bold, superscript, and subscript from font flags and glyph metrics.
- Reorder dual-column layouts using block coordinates (left-column first, then right-column).
- Emit `fulltext.md` with inline markup: `<i>`, `<b>`, `<sub>`, `<sup>`.

**Rule detectors** (in `pdf_pipeline.py`) operate at three levels:
- Character-level: `detect_stat_symbol_style` (italic flags), `detect_script_style` (subscript position/size).
- Page-level: `detect_text_rules` (regex targets), `detect_caption_order` (coordinate-based ordering).
- Document-level: `detect_reference_sequence`, `detect_figure_table_citation_order`, `detect_latin_name_first_mention`, `detect_formula_annotation`, `detect_numeral_style`.

**Anti-hallucination validation** (`validate_reviewed_findings`) runs before annotation and enforces:
- `_visual_review` metadata must be present (pages checked, dismissed findings).
- Visual-category findings (`stat-symbol`, `subscript`, `formula`, `figure`, `table`, `font-style`, `script`) must include `visual_confirmed` fields.
- Reasonability checks: empty targets, out-of-bounds pages, duplicate targets, gibberish detection, burst anomalies, severity inflation.

**Annotation** uses PyMuPDF `page.add_rect_annot()` with red rectangles. Missed findings are collected on a new summary page at the end of the document.

### Word Pipeline Deep Dive

**Text extraction** (`scripts/word_module/word_text_converter.py`) walks OOXML paragraph/run trees to:
- Detect italic, bold, subscript, and superscript from `w:rPr` properties (not `python-docx` high-level API, to avoid mutation).
- Emit `fulltext.md` with the same markup tags as the PDF pipeline (`<i>`, `<sub>`, `<sup>`), so downstream review logic is pipeline-agnostic.

**Rule detectors** (`scripts/word_module/word_rule_detectors.py`) mirror the PDF detectors but read OOXML instead of PDF font data.

**Annotation** (`scripts/word_module/word_annotator.py`) manipulates raw OOXML to insert `w:comment` elements because `python-docx` has no native comment support. The `scripts/_docx_custom/` package contains additional OOXML helpers (`office/pack.py`, `office/unpack.py`, etc.) for advanced document manipulation.

### Master-Worker Orchestration

When running a default batch from Codex:
1. Scans `~/Desktop/CCC/` for `.pdf` and `.docx` files.
2. Dispatches up to 2 concurrent sub-agent workers (one per document).
3. Each worker runs the full prepare → review → annotate → report cycle for a single file.
4. The master compiles a summary table when all workers finish.

The worker prompt is self-contained and includes the full editorial review checklist, visual inspection requirements, and cross-check procedures.

### Model and Quality Policy

- Use the strongest available model for full-text proofreading.
- Text models handle language standards and logic checks; vision (VL) models handle layout, formula, and figure/table visual review.
- Reserve stronger models for borderline judgments, escalation passes, or final spot checks.
- Do not downgrade the final full-text proofreading pass to a lightweight model.

## Accuracy Rules

### PDF-specific
- For `p<0.05`, use font and character-level evidence. Do not judge upright/italic from plain extracted text alone.
- For superscripts and subscripts, inspect character size and baseline position. Do not mark a correct visual subscript wrong because extraction flattened it.
- For figure and table order, use rendered pages or coordinate checks, not object extraction order.
- If uncertain, annotate conservatively with "建议核查".

### Word-specific (secondary, not under active development)
- For `p<0.05`, rely on OOXML italic markup (`<i>`) from `fulltext.md`.
- For superscripts and subscripts, rely on OOXML `<sub>` / `<sup>` markup.
- Chart and table layout checks are deferred to the PDF stage; flag only textual issues in Word.

## Annotation Discipline

- Mark only evidence-backed problems. For uncertain items, use `建议核查` and explain why.
- If a suspected issue is caused only by text extraction but visual rendering is correct, do not annotate it.
- Do not flag full-width/half-width punctuation mixing as an error — this is explicitly exempted.
- Prefer precise local comments over broad global comments.
- Never change original PDF content; only add annotations to copies.

## References

- @references/chinese-journal-standards.md
- @references/today-lessons.md
- @references/visual-checklist.md
- @references/journal-house-style-shuibao.md
