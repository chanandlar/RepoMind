import os
import re
import time
import base64
import logging
import requests
from askcodebase.store.models import RepoMetadata, FetchedFile

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


def parse_repo_url(url: str) -> tuple[str, str]:
    url = url.strip().rstrip("/")
    match = re.search(r"github\.com/([^/]+)/([^/]+)", url)
    if match:
        return match.group(1), match.group(2)
    parts = url.split("/")
    if len(parts) == 2:
        return parts[0], parts[1]
    raise ValueError(f"Cannot parse GitHub URL: {url}")

PRIORITY_PATHS = {"readme", "docs", "wiki"}
SECONDARY_PATHS = {"changelog", "contributing"}
PRIORITY_EXTENSIONS = {".md", ".mdx", ".rst", ".txt"}
SOURCE_EXTENSIONS = {".py", ".java", ".ts", ".js", ".go", ".rs", ".cpp", ".c", ".cs", ".rb"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "target", "__pycache__", ".idea", "vendor", "venv"}
MAX_FILE_SIZE_BYTES = 500_000


class GitHubFetcher:

    def __init__(self, token: str):
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })

    def _get(self, url: str, params: dict = None) -> dict | list | None:
        for attempt in range(3):
            response = self.session.get(url, params=params, timeout=15)
            if response.status_code == 404:
                return None
            if response.status_code == 403:
                wait = int(response.headers.get("X-RateLimit-Reset", time.time() + 60)) - time.time()
                logger.warning(f"Rate limited — waiting {max(wait, 1):.0f}s")
                time.sleep(max(wait, 1))
                continue
            response.raise_for_status()
            return response.json()
        raise RuntimeError(f"Failed to fetch {url} after 3 attempts")

    def get_repo_metadata(self, owner: str, repo: str) -> RepoMetadata:
        logger.info(f"Fetching metadata for {owner}/{repo}")
        data = self._get(f"{GITHUB_API}/repos/{owner}/{repo}")
        return RepoMetadata(
            owner=owner,
            repo=repo,
            full_name=data["full_name"],
            description=data.get("description", ""),
            default_branch=data.get("default_branch", "main"),
            language=data.get("language", ""),
        )

    def _get_tree(self, owner: str, repo: str, branch: str) -> list[dict]:
        logger.info(f"Fetching file tree for {owner}/{repo}@{branch}")
        data = self._get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/{branch}",
            params={"recursive": "1"}
        )
        if not data or "tree" not in data:
            return []
        return data["tree"]

    def _fetch_file_content(self, owner: str, repo: str, path: str) -> str | None:
        data = self._get(f"{GITHUB_API}/repos/{owner}/{repo}/contents/{path}")
        if not data or isinstance(data, list):
            return None
        if data.get("size", 0) > MAX_FILE_SIZE_BYTES:
            logger.debug(f"Skipping {path} — too large ({data['size']} bytes)")
            return None
        try:
            return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
        except Exception:
            return None

    def _is_priority(self, path: str) -> bool:
        path_lower = path.lower()
        name = os.path.basename(path_lower)
        _, ext = os.path.splitext(name)
        parts = path_lower.split("/")
        if "docs" in parts and len(parts) > 2:
            lang = parts[parts.index("docs") + 1]
            if len(lang) == 2 and lang != "en":
                return False
        in_priority_dir = any(p in PRIORITY_PATHS for p in parts[:-1])
        is_priority_name = any(name.startswith(p) for p in PRIORITY_PATHS)
        return (in_priority_dir or is_priority_name) and ext in PRIORITY_EXTENSIONS

    def _is_secondary(self, path: str) -> bool:
        path_lower = path.lower()
        name = os.path.basename(path_lower)
        _, ext = os.path.splitext(name)
        parts = path_lower.split("/")
        in_secondary_dir = any(p in SECONDARY_PATHS for p in parts[:-1])
        is_secondary_name = any(name.startswith(p) for p in SECONDARY_PATHS)
        return (in_secondary_dir or is_secondary_name) and ext in PRIORITY_EXTENSIONS

    def _is_source(self, path: str) -> bool:
        _, ext = os.path.splitext(path.lower())
        parts = path.lower().split("/")
        in_skip_dir = any(p in SKIP_DIRS for p in parts[:-1])
        return ext in SOURCE_EXTENSIONS and not in_skip_dir

    def fetch_priority_files(self, owner: str, repo: str, branch: str):
        tree = self._get_tree(owner, repo, branch)
        paths = [i["path"] for i in tree if i["type"] == "blob" and self._is_priority(i["path"])]
        logger.info(f"Found {len(paths)} priority files")
        for path in paths:
            content = self._fetch_file_content(owner, repo, path)
            if content:
                yield FetchedFile(path=path, content=content, type="doc")

    def fetch_secondary_files(self, owner: str, repo: str, branch: str):
        tree = self._get_tree(owner, repo, branch)
        paths = [i["path"] for i in tree if i["type"] == "blob" and self._is_secondary(i["path"])]
        logger.info(f"Found {len(paths)} secondary files")
        for path in paths:
            content = self._fetch_file_content(owner, repo, path)
            if content:
                yield FetchedFile(path=path, content=content, type="doc")

    def fetch_source_files(self, owner: str, repo: str, branch: str):
        tree = self._get_tree(owner, repo, branch)
        paths = [i["path"] for i in tree if i["type"] == "blob" and self._is_source(i["path"])]
        logger.info(f"Found {len(paths)} source files")
        for path in paths:
            content = self._fetch_file_content(owner, repo, path)
            if content:
                yield FetchedFile(path=path, content=content, type="source")

    def fetch_issues(self, owner: str, repo: str, max_issues: int = 100):
        logger.info(f"Fetching up to {max_issues} issues for {owner}/{repo}")
        page, fetched = 1, 0
        while fetched < max_issues:
            items = self._get(
                f"{GITHUB_API}/repos/{owner}/{repo}/issues",
                params={"state": "closed", "per_page": 30, "page": page}
            )
            if not items:
                break
            for issue in items:
                if fetched >= max_issues:
                    break
                if "pull_request" in issue:
                    continue
                content = f"Issue #{issue['number']}: {issue['title']}\n\n{issue.get('body') or ''}"
                yield FetchedFile(path=f"issues/issue-{issue['number']}.md", content=content, type="issue")
                fetched += 1
            page += 1
