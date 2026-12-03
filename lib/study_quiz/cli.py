"""study-quiz command line: the deterministic work behind the skills.

    study-quiz [--root DIR] COMMAND ...

  status                          JSON: active group, workspace, git, repo/remote, topics
  doctor [--json] [--fix gh [--prefix DIR]]
                                  check dependencies; --fix gh installs the GitHub CLI (no sudo)

  group                           list study groups (* = active)
  group new NAME [--path P]       create a group (default <root>/NAME) and switch to it
  group use NAME | group none     switch the active group / use the root workspace
  git [on|off]                    show or set versioning for the active group
  init-repo [--remote URL | --github OWNER/NAME --visibility public|private [--description D]]
                                  make the workspace a git repo; --github creates it with gh

  topic                           list topics
  topic new|set NAME [--title T] [--description D]

  check QUIZ | build QUIZ | index validate a quiz / write its page / regenerate README
  save QUIZ                       check + build + index, then commit/push if git is on
                                  (QUIZ = <topic>/<slug>)
  serve [--port N] [--model M] [--workspace DIR] [--detach]
                                  local quiz server; --detach starts it in the background
                                  (or reports the one already running) and returns

--root is the quizzes root (the plugin's `quizzes_root` option): the parent of new
groups, and the workspace when no group is active.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import DEFAULT_MODEL, DEFAULT_PORT, PLUGIN_ROOT
from . import config, doctor, gitops, pages, quizzes


class CLIError(Exception):
    pass


def ws() -> Path:
    return config.workspace()


def need_quiz(key: str) -> dict:
    q = quizzes.load_quiz(ws(), key)
    if q is None:
        raise CLIError(f"no valid quiz.json for '{key}' in {ws()}")
    return q


def validated(key: str) -> dict:
    q = need_quiz(key)
    errs = quizzes.validate_quiz(q)
    if errs:
        raise CLIError("invalid quiz.json:\n  " + "\n  ".join(errs))
    return q


def git_suffix() -> str:
    g = config.active_group()
    return f" (group {g})" if g else ""


# ------------------------------------------------------------------ commands

def cmd_status(a) -> None:
    root = ws()
    repo = gitops.Repo(root)
    all_q = list(quizzes.iter_quizzes(root))
    print(json.dumps({
        "group": config.active_group(),
        "workspace": str(root),
        "root": str(config.root()),
        "git": config.get_git(),
        "is_repo": repo.exists(),
        "remote": repo.remote_url(),
        "visibility": config.group_info().get("visibility"),   # set when created via --github
        "topics": {t: {"title": m["title"], "quizzes": [k for k, _ in all_q if k.startswith(t + "/")]}
                   for t, m in quizzes.iter_topics(root)},
        "other_quizzes": [k for k, _ in all_q if "/" not in k],
    }, indent=2))


def cmd_doctor(a) -> int:
    if a.fix:
        if a.fix != "gh":
            raise CLIError("only `--fix gh` is supported")
        try:
            return doctor.install_gh(a.prefix)
        except Exception as e:  # network, checksum, unsupported platform
            raise CLIError(f"gh install failed: {e}")
    return doctor.report(a.json)


def cmd_group(a) -> None:
    state = config.load_state()
    groups = state.setdefault("groups", {})
    if a.action is None:
        active = config.active_group(state)
        if not groups:
            print("no study groups yet (study-quiz group new NAME)")
        for g, info in sorted(groups.items()):
            print(f"{'*' if g == active else ' '} {g:<24} {info['path']}  git={json.dumps(info.get('git'))}")
        if not active:
            print(f"(no active group; workspace = {config.root()})")
        return
    if a.action == "none":
        state.pop("group", None)
        config.save_state(state)
        print(f"no active group; workspace = {config.root()}")
        return
    if not a.name or not quizzes.SLUG_RE.match(a.name):
        raise CLIError("group name must be kebab-case: [a-z0-9-]")
    if a.action == "new":
        if a.name in groups:
            raise CLIError(f"group '{a.name}' already exists (study-quiz group use {a.name})")
        p = Path(a.path).expanduser().resolve() if a.path else config.root() / a.name
        p.mkdir(parents=True, exist_ok=True)
        groups[a.name] = {"path": str(p), "git": None}
    elif a.name not in groups:
        raise CLIError(f"no group '{a.name}'; existing: {', '.join(sorted(groups)) or 'none'}")
    state["group"] = a.name
    config.save_state(state)
    print(f"active group: {a.name} -> {groups[a.name]['path']}")


def cmd_git(a) -> None:
    if a.value is not None:
        config.set_git(a.value == "on")
    print(f"git: {json.dumps(config.get_git())}{git_suffix()}")


def cmd_init_repo(a) -> None:
    root = ws()
    repo = gitops.Repo(root)
    if repo.init():
        print(f"initialised git repo in {root}")
    repo.ensure_gitignore()
    for key, _ in quizzes.iter_quizzes(root):
        pages.build_page(root, key)
    pages.write_index(root)
    if repo.commit_all("chore: set up study-quiz workspace"):
        print("committed workspace files")
    if a.github and not repo.remote_url():
        try:
            url = repo.create_github(a.github, a.visibility, a.description)
        except gitops.GitError as e:
            raise CLIError(str(e))
        print(f"created {a.visibility} GitHub repo {a.github} and pushed ({url})")
        config.set_group_field("visibility", a.visibility)
    elif a.remote and not repo.remote_url():
        repo.git("remote", "add", "origin", a.remote)
        print(f"remote origin = {a.remote}")
        print(repo.push())
    elif repo.remote_url():
        print(repo.push())
    config.set_git(True)
    print(f"git: true{git_suffix()}")


def cmd_topic(a) -> None:
    root = ws()
    if a.action is None:
        topics = list(quizzes.iter_topics(root))
        if not topics:
            print("no topics yet (study-quiz topic new NAME --title ...)")
        keys = [k for k, _ in quizzes.iter_quizzes(root)]
        for t, meta in topics:
            n = sum(1 for k in keys if k.startswith(t + "/"))
            print(f"{t:<28} {n} quiz{'zes' if n != 1 else ''}  {meta['title']}")
        return
    if not a.name or not quizzes.SLUG_RE.match(a.name):
        raise CLIError("topic name must be kebab-case: [a-z0-9-]")
    d = root / a.name
    if (d / "quiz.json").exists():
        raise CLIError(f"'{a.name}' is a quiz, not a topic")
    if a.action == "new" and d.exists():
        raise CLIError(f"topic '{a.name}' already exists")
    d.mkdir(parents=True, exist_ok=True)
    meta = quizzes.topic_meta(root, a.name) if (d / "topic.json").exists() else {}
    if a.title:
        meta["title"] = a.title
    if a.description:
        meta["description"] = a.description
    meta.setdefault("title", a.name.replace("-", " ").capitalize())
    (d / "topic.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(f"topic {a.name}: {meta['title']} -> {d}")


def cmd_check(a) -> None:
    validated(a.quiz)
    print("ok")


def cmd_build(a) -> None:
    need_quiz(a.quiz)
    print(pages.build_page(ws(), a.quiz))


def cmd_index(a) -> None:
    print(pages.write_index(ws()))


def cmd_save(a) -> None:
    q = validated(a.quiz)
    root = ws()
    print(f"page: {pages.build_page(root, a.quiz)}")
    pages.write_index(root)
    git_on = config.get_git()
    repo = gitops.Repo(root)
    if git_on and repo.exists():
        for line in repo.commit_quiz(a.quiz, q.get("title", a.quiz)):
            print(line)
    elif git_on:
        print("git: on, but the workspace is not a repo yet; run `study-quiz init-repo`")
    elif git_on is None:
        print("git: not decided yet for this group; ask the user, then `study-quiz git on|off`")
    else:
        print("git: off")


def _health(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
            return json.loads(r.read())
    except Exception:
        return None


def cmd_serve(a) -> int:
    from . import server

    fixed = Path(a.workspace).expanduser().resolve() if a.workspace else None
    url = f"http://localhost:{a.port}/"
    if a.detach:
        h = _health(a.port)
        if h and h.get("app") == "study-quiz":
            if h.get("follows_active_group") or (fixed and h.get("workspace") == str(fixed)):
                print(f"already running: {url} (grader model: {h.get('model')})")
                return 0
            raise CLIError(f"a study-quiz server for {h.get('workspace')} is on port {a.port}; "
                           f"use --port {a.port + 1}")
        log_dir = config.state_path().parent
        log_dir.mkdir(parents=True, exist_ok=True)
        log = open(log_dir / f"server-{a.port}.log", "ab")
        cmd = [sys.executable, str(PLUGIN_ROOT / "bin" / "study-quiz"), "--root", str(config.root()),
               "serve", "--port", str(a.port), "--model", a.model]
        if fixed:
            cmd += ["--workspace", str(fixed)]
        subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
        for _ in range(25):
            time.sleep(0.2)
            h = _health(a.port)
            if h and h.get("app") == "study-quiz":
                print(f"started: {url} (grader model: {h.get('model')}; log: {log.name})")
                return 0
        raise CLIError(f"server did not start on port {a.port}; see {log.name} (port taken? try --port {a.port + 1})")
    try:
        httpd = server.make_server(a.port, a.model, fixed)
    except OSError as e:
        raise CLIError(f"cannot listen on 127.0.0.1:{a.port} ({e}); try --port {a.port + 1}")
    server.serve_forever(httpd, a.port)
    return 0


# ------------------------------------------------------------------ parser

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="study-quiz", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="quizzes root (plugin option quizzes_root); default ~/study-quizzes")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    sub.add_parser("status").set_defaults(fn=cmd_status)
    d = sub.add_parser("doctor"); d.set_defaults(fn=cmd_doctor)
    d.add_argument("--json", action="store_true"); d.add_argument("--fix", metavar="gh")
    d.add_argument("--prefix", help="install prefix for --fix gh (default ~/.local)")

    g = sub.add_parser("group"); g.set_defaults(fn=cmd_group)
    g.add_argument("action", nargs="?", choices=["new", "use", "none"]); g.add_argument("name", nargs="?")
    g.add_argument("--path")
    gt = sub.add_parser("git"); gt.set_defaults(fn=cmd_git); gt.add_argument("value", nargs="?", choices=["on", "off"])
    r = sub.add_parser("init-repo"); r.set_defaults(fn=cmd_init_repo)
    r.add_argument("--remote"); r.add_argument("--github", metavar="OWNER/NAME")
    r.add_argument("--visibility", choices=["public", "private"], default="private"); r.add_argument("--description")

    t = sub.add_parser("topic"); t.set_defaults(fn=cmd_topic)
    t.add_argument("action", nargs="?", choices=["new", "set"]); t.add_argument("name", nargs="?")
    t.add_argument("--title"); t.add_argument("--description")

    for name, fn in (("check", cmd_check), ("build", cmd_build), ("save", cmd_save)):
        p = sub.add_parser(name); p.set_defaults(fn=fn); p.add_argument("quiz", metavar="QUIZ", help="<topic>/<slug>")
    sub.add_parser("index").set_defaults(fn=cmd_index)

    s = sub.add_parser("serve"); s.set_defaults(fn=cmd_serve)
    s.add_argument("--port", type=int, default=DEFAULT_PORT)
    s.add_argument("--model", default=DEFAULT_MODEL, help='grader model alias; "" = your Claude Code default')
    s.add_argument("--workspace", help="pin a workspace instead of following the active group")
    s.add_argument("--detach", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    config.set_root(a.root)
    try:
        return a.fn(a) or 0
    except CLIError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
