from generation.render import render_accordion_html, split_sections

SAMPLE = """\
# My Project

A short intro paragraph before any section.

## Overview

This project does things.

## Usage

Run it like:

```bash
## not a heading inside a fence
make run
```
"""


def test_split_drops_title_keeps_intro_and_sections():
    intro, sections = split_sections(SAMPLE)
    assert "short intro paragraph" in intro
    assert "# My Project" not in intro  # h1 title dropped
    titles = [t for t, _ in sections]
    assert titles == ["Overview", "Usage"]


def test_fence_aware_split():
    _, sections = split_sections(SAMPLE)
    usage_body = dict(sections)["Usage"]
    # The "## not a heading" line is inside a code fence, so it stays in Usage.
    assert "not a heading inside a fence" in usage_body


def test_accordion_html_structure():
    html = render_accordion_html(SAMPLE)
    assert html.count("<details") == 2
    assert "<summary>Overview</summary>" in html
    assert '<div class="doc-intro">' in html
    # First section open by default for the showcase.
    assert html.index("<details open>") < html.index("<summary>Overview")


def test_no_sections_degrades_to_single_block():
    html = render_accordion_html("Just a paragraph, no headings.")
    assert "<details" not in html
    assert "doc-intro" in html


def test_summary_is_escaped():
    html = render_accordion_html("## A <b> & C\n\nbody")
    assert "<summary>A &lt;b&gt; &amp; C</summary>" in html


def test_raw_html_in_body_is_escaped_not_executed():
    # Injected HTML (e.g. via prompt injection in a repo) must not pass through,
    # since the frontend renders this with innerHTML.
    html = render_accordion_html(
        "## S\n\n<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>"
    )
    assert "<script>" not in html
    assert "<img" not in html  # escaped to &lt;img, so it cannot execute


def test_tables_render():
    html = render_accordion_html("## T\n\n| a | b |\n|---|---|\n| 1 | 2 |")
    assert "<table>" in html
