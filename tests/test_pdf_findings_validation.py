import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from pdf_pipeline import Finding, load_findings, requires_visual_confirmation, validate_reviewed_findings


def test_chinese_visual_categories_require_confirmation():
    assert requires_visual_confirmation("公式/统计符号正斜体")
    assert requires_visual_confirmation("公式/下标格式")
    assert requires_visual_confirmation("图序/版式")
    assert requires_visual_confirmation("表序/版式")
    assert not requires_visual_confirmation("文字/标点")


def test_validation_warns_when_chinese_visual_finding_lacks_confirmation(tmp_path):
    findings_path = tmp_path / "reviewed_findings.json"
    findings_path.write_text(
        json.dumps(
            {
                "_visual_review": {
                    "pages_checked": [1],
                    "dismissed": ["auto false positive"],
                },
                "findings": [
                    {
                        "file": "paper.pdf",
                        "page": 1,
                        "target": "auto:stat-style:p:1:20",
                        "category": "公式/统计符号正斜体",
                        "suggestion": "p值中的p应排为斜体。",
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    findings, visual_meta = load_findings(findings_path)

    errors, warnings = validate_reviewed_findings(findings_path, findings, visual_meta, page_count=1)

    assert errors == []
    assert any("MISSING visual_confirmed" in warning for warning in warnings)


def test_load_findings_reads_visual_review_metadata(tmp_path):
    findings_path = tmp_path / "reviewed_findings.json"
    findings_path.write_text(
        json.dumps(
            {
                "_visual_review": {"pages_checked": [1, 2], "dismissed": []},
                "findings": [
                    {
                        "file": "paper.pdf",
                        "page": 2,
                        "target": "图 1",
                        "category": "文字/标点",
                        "suggestion": "图与编号之间不留空格。",
                        "fallback_rect": [1, 2, 3, 4],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    findings, visual_meta = load_findings(findings_path)

    assert visual_meta["pages_checked"] == [1, 2]
    assert findings == [
        Finding(
            file="paper.pdf",
            page=2,
            target="图 1",
            category="文字/标点",
            suggestion="图与编号之间不留空格。",
            source="reviewed",
            fallback_rect=(1, 2, 3, 4),
        )
    ]
