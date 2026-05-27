"""Turn the UI's personalisation checkboxes into a target-reader description.

Lives outside the generation core because it's tied to the frontend's checkbox
values. The options illustrate a few personalisation axes; add or change them
freely.
"""

_PHRASES = {
    "beginner": "a beginner programmer who needs the basics explained and jargon avoided",
    "reading_difficulties": "a reader who finds dense text hard to follow and benefits from short sentences and a clear, simple structure",
    "language_unfamiliar": "a developer who is new to this project's programming language and needs its syntax and idioms explained, with extra examples",
    "visual_learner": "a visual learner who benefits from diagrams and clearly structured layouts",
}


def compose_audience(criteria: list[str]) -> str | None:
    """Build a target-reader phrase from selected criteria.

    Unknown values are ignored. Returns None when nothing recognised is
    selected; the caller treats that as "no personalisation chosen".
    """
    selected = [_PHRASES[c] for c in criteria if c in _PHRASES]
    if not selected:
        return None
    return "; ".join(selected)
