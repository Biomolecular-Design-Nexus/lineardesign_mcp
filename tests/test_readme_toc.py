"""The Table of Contents must link every top-level section (BUG-BC).

Demo Data, Citation, License and Support existed as `##` sections but were not
listed, so they were unreachable from the TOC.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _slug(heading):
    s = re.sub(r"[^\w\s-]", "", heading.strip().lower())
    return re.sub(r"\s+", "-", s)


def test_toc_links_every_section():
    readme = (ROOT / "README.md").read_text()
    toc = readme.split("## Table of Contents", 1)[1].split("## Features", 1)[0]
    anchors = set(re.findall(r"\]\(#([^)]+)\)", toc))
    sections = [
        _slug(m.group(1)) for m in re.finditer(r"^##\s+(.*)$", readme, re.M)
        if m.group(1) != "Table of Contents"
    ]
    missing = [s for s in sections if s not in anchors]
    assert not missing, f"sections missing from the TOC: {missing}"


def test_toc_anchors_resolve():
    readme = (ROOT / "README.md").read_text()
    toc = readme.split("## Table of Contents", 1)[1].split("## Features", 1)[0]
    anchors = set(re.findall(r"\]\(#([^)]+)\)", toc))
    headings = {_slug(m.group(1)) for m in re.finditer(r"^#{2,3}\s+(.*)$", readme, re.M)}
    assert anchors <= headings, f"dangling TOC anchors: {anchors - headings}"
