# study-quiz

A [Claude Code](https://claude.com/claude-code) plugin that turns a subject, your notes,
files or URLs into an interactive study quiz:

- **Multiple-choice flashcards** with instant right/wrong feedback and explanations.
- **Open-ended questions graded by Claude**: a score, which key ideas you hit or
  missed, feedback, and what to re-read, checked against your own study material.
- **Review loop**: past attempts are saved, and `from mistakes` builds a new quiz
  that targets your weak spots.
- **Study groups → topics → quizzes**: one workspace per subject (such as
  `ai-engineer`), optionally its own GitHub repo, public or private. Topics inside it
  (such as `rag` and `evals`) each hold several quizzes.
- **Standalone pages**: every quiz also gets a self-contained `index.html` that works
  offline (open questions are self-checked against the key points).

Everything runs locally through **your own Claude Code login**. You don't need an API
key; quizzes are generated in your Claude Code session, and grading runs headless
`claude -p` in the background.

![Graded open-ended answer](docs/screenshot-grade.png)

## Requirements

| | Needed for | |
| --- | --- | --- |
| Claude Code ≥ 2.1.332, logged in | everything | required |
| Python 3.9+ | the `study-quiz` command and server (standard library only) | required |
| git | versioning quizzes | optional |
| GitHub CLI (`gh`), logged in | creating a study group's GitHub repo | optional |

Plugins can't install system tools, so check with `/study-quiz:group doctor`. If `gh`
is missing, the skill offers to install it without sudo: it downloads the official
release, verifies its SHA-256, and puts it in `~/.local/bin`. Logging in
(`gh auth login`) is always your own step.

## Install

In Claude Code:

```
/plugin marketplace add erick-tmr/study-quiz
/plugin install study-quiz@study-quiz
```

Update later with `/plugin marketplace update study-quiz`.

## Usage

```
/study-quiz:group new ai-engineer            # create a study group: asks git? GitHub? name? public/private?
/study-quiz:quiz prompt caching strategies   # picks or proposes a topic, writes the quiz, serves it
/study-quiz:quiz ~/notes/rag.md topic=rag n=15
/study-quiz:quiz https://arxiv.org/abs/2005.11401 topic=rag mix=4mc/4open
/study-quiz:quiz from mistakes rag/chunking-basics
/study-quiz:group                            # list groups · use <name> · topics · git on|off · doctor
```

The quiz opens at a link like `http://localhost:8765/quiz/rag/chunking-basics`. Open
answers take about 15–40 seconds each to grade.

## Settings

Static settings are native plugin options. Change them with
`claude plugin configure study-quiz@study-quiz`, then restart Claude Code.

| Option | Default | |
| --- | --- | --- |
| `quizzes_root` | `~/study-quizzes` | where study groups are created |
| `grader_model` | `sonnet` | grading model: `haiku` is faster, `opus` more nuanced |
| `port` | `8765` | local server port |

Your study groups, the active group, and each group's git choice live in
`~/.config/study-quiz/config.json`. That file survives plugin updates and uninstalls.

## Where things live

```
~/study-quizzes/                  # quizzes_root
  ai-engineer/                    # a study group: its own workspace and (optional) repo
    README.md                     # generated index, grouped by topic
    rag/                          # a topic
      topic.json                  # {"title": "Retrieval-augmented generation", …}
      chunking-basics/            # a quiz (key: rag/chunking-basics)
        sources/                  # the material the quiz (and the grader) is based on
        quiz.json                 # questions, answers, reference answers, key points
        index.html                # standalone page (generated)
        attempts.json             # your answers and grades (never committed)
```

Claude writes only `quiz.json` and `sources/`. Everything else is produced by the
`study-quiz` command, so pages stay small and consistent.

## Versioning your quizzes

Each study group decides once: no git, local git, or a GitHub repo (public or private,
created with `gh`). With git on, every new or changed quiz is committed as
`quiz: add rag/chunking-basics — …` and pushed if the repo has a remote. Answer
history (`attempts.json`) is git-ignored, so it never reaches a public repo.

## The `study-quiz` command

The skills delegate all deterministic work to one command in the plugin's `bin/`.
Claude Code puts `bin/` on the Bash tool's PATH. You can also run it yourself from
`~/.claude/plugins/cache/study-quiz/study-quiz/<version>/bin/study-quiz`:

```
study-quiz status | doctor [--fix gh]
study-quiz group [new|use|none] NAME | git [on|off] | init-repo [--github OWNER/NAME --visibility public|private]
study-quiz topic [new|set] NAME | check|build|save <topic>/<quiz> | index
study-quiz serve [--detach] [--port N] [--model M]
```

If you edit a `quiz.json` by hand, run `study-quiz save <topic>/<quiz>`.

## How grading works

1. Each open question has a reference answer and 2–5 **key points**: the atomic ideas
   a full-score answer must contain.
2. When you submit an answer, the server runs a read-only, headless Claude Code session
   (`claude -p … --tools Skill,Read,Glob,Grep --json-schema …`) in the group's folder.
   That session follows the [`grade` skill](skills/grade/SKILL.md).
3. The grader reads the question, the relevant `sources/` and your earlier attempts,
   marks each key point hit or missed, and returns JSON that matches
   [`grade.schema.json`](lib/study_quiz/web/grade.schema.json).
4. The server appends the result to `attempts.json`, and the page shows it.

Grading uses your Claude plan's usage. The server listens on `127.0.0.1` only and
rejects cross-site and DNS-rebinding requests.

## Repository layout

```
.claude-plugin/plugin.json      # manifest: version, userConfig, engines
.claude-plugin/marketplace.json # this repo is its own marketplace
bin/study-quiz                  # the command (on PATH for the Bash tool)
lib/study_quiz/                 # implementation: cli, config, quizzes, pages, gitops, doctor, server
lib/study_quiz/web/             # quiz.html template, grade.schema.json
skills/quiz/                    # /study-quiz:quiz: generate (+ references/: format, from-mistakes)
skills/group/                   # /study-quiz:group: groups, topics, git/GitHub (+ references/github-setup.md)
skills/grade/                   # rubric used by the server (hidden from the / menu)
```

Only `.claude-plugin/`, `bin/` and `skills/` are special to Claude Code. `lib/` is
plain code that `bin/study-quiz` loads.

## Customising

The behaviour lives in Markdown: [`skills/quiz`](skills/quiz/SKILL.md) holds the
generation flow, [`references/quiz-format.md`](skills/quiz/references/quiz-format.md)
the quality rules, and [`skills/grade`](skills/grade/SKILL.md) the rubric. Fork,
edit, and install your fork the same way. For local development, run
`claude --plugin-dir ./study-quiz`.

## Versioning

Releases follow semver. The version is in [`plugin.json`](.claude-plugin/plugin.json),
each release is tagged `vX.Y.Z`, and changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
