"""Turn generated markdown into collapsible HTML sections.

Top-level (## ) sections become <details> accordions; anything before the first
section is kept as an intro block. Works for any repo's markdown, and emits
markup only, leaving the styling to the frontend CSS.
"""

from markdown_it import MarkdownIt

# html=False so any raw HTML the model emits is escaped, not run, when the
# frontend drops it into innerHTML. Tables are on since the prompt may use them.
# markdown-it already blocks javascript:/vbscript:/data: links by default.
_MD = MarkdownIt("commonmark", {"html": False}).enable("table")


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def split_sections(md_text: str) -> tuple[str, list[tuple[str, str]]]:
    """Split markdown into (intro, [(title, body), ...]) on ``## `` boundaries.

    The leading ``# `` document title is dropped (the UI shows the repo name
    separately). Any other text before the first ``## `` is returned as intro.
    Fenced code blocks are respected so ``## `` inside a fence is not a boundary.
    """
    lines = md_text.splitlines(keepends=True)
    intro: list[str] = []
    sections: list[tuple[str, str]] = []
    current_title: str | None = None
    current_body: list[str] = []
    in_fence = False

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("```"):
            in_fence = not in_fence

        if not in_fence and stripped.startswith("## "):
            if current_title is not None:
                sections.append((current_title, "".join(current_body)))
            current_title = stripped.removeprefix("## ").strip()
            current_body = []
        elif not in_fence and stripped.startswith("# ") and current_title is None:
            # Drop the top-level document title.
            continue
        elif current_title is None:
            intro.append(line)
        else:
            current_body.append(line)

    if current_title is not None:
        sections.append((current_title, "".join(current_body)))

    return "".join(intro), sections


def render_accordion_html(markdown: str, *, open_first: bool = True) -> str:
    """Render markdown to an accordion HTML fragment (no embedded styles).

    If the markdown has no ``## `` sections it degrades to a single rendered
    block, so arbitrary repositories still produce sensible output.
    """
    intro, sections = split_sections(markdown)

    parts: list[str] = []
    if intro.strip():
        parts.append(f'<div class="doc-intro">{_MD.render(intro.strip())}</div>')

    for i, (title, body) in enumerate(sections):
        body_html = _MD.render(body.strip())
        open_attr = " open" if open_first and i == 0 else ""
        parts.append(
            f"<details{open_attr}>\n"
            f"  <summary>{_escape(title)}</summary>\n"
            f'  <div class="body">{body_html}</div>\n'
            f"</details>"
        )

    return "\n".join(parts)
