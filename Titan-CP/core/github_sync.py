"""
Titan-CP — GitHub Sync Engine
Commits problem markdown files to a GitHub repo using PyGithub.
Supports both classic (ghp_) and fine-grained (github_pat_) PATs via Auth.Token.
"""

import threading
import datetime
from typing import Optional

try:
    from github import Github, GithubException, Auth
    GITHUB_AVAILABLE = True
except ImportError:
    GITHUB_AVAILABLE = False


MARKDOWN_TEMPLATE = """# Problem: {pid}

## Link
{url}

## Date
{date}

## Rating
{rating}

## Tags
{tags}

## Observations
{observations}

## Mistake Type
{mistake_type}

## Learnings
{learnings}

## Code
```cpp
{code}
```
"""


def _make_github(pat: str):
    """
    Create a Github instance using Auth.Token.
    This is the correct method for BOTH classic (ghp_) and
    fine-grained (github_pat_) Personal Access Tokens since PyGithub 1.58.
    """
    try:
        auth = Auth.Token(pat)
        return Github(auth=auth)
    except AttributeError:
        # Fallback for very old PyGithub < 1.58
        return Github(pat)


class GitHubSync:
    def __init__(self, pat: str = "", repo_name: str = ""):
        self.pat = pat
        self.repo_name = repo_name
        self._gh: Optional[object] = None
        self._repo: Optional[object] = None

    def _connect(self) -> tuple[bool, str]:
        """Validates credentials and sets self._repo. Returns (success, error_msg)."""
        if not GITHUB_AVAILABLE:
            return False, "PyGithub not installed. Run: pip install PyGithub"
        if not self.pat:
            return False, "GitHub PAT not set in Settings."
        if not self.repo_name:
            return False, "Repo name not set (format: username/reponame)."
        try:
            self._gh = _make_github(self.pat)
            user = self._gh.get_user()
            _ = user.login          # actual API call — validates the token
            self._repo = self._gh.get_repo(self.repo_name)
            return True, ""
        except Exception as e:
            return False, _classify_error(str(e), self.repo_name)

    def sync_problem(self, problem: dict, on_done=None, on_error=None):
        """Commit problem markdown file in a background thread."""
        def _worker():
            try:
                ok, err = self._connect()
                if not ok:
                    if on_error:
                        on_error(err)
                    return

                pid = problem.get("id", "UNKNOWN")
                date = datetime.date.today().isoformat()
                content = MARKDOWN_TEMPLATE.format(
                    pid=pid,
                    url=problem.get("url", ""),
                    date=date,
                    rating=problem.get("rating", "?"),
                    tags=problem.get("tags", ""),
                    observations=problem.get("observations", ""),
                    mistake_type=problem.get("mistake_type", ""),
                    learnings=problem.get("learnings", ""),
                    code=problem.get("code", ""),
                )

                file_path = f"problems/{pid}_{date}.md"
                commit_msg = f"Add {pid} — {date}"

                try:
                    existing = self._repo.get_contents(file_path)
                    self._repo.update_file(file_path, commit_msg, content, existing.sha)
                except Exception:
                    self._repo.create_file(file_path, commit_msg, content)

                if on_done:
                    on_done(f"✅ Synced {pid} to GitHub.")
            except Exception as e:
                if on_error:
                    on_error(f"❌ GitHub sync failed: {e}")

        threading.Thread(target=_worker, daemon=True).start()

    def test_connection(self) -> tuple[bool, str]:
        """Returns (success, human-readable message)."""
        if not GITHUB_AVAILABLE:
            return False, "PyGithub not installed."
        if not self.pat:
            return False, "GitHub PAT not set. Enter it in Settings."
        if not self.repo_name:
            return False, "Repo name not set (format: username/reponame)."
        try:
            gh = _make_github(self.pat)
            user = gh.get_user()
            login = user.login      # validates token
            repo = gh.get_repo(self.repo_name)
            return True, f"[OK] Connected as '{login}' -> {repo.full_name}"
        except Exception as e:
            return False, _classify_error(str(e), self.repo_name)


def _classify_error(err: str, repo_name: str = "") -> str:
    """Convert raw GitHub API errors into helpful messages (ASCII-safe for Windows)."""
    if "401" in err:
        return (
            "[ERROR 401] PAT is invalid or expired.\n"
            "Fix: For fine-grained PATs, enable 'Contents: Read & Write' permission"
            " and make sure the repo is selected under Repository Access."
        )
    if "404" in err:
        return (
            f"[ERROR 404] Repo '{repo_name}' not found or PAT has no access to it.\n"
            "Fix: Edit your PAT -> Repository access -> select your repo."
        )
    if "403" in err:
        return (
            "[ERROR 403] PAT lacks write permissions.\n"
            "Fix: Edit PAT -> Repository permissions -> Contents = Read & Write."
        )
    # Strip any non-ASCII from the raw error to avoid encoding crashes
    safe_err = err.encode('ascii', errors='replace').decode('ascii')
    return f"[GitHub error] {safe_err}"
