# scripts/shared_rules.py
"""Shared rule constants and utilities for PDF and Word pipelines."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


# ---------------------------------------------------------------------------
# Text target rules (exact string matches)
# ---------------------------------------------------------------------------
TEXT_TARGET_RULES: list[tuple[str, str, str]] = [
    ("http：", "文字/标点", "URL存在全角冒号，可能导致链接失效。建议改为半角http://或https://。"),
    ("https：", "文字/标点", "URL存在全角冒号，可能导致链接失效。建议改为半角https://。"),
    ("0. 001", "文字/标点", "数值0.001中存在多余空格。建议改为0.001。"),
    ("，。", "文字/标点", "连续出现逗号和句号。建议删除多余标点。"),
    ("。。", "文字/标点", "连续出现两个句号。建议删除多余标点。"),
    ("..", "文字/标点", "连续出现两个英文句点。建议核查DOI、URL或参考文献标点。"),
    ("、、", "文字/标点", "连续出现两个顿号。建议删除多余顿号。"),
    ("本研仍", "文字/标点", "本研疑为本研究。建议补全。"),
    ("波段性", "文字/标点", "波段性在趋势描述中疑为波动性。建议核改。"),
    ("与和", "文字/标点", "与和连用不当。建议删除多余连接词。"),
    ("摘 要", "文字/标点", "摘要中间有多余空格，应改为摘要。"),
]


# ---------------------------------------------------------------------------
# Regex-based text rules
# ---------------------------------------------------------------------------
REGEX_RULES: list[tuple[str, str, str]] = [
    (r"[pP]\s*<\s*0\.\s+0[15]", "公式/统计表达", "p值表达存在多余空格或断裂风险。建议统一为紧凑形式，并核查p是否斜体。"),
    (r"0\.\s+\d+", "文字/标点", "小数点后存在多余空格，建议删除空格。"),
    (r"图\s+\d+", "文字/标点", "图与编号之间存在多余空格，建议改为图1格式。"),
    (r"表\s+\d+", "文字/标点", "表与编号之间存在多余空格，建议改为表1格式。"),
    (r"et al\.[A-Z]", "文字/标点", "et al.后缺少空格，建议改为et al. Author。"),
]


# ---------------------------------------------------------------------------
# Subscript prefixes (variables that commonly take numeric subscripts)
# ---------------------------------------------------------------------------
SUBSCRIPT_PREFIXES: set[str] = set("ITRPXYZWVSDHCKMNpxyzwvsdhckmn")


# ---------------------------------------------------------------------------
# Stat symbol patterns for italic/upright checking
# ---------------------------------------------------------------------------
STAT_SYMBOL_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"[pP]\s*(?:[<=>≤≥])\s*(?:0?\.\d+|\d+)"), "p", "p值中的p"),
    (re.compile(r"[I]\d+"), "I", "Moran's I中的I"),
    (re.compile(r"[R]\d+|R²"), "R", "相关系数R"),
    (re.compile(r"[F]\s*\(|F\d+"), "F", "F统计量"),
    (re.compile(r"[tzq]\s*(?:=|<|>|≥|≤|\()"), "tzq", "统计符号"),
]


# ---------------------------------------------------------------------------
# Shared editorial review basis
# ---------------------------------------------------------------------------
COMMON_REVIEW_INSTRUCTIONS: list[str] = [
    "1. Read the full text above sentence by sentence.",
    "2. Check front matter: title, authors, abstract structure, keywords, CLC, DOI, funding.",
    "3. Check text and logic: repeated phrasing, dangling referents, conclusion/data mismatch, term consistency.",
    "4. Check spelling and grammar:",
    "   - Chinese homophones: 的/地/得, 在/再, 做/作, 象/像, 帐号/账号, 其它/其他.",
    "   - English typos and OCR artifacts.",
    "   - Grammar: subject-verb disagreement, missing articles, incorrect measure words, redundant words.",
    "5. Check tense consistency: results sections should use past tense; general facts may use present tense.",
    "6. Check template placeholders: scan for unfilled text such as 请输入标题, XXX, 待补充, TBD, placeholder, 图注待补.",
    "7. Check punctuation: no full-width colons in URLs, correct comma/period usage, consistent parentheses.",
    "8. Check numerals and units: consistent spacing, correct range connectors, unbroken statistical expressions.",
    "9. Check formulas and symbols: italic variables, upright operators/units, correct subscripts/superscripts.",
    "10. Check tables: empty cells, inconsistent decimal places, incorrect units, data-text consistency.",
    "11. Check headers/footers: consistent page numbers, wrong journal names, mixed full-width/half-width punctuation.",
    "12. Check references: GB/T 7714 format, volume/issue completeness, citation-reference consistency, bilingual refs.",
    "13. Check hyphenation and compound-word consistency: land use vs land-use vs landuse, email vs e-mail, etc.",
    "14. Check capitalization of technical terms: GIS vs Gis, NDVI vs Ndvi, RUSLE vs Rusle.",
    "15. Check abbreviations are defined on first use.",
    "16. Cross-check auto-detected findings above; confirm or dismiss each one.",
]


def review_instruction_lines(location_label: str) -> list[str]:
    return [
        *COMMON_REVIEW_INSTRUCTIONS,
        f"17. For every confirmed issue, produce a finding with: {location_label}, target text, category, severity, suggestion.",
    ]


# ---------------------------------------------------------------------------
# Finding dataclass
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Finding:
    file: str
    page: int
    target: str
    category: str
    suggestion: str
    severity: str = "medium"
    source: str = "rule"
    occurrence: int = 0
    fallback_rect: tuple[float, float, float, float] | None = None
    end_of_doc: bool = False


# ---------------------------------------------------------------------------
# Deduplication helper
# ---------------------------------------------------------------------------
def dedupe_findings(findings: list[Finding]) -> list[Finding]:
    seen: set[tuple[object, ...]] = set()
    unique: list[Finding] = []
    for item in findings:
        key = (item.file, item.page, item.target, item.category, item.occurrence, item.fallback_rect, item.source)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique
