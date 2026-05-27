import pytest

from generation.repo_fetcher import (
    _in_skip_dir,
    _is_text_file,
    parse_repo_url,
    select_files,
)


def _blob(path, size):
    return {"type": "blob", "path": path, "size": size}


def test_select_files_filters_and_keeps_order():
    tree = [
        _blob("main.py", 100),
        {"type": "tree", "path": "src", "size": 0},
        _blob("logo.png", 50),                # not a text file
        _blob("node_modules/x.js", 100),      # skip dir
        _blob("util.py", 100),
    ]
    out = select_files(tree, max_file_size=1000, max_files=50, max_total_bytes=10000)
    assert out == ["main.py", "util.py"]


def test_select_files_respects_count_cap():
    tree = [_blob(f"f{i}.py", 10) for i in range(10)]
    out = select_files(tree, max_file_size=1000, max_files=3, max_total_bytes=10000)
    assert len(out) == 3


def test_select_files_respects_total_byte_budget():
    tree = [_blob(f"f{i}.py", 400) for i in range(10)]
    # Budget fits 2 files (800) but not a third (1200).
    out = select_files(tree, max_file_size=1000, max_files=50, max_total_bytes=1000)
    assert out == ["f0.py", "f1.py"]


def test_select_files_skips_oversize_files():
    tree = [_blob("big.py", 5000), _blob("small.py", 100)]
    out = select_files(tree, max_file_size=1000, max_files=50, max_total_bytes=10000)
    assert out == ["small.py"]


def test_parse_github_url():
    info = parse_repo_url("https://github.com/owner/repo")
    assert info.owner == "owner"
    assert info.repo == "repo"


def test_parse_github_url_with_git_suffix_and_tree():
    assert parse_repo_url("https://github.com/owner/repo.git").repo == "repo"
    assert parse_repo_url("https://github.com/owner/repo/tree/main").repo == "repo"


def test_parse_non_github_url_raises():
    with pytest.raises(ValueError):
        parse_repo_url("https://gitlab.com/owner/repo")
    with pytest.raises(ValueError):
        parse_repo_url("https://example.com/not/a/repo")


def test_is_text_file():
    assert _is_text_file("src/main.py")
    assert _is_text_file("Makefile")
    assert _is_text_file(".gitignore")
    assert not _is_text_file("logo.png")
    assert not _is_text_file("binary")


def test_in_skip_dir():
    assert _in_skip_dir("node_modules/pkg/index.js")
    assert _in_skip_dir("a/__pycache__/x.py")
    assert not _in_skip_dir("src/app/main.py")
