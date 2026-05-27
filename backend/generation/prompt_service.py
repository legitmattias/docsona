from pathlib import Path

from .repo_fetcher import RepoContents

_PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
_TEMPLATE = "documentation"


def load_template(name: str) -> str:
    """Load a prompt template by name (without extension)."""
    path = _PROMPTS_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {name}")
    return path.read_text(encoding="utf-8")


def _format_file_contents(contents: RepoContents) -> str:
    """Format repo files into a string block for the prompt."""
    parts = []
    for f in contents.files:
        parts.append(f"=== {f.path} ===")
        parts.append(f.content)
        parts.append("")
    return "\n".join(parts)


def build_prompt(contents: RepoContents, target_audience: str) -> str:
    """Build the generation prompt for a repo and its target reader."""
    template = load_template(_TEMPLATE)
    return template.format(
        repo_name=contents.name,
        repo_description=contents.description or "No description provided",
        primary_language=contents.primary_language or "Not specified",
        file_contents=_format_file_contents(contents),
        target_audience=target_audience,
    )
