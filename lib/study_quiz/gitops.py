"""Optional git versioning of a workspace (study group)."""

from __future__ import annotations

import subprocess
from pathlib import Path

WS_GITIGNORE = "# study-quiz: answer history stays local\nattempts.json\n*.tmp\n.DS_Store\n"


class GitError(Exception):
    pass


class Repo:
    def __init__(self, path: Path):
        self.path = path

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(self.path), *args], capture_output=True, text=True, check=check)

    def exists(self) -> bool:
        return (self.path / ".git").exists()

    def remote_url(self) -> str:
        if not self.exists():
            return ""
        return self.git("remote", "get-url", "origin", check=False).stdout.strip()

    def has_commits(self) -> bool:
        return bool(self.git("rev-parse", "--verify", "HEAD", check=False).stdout.strip())

    def staged_changes(self) -> bool:
        return self.git("diff", "--cached", "--quiet", check=False).returncode != 0

    def ensure_gitignore(self) -> None:
        p = self.path / ".gitignore"
        if not p.exists():
            p.write_text(WS_GITIGNORE)
        elif "attempts.json" not in p.read_text():
            p.write_text(p.read_text().rstrip("\n") + "\n" + WS_GITIGNORE)

    def init(self) -> bool:
        """git init on main; True if it created the repo."""
        if self.exists():
            return False
        self.path.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", "main")
        return True

    def commit_all(self, message: str) -> bool:
        self.git("add", "-A")
        if not self.staged_changes():
            return False
        self.git("commit", "-q", "-m", message)
        return True

    def push(self) -> str:
        r = self.git("push", "-u", "origin", "HEAD", check=False)
        if r.returncode:
            return f"push failed (commit kept locally): {(r.stderr or r.stdout).strip()[-400:]}"
        return "pushed to origin"

    def create_github(self, name: str, visibility: str, description: str | None) -> str:
        """Create the GitHub repo with `gh`, set it as origin and push."""
        if not self.has_commits():
            self.git("commit", "-q", "--allow-empty", "-m", "chore: initial commit")
        cmd = ["gh", "repo", "create", name, f"--{visibility}", "--source", str(self.path),
               "--remote", "origin", "--push"]
        if description:
            cmd += ["--description", description]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            raise GitError("`gh` is not installed (run `study-quiz doctor`)")
        if r.returncode:
            raise GitError(f"gh repo create failed: {(r.stderr or r.stdout).strip()[-400:]}")
        return self.remote_url()

    def commit_quiz(self, key: str, title: str) -> list[str]:
        """Commit one quiz plus the index and every topic.json (the README lists all topics)."""
        out = []
        tracked = bool(self.git("ls-files", f"{key}/quiz.json", check=False).stdout.strip())
        self.ensure_gitignore()
        self.git("add", "--", key, "README.md", ".gitignore", ":(glob)*/topic.json")
        if not self.staged_changes():
            return ["git: nothing changed"]
        verb = "update" if tracked else "add"
        self.git("commit", "-q", "-m", f"quiz: {verb} {key} — {title}")
        out.append(f"git: committed ({verb} {key})")
        out.append(self.push() if self.remote_url() else "git: no remote configured; commit is local only")
        return out
