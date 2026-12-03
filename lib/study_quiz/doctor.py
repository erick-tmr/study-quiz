"""Dependency checks and the no-sudo `gh` installer.

Plugins cannot declare system dependencies, so the skills run `study-quiz doctor`
instead. Checks are deterministic; `--fix gh` downloads the official GitHub CLI
release, verifies its SHA-256 against the release's checksums file, and installs
the binary into ~/.local/bin (no sudo, no package manager).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

GH_RELEASES_API = "https://api.github.com/repos/cli/cli/releases/latest"
USER_AGENT = "study-quiz-doctor"


def _run(cmd: list[str]) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return r.returncode, (r.stdout + r.stderr).strip()
    except FileNotFoundError:
        return 127, "not found"
    except subprocess.TimeoutExpired:
        return 124, "timed out"


def _first_line(text: str) -> str:
    return text.splitlines()[0] if text else ""


def install_hint_gh() -> str:
    if sys.platform == "win32":
        return "winget install --id GitHub.cli"
    return "study-quiz doctor --fix gh   (or: brew install gh / sudo apt install gh)"


def checks() -> dict:
    """Each entry: ok, required, detail, fix."""
    out = {}
    v = sys.version_info
    out["python"] = {"ok": v >= (3, 9), "required": True, "detail": platform.python_version(),
                     "fix": "install Python 3.9+"}
    code, text = _run(["claude", "--version"])
    out["claude"] = {"ok": code == 0, "required": True, "detail": _first_line(text),
                     "fix": "install Claude Code and run `claude` once to log in"}
    code, text = _run(["git", "--version"])
    out["git"] = {"ok": code == 0, "required": False, "detail": _first_line(text),
                  "fix": "install git (only needed to version quizzes)"}
    code, text = _run(["gh", "--version"])
    gh_ok = code == 0
    out["gh"] = {"ok": gh_ok, "required": False, "detail": _first_line(text) if gh_ok else "not installed",
                 "fix": install_hint_gh() + "  (only needed to create GitHub repos)"}
    if gh_ok:
        code, text = _run(["gh", "auth", "status"])
        out["gh_auth"] = {"ok": code == 0, "required": False,
                          "detail": "logged in" if code == 0 else "not logged in",
                          "fix": "run `gh auth login` yourself (interactive; in Claude Code type `! gh auth login`)"}
    return out


def report(as_json: bool) -> int:
    res = checks()
    missing_required = any(c["required"] and not c["ok"] for c in res.values())
    if as_json:
        print(json.dumps({"ok": not missing_required, "checks": res}, indent=2))
    else:
        for name, c in res.items():
            mark = "ok " if c["ok"] else ("ERR" if c["required"] else "-- ")
            line = f"[{mark}] {name:<8} {c['detail']}"
            if not c["ok"]:
                line += f"\n           fix: {c['fix']}"
            print(line)
    return 1 if missing_required else 0


# ------------------------------------------------------------------ gh installer

def _gh_asset_name(version: str) -> str:
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(machine)
    if not arch:
        raise RuntimeError(f"unsupported CPU architecture: {machine}")
    if sys.platform.startswith("linux"):
        return f"gh_{version}_linux_{arch}.tar.gz"
    if sys.platform == "darwin":
        return f"gh_{version}_macOS_{arch}.zip"
    raise RuntimeError(f"no automatic install for {sys.platform}; use: {install_hint_gh()}")


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def install_gh(prefix: str | None = None) -> int:
    """Download the latest gh release, verify SHA-256, install to <prefix>/bin (default ~/.local)."""
    bin_dir = Path(prefix or "~/.local").expanduser() / "bin"
    release = json.loads(_fetch(GH_RELEASES_API))
    version = release["tag_name"].lstrip("v")
    asset = _gh_asset_name(version)
    urls = {a["name"]: a["browser_download_url"] for a in release.get("assets", [])}
    checksums_name = f"gh_{version}_checksums.txt"
    if asset not in urls or checksums_name not in urls:
        raise RuntimeError(f"release v{version} has no {asset} or checksums file")

    print(f"downloading gh v{version} ({asset})")
    blob = _fetch(urls[asset])
    expected = None
    for line in _fetch(urls[checksums_name]).decode().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == asset:
            expected = parts[0]
    actual = hashlib.sha256(blob).hexdigest()
    if not expected or actual != expected:
        raise RuntimeError(f"checksum mismatch for {asset} (expected {expected}, got {actual}); nothing installed")
    print("sha256 verified")

    member = f"{asset.rsplit('.tar.gz', 1)[0].rsplit('.zip', 1)[0]}/bin/gh"
    if asset.endswith(".tar.gz"):
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
            data = tf.extractfile(member).read()
    else:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            data = zf.read(member)

    bin_dir.mkdir(parents=True, exist_ok=True)
    target = bin_dir / "gh"
    with tempfile.NamedTemporaryFile(dir=bin_dir, delete=False) as tmp:
        tmp.write(data)
    os.chmod(tmp.name, 0o755)
    os.replace(tmp.name, target)
    print(f"installed {target}")

    on_path = any(Path(p).expanduser().resolve() == bin_dir.resolve()
                  for p in os.environ.get("PATH", "").split(os.pathsep) if p)
    if not on_path:
        print(f"note: {bin_dir} is not on your PATH; add it to your shell profile, e.g.\n"
              f'      export PATH="{bin_dir}:$PATH"')
    found = shutil.which("gh")
    if found and Path(found).resolve() != target.resolve():
        print(f"note: another gh is earlier on PATH: {found}")
    print("next: log in with `gh auth login` (in Claude Code: `! gh auth login`)")
    return 0
