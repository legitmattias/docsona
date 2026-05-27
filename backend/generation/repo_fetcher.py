"""Fetch source files from a public repo.

Takes its config as arguments and imports nothing app-specific, so this module
can be lifted into its own package without changes.
"""

import re
from dataclasses import dataclass, field

import httpx

# Directories to always skip when fetching repo contents
SKIP_DIRS = {
    "node_modules",
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    ".tox",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "vendor",
    "target",
    ".idea",
    ".vscode",
}

# File extensions considered as text/source code
TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".cs",
    ".go",
    ".rs",
    ".rb",
    ".php",
    ".swift",
    ".kt",
    ".scala",
    ".sh",
    ".bash",
    ".zsh",
    ".html",
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".sql",
    ".r",
    ".R",
    ".m",
    ".yaml",
    ".yml",
    ".toml",
    ".json",
    ".xml",
    ".md",
    ".txt",
    ".rst",
    ".cfg",
    ".ini",
    ".env",
    ".dockerfile",
    ".makefile",
    ".cmake",
    ".gradle",
    ".vue",
    ".svelte",
}

# Filenames (no extension) to include
TEXT_FILENAMES = {
    "Makefile",
    "Dockerfile",
    "Jenkinsfile",
    "Procfile",
    "Gemfile",
    "Rakefile",
    "CMakeLists.txt",
    ".gitignore",
    ".dockerignore",
    ".editorconfig",
}

_GITHUB_URL_PATTERN = re.compile(
    r"^https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?(?:/tree/[^/]+)?/?$"
)

GITHUB_API_BASE = "https://api.github.com"


@dataclass
class RepoInfo:
    owner: str
    repo: str


@dataclass
class RepoFile:
    path: str
    content: str


@dataclass
class RepoContents:
    name: str
    description: str | None
    url: str
    primary_language: str | None
    files: list[RepoFile] = field(default_factory=list)


def parse_repo_url(url: str) -> RepoInfo:
    """Parse a GitHub repository URL into owner and repo."""
    match = _GITHUB_URL_PATTERN.match(url)
    if match:
        return RepoInfo(owner=match.group("owner"), repo=match.group("repo"))
    raise ValueError(f"Unsupported or invalid GitHub repository URL: {url}")


def _is_text_file(path: str) -> bool:
    """Check if a file path looks like a text/source file."""
    filename = path.rsplit("/", 1)[-1]
    if filename in TEXT_FILENAMES:
        return True
    dot_idx = filename.rfind(".")
    if dot_idx == -1:
        return False
    ext = filename[dot_idx:]
    return ext in TEXT_EXTENSIONS


def _in_skip_dir(path: str) -> bool:
    """Check if a file path is inside a directory we should skip."""
    parts = path.split("/")
    return any(part in SKIP_DIRS for part in parts)


def select_files(
    tree: list[dict],
    *,
    max_file_size: int,
    max_files: int,
    max_total_bytes: int,
) -> list[str]:
    """Pick the text files to include from a git tree, in order.

    Skips non-text files and skip-dirs, drops files bigger than max_file_size,
    and stops once either the file count or the total byte budget is reached, so
    a huge repo yields a representative slice rather than overflowing the model.
    """
    selected: list[str] = []
    total = 0
    for item in tree:
        if item.get("type") != "blob":
            continue
        path = item.get("path", "")
        size = item.get("size", 0)
        if _in_skip_dir(path) or not _is_text_file(path) or size > max_file_size:
            continue
        if total + size > max_total_bytes:
            break
        selected.append(path)
        total += size
        if len(selected) >= max_files:
            break
    return selected


def fetch_github_repo(
    info: RepoInfo,
    *,
    token: str | None = None,
    max_file_size: int = 100_000,
    max_files: int = 50,
    max_total_bytes: int = 500_000,
) -> RepoContents:
    """Fetch repository contents from the GitHub API.

    Uses sync httpx calls:
    1. GET /repos/{owner}/{repo} for metadata
    2. GET /repos/{owner}/{repo}/git/trees/{branch}?recursive=1 for file list
    3. GET raw content for each eligible file
    """
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    with httpx.Client(headers=headers, timeout=30.0) as client:
        # 1. Fetch repo metadata
        meta_resp = client.get(
            f"{GITHUB_API_BASE}/repos/{info.owner}/{info.repo}"
        )
        if meta_resp.status_code == 404:
            raise ValueError(
                f"Repository not found: {info.owner}/{info.repo}"
            )
        if meta_resp.status_code == 403:
            raise RuntimeError("GitHub API rate limit exceeded")
        meta_resp.raise_for_status()
        meta = meta_resp.json()

        contents = RepoContents(
            name=meta.get("name", info.repo),
            description=meta.get("description"),
            url=meta.get("html_url", f"https://github.com/{info.owner}/{info.repo}"),
            primary_language=meta.get("language"),
        )

        default_branch = meta.get("default_branch", "main")

        # 2. Fetch recursive tree
        tree_resp = client.get(
            f"{GITHUB_API_BASE}/repos/{info.owner}/{info.repo}"
            f"/git/trees/{default_branch}?recursive=1"
        )
        tree_resp.raise_for_status()
        tree_data = tree_resp.json()

        # Filter to eligible blobs, bounded by file count and total size
        eligible = select_files(
            tree_data.get("tree", []),
            max_file_size=max_file_size,
            max_files=max_files,
            max_total_bytes=max_total_bytes,
        )

        # 3. Fetch raw content for each file
        for path in eligible:
            raw_url = (
                f"https://raw.githubusercontent.com"
                f"/{info.owner}/{info.repo}/{default_branch}/{path}"
            )
            file_resp = client.get(raw_url)
            if file_resp.status_code == 200:
                contents.files.append(
                    RepoFile(path=path, content=file_resp.text)
                )

    return contents
