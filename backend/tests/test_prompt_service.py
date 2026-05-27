from generation.prompt_service import build_prompt
from generation.repo_fetcher import RepoContents, RepoFile


def _contents() -> RepoContents:
    return RepoContents(
        name="demo",
        description="A demo repo",
        url="https://github.com/o/demo",
        primary_language="Python",
        files=[RepoFile(path="main.py", content="print('hi')")],
    )


def test_prompt_includes_repo_and_audience():
    prompt = build_prompt(_contents(), target_audience="a beginner programmer")
    assert "demo" in prompt
    assert "print('hi')" in prompt
    assert "a beginner programmer" in prompt


def test_missing_description_has_fallback():
    contents = _contents()
    contents.description = None
    assert "No description provided" in build_prompt(contents, "a beginner programmer")
