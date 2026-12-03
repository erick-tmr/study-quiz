"""Quiz layout inside a workspace (study group), and quiz.json validation.

    <topic>/topic.json            optional {"title", "description"}
    <topic>/<slug>/quiz.json      a quiz; its key is "<topic>/<slug>"
    <slug>/quiz.json              legacy flat quiz; key "<slug>"
"""

from __future__ import annotations

import json
import re
from pathlib import Path

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}(/[a-z0-9][a-z0-9-]{0,63})?$")


def quiz_dir(ws: Path, key: str) -> Path | None:
    if not KEY_RE.match(key):
        return None
    d = ws / key
    return d if (d / "quiz.json").is_file() else None


def load_quiz(ws: Path, key: str) -> dict | None:
    d = quiz_dir(ws, key)
    if not d:
        return None
    try:
        return json.loads((d / "quiz.json").read_text())
    except (OSError, json.JSONDecodeError):
        return None


def _subdirs(p: Path):
    if p.is_dir():
        for d in sorted(p.iterdir()):
            if d.is_dir() and not d.name.startswith(".") and SLUG_RE.match(d.name):
                yield d


def iter_quizzes(ws: Path):
    """Yield (key, quiz) for every quiz, flat (legacy) or inside a topic."""
    for d in _subdirs(ws):
        if (d / "quiz.json").is_file():
            q = load_quiz(ws, d.name)
            if q:
                yield d.name, q
            continue
        for sub in _subdirs(d):
            key = f"{d.name}/{sub.name}"
            q = load_quiz(ws, key)
            if q:
                yield key, q


def topic_meta(ws: Path, topic: str) -> dict:
    try:
        meta = json.loads((ws / topic / "topic.json").read_text())
        meta = meta if isinstance(meta, dict) else {}
    except (OSError, json.JSONDecodeError):
        meta = {}
    meta.setdefault("title", topic.replace("-", " ").capitalize())
    return meta


def iter_topics(ws: Path):
    """Yield (topic, meta) for every topic folder (a folder that is not itself a quiz)."""
    for d in _subdirs(ws):
        if not (d / "quiz.json").is_file():
            yield d.name, topic_meta(ws, d.name)


def validate_quiz(q: dict) -> list[str]:
    """Return a list of problems (empty if the quiz is well-formed)."""
    errs = []
    if not isinstance(q.get("title"), str) or not q["title"].strip():
        errs.append("missing title")
    qs = q.get("questions")
    if not isinstance(qs, list) or not qs:
        return errs + ["questions must be a non-empty list"]
    seen = set()
    for i, x in enumerate(qs):
        where = f"questions[{i}] ({x.get('id', '?')})"
        qid = x.get("id")
        if not isinstance(qid, str) or not re.match(r"^[A-Za-z0-9_-]{1,32}$", qid):
            errs.append(f"{where}: bad id")
        elif qid in seen:
            errs.append(f"{where}: duplicate id")
        seen.add(qid)
        if not str(x.get("prompt", "")).strip():
            errs.append(f"{where}: missing prompt")
        if x.get("type") == "mc":
            opts = x.get("options")
            if not isinstance(opts, list) or not 2 <= len(opts) <= 8:
                errs.append(f"{where}: mc needs 2-8 options")
            elif not isinstance(x.get("answer"), int) or not 0 <= x["answer"] < len(opts):
                errs.append(f"{where}: answer must be a valid 0-based option index")
        elif x.get("type") == "open":
            kp = x.get("key_points")
            if not isinstance(kp, list) or not kp:
                errs.append(f"{where}: open needs key_points")
            if not str(x.get("reference_answer", "")).strip():
                errs.append(f"{where}: open needs reference_answer")
        else:
            errs.append(f"{where}: type must be 'mc' or 'open'")
    return errs
