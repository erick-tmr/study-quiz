"""Per-installation state and the quizzes root.

Two kinds of settings:
- Static options (grader model, port, quizzes root) are native plugin options
  (`userConfig` in plugin.json, edited with `claude plugin configure`). Skills pass
  them to this CLI as flags (`--root`, `--port`, `--model`).
- Changing state (study groups, active group, per-group git choice) lives in
  $XDG_CONFIG_HOME/study-quiz/config.json, which survives plugin updates and
  uninstalls and also works when the CLI is used outside Claude Code:

    {"group": "ai-engineer",
     "groups": {"ai-engineer": {"path": "...", "git": true}},
     "git": null}                      # top-level git choice (no active group)
"""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_ROOT = "~/study-quizzes"
_root_override: str | None = None


def set_root(path: str | None) -> None:
    """Set the quizzes root for this process (from --root, i.e. the plugin option)."""
    global _root_override
    _root_override = path or None


def root() -> Path:
    """--root > STUDY_QUIZ_ROOT > ~/study-quizzes. Parent of new groups; also the
    workspace when no group is active."""
    raw = _root_override or os.environ.get("STUDY_QUIZ_ROOT") or DEFAULT_ROOT
    return Path(raw).expanduser().resolve()


def state_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
    return Path(base).expanduser() / "study-quiz" / "config.json"


def load_state() -> dict:
    try:
        data = json.loads(state_path().read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(state: dict) -> None:
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=2) + "\n")


def active_group(state: dict | None = None) -> str | None:
    state = load_state() if state is None else state
    g = state.get("group")
    return g if g and g in state.get("groups", {}) else None


def workspace(override: str | None = None) -> Path:
    """Where quizzes are read and written: --workspace > STUDY_QUIZ_DIR > active group > root."""
    raw = override or os.environ.get("STUDY_QUIZ_DIR")
    if raw:
        return Path(raw).expanduser().resolve()
    state = load_state()
    g = active_group(state)
    return Path(state["groups"][g]["path"]).expanduser().resolve() if g else root()


def get_git(state: dict | None = None):
    """Git choice for the current workspace: True / False / None (never asked)."""
    state = load_state() if state is None else state
    g = active_group(state)
    return state["groups"][g].get("git") if g else state.get("git")


def set_git(value: bool) -> None:
    state = load_state()
    g = active_group(state)
    if g:
        state["groups"][g]["git"] = value
    else:
        state["git"] = value
    save_state(state)


def group_info(state: dict | None = None) -> dict:
    """The active group's record ({} if none)."""
    state = load_state() if state is None else state
    g = active_group(state)
    return dict(state["groups"][g]) if g else {}


def set_group_field(key: str, value) -> None:
    state = load_state()
    g = active_group(state)
    if g:
        state["groups"][g][key] = value
        save_state(state)
