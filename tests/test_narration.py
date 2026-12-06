from pathlib import Path

from audiobook.narration import clean_heading, parse, strip_inline

BOOK = """\
Front matter before any heading.

# 1. Getting Started

Read **this** first, then [the docs](https://example.com).

```python
print("never spoken")
```

| col | col |
|-----|-----|
| skip | me |

- First item
- Second item

## 1.2 Details

Risk $500 at 10:00 ET.

# Chapter 2: Risk

Fixed risk.
"""


def test_strip_inline():
    assert strip_inline("**bold** and *it* and `code` ![pic](a.png)") == "bold and it and code"
    assert strip_inline("[link text](https://x.y)") == "link text"
    assert strip_inline("***both***") == "both"


def test_clean_heading_drops_section_numbers():
    assert clean_heading("3.2 Sizing") == "Sizing"
    assert clean_heading("Chapter 2: Risk") == "Risk"
    assert clean_heading("10) Review") == "Review"
    assert clean_heading("2026 Plan") == "Plan"  # known limitation, see docs/DECISIONS.md


def test_parse_chapters_and_items():
    chapters = parse(BOOK, split_level=1)
    assert [c.title for c in chapters] == ["Opening", "Getting Started", "Risk"]
    assert [c.slug for c in chapters] == ["01-opening", "02-getting-started", "03-risk"]

    texts = [i.text for i in chapters[1].items]
    assert texts[0] == "Getting Started."
    assert "Read this first, then the docs." in texts
    assert "First item." in texts and "Second item." in texts
    assert "Details." in texts  # level-2 heading stays inside the chapter
    assert "Risk 500 dollars at 10 o'clock Eastern." in texts
    joined = " ".join(texts)
    assert "never spoken" not in joined and "skip" not in joined


def test_split_level_two_makes_more_chapters():
    titles = [c.title for c in parse(BOOK, split_level=2)]
    assert titles == ["Opening", "Getting Started", "Details", "Risk"]


def test_sample_manuscript_parses():
    chapters = parse(Path("examples/sample.md").read_text(encoding="utf-8"))
    assert len(chapters) == 3
    assert all(c.items for c in chapters)
