---
name: quiz
description: Generates a study quiz (multiple-choice flashcards plus open-ended questions that Claude grades) from a subject, notes, files or URLs, saves it into the active study group and topic, and serves it as an interactive local page.
when_to_use: The user wants to study, review or test themselves, or asks for a quiz, flashcards, practice questions or exam prep; also "quiz from mistakes <topic>/<quiz>" to build a review quiz from past answers.
argument-hint: <subject | notes path | url> [topic=<name>] [n=10] [mix=6mc/4open] | from mistakes <topic>/<quiz>
allowed-tools: Bash(study-quiz *)
---

# Generate a study quiz

Arguments: `$ARGUMENTS`

Use `SQ` below to mean: `study-quiz --root "${user_config.quizzes_root}"`.
`study-quiz` is this plugin's command, already on PATH.

Quizzes live in **study group → topic → quiz**: `<workspace>/<topic>/<quiz>/`. You
write only `quiz.json` and `sources/`. `SQ save` produces the HTML page, the
index and the git commit. Never write HTML yourself.

## 1. Check state

Run `SQ status`.
- **No active group** (`group` is null): suggest creating one with
  `/study-quiz:group new <name>`, or continue in the root workspace if the user
  prefers.
- **`git` is null**: this group's versioning hasn't been decided yet. Run the
  `/study-quiz:group` setup for the active group first (it asks about git, GitHub
  and visibility), then come back.

## 2. Choose the topic

- `topic=<name>` given → use it, creating it if needed:
  `SQ topic new <name> --title "<Human title>"`.
- Otherwise, match the subject against `topics` from `SQ status`. If one clearly
  fits, use it and say so. If none fits, propose a short kebab-case name and title
  for a new topic (mention the closest existing one) and create it once the user
  agrees.

## 3. Gather the material

- Arguments can be a subject, files, a folder, URLs, or a mix, plus optional
  `n=<count>` (default 10) and `mix=<mc>mc/<open>open` (default about 60% MC).
- Files and folders: read them. URLs: fetch them. A bare subject: use your own
  knowledge. If it is specialised or fast-moving, say so and offer to use the
  user's notes instead.
- Skim the prompts of the topic's existing quizzes and avoid repeating them.
- **from mistakes**: follow [references/from-mistakes.md](references/from-mistakes.md).

## 4. Write the quiz

Pick a quiz slug (kebab-case, ≤ 40 chars, unique in the topic). Then write
`<workspace>/<topic>/<quiz>/sources/` and `quiz.json` exactly as specified in
[references/quiz-format.md](references/quiz-format.md). Read it before writing; it
has the schema and the quality rules.

## 5. Save and serve

1. `SQ save <topic>/<quiz>` validates the quiz, builds the page and index, and
   commits and pushes if git is on. If it lists validation errors, fix
   `quiz.json` and run it again.
2. `SQ serve --detach --port ${user_config.port} --model ${user_config.grader_model}`
   starts the local server, or reports the one already running.

Then tell the user, briefly:
- the group and topic, and the MC/open question counts
- `http://localhost:${user_config.port}/quiz/<topic>/<quiz>` (Claude grades open
  answers there, about 15–40s each, on their Claude Code login)
- the offline page `<workspace>/<topic>/<quiz>/index.html`
- the git result printed by `save`, including any push failure
- that `/study-quiz:quiz from mistakes <topic>/<quiz>` builds a review quiz later
