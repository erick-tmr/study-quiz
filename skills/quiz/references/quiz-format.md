# Quiz format and quality rules

## Files

```
<workspace>/<topic>/<quiz>/
  sources/       # the study material: the grader reads it to check answers
  quiz.json      # the questions
```

## sources/

Save the material as Markdown or text:
- the user's notes: copy them
- fetched pages: save cleaned extracts, with the URL on the first line
- a bare subject: write `overview.md`, a concise and accurate study summary of
  every concept the quiz tests

The grader relies on these files, so every answer must be backed by them.

**Public repos.** If `SQ status` shows `"visibility": "public"`,
don't copy copyrighted or private material verbatim. Summarise it in your own
words and link the original.

## quiz.json

```json
{
  "slug": "<quiz>",
  "topic": "<topic>",
  "title": "Human title",
  "created": "YYYY-MM-DD",
  "language": "en",
  "sources": ["sources/notes.md"],
  "questions": [
    { "id": "q1", "type": "mc", "prompt": "…", "options": ["…", "…", "…", "…"],
      "answer": 0, "explanation": "Why the answer is right and the tempting wrong option is wrong." },
    { "id": "q2", "type": "open", "prompt": "…",
      "reference_answer": "A model answer in 2–5 sentences.",
      "key_points": ["Atomic idea 1", "Atomic idea 2", "Atomic idea 3"],
      "source_refs": ["sources/notes.md"], "difficulty": "easy | medium | hard" }
  ]
}
```

`SQ save` (and `SQ check`) enforce:
- unique ids
- MC has 2–8 options and a valid 0-based `answer`
- open has `key_points` and `reference_answer`

## Quality rules

- **Language**: match the source material, or the user's request.
- **Coverage**: spread the questions across the material. Prefer important
  concepts over trivia.
- **Multiple choice**:
  - 3–5 options with exactly one correct one.
  - Distractors are plausible misconceptions, not jokes.
  - Vary the position of the correct answer.
  - No "all/none of the above".
  - The explanation says why the answer is right and why the most tempting wrong
    option is wrong.
- **Open-ended**:
  - Ask for an explanation, a comparison, an application or a "why", not recall of
    a single word.
  - Write 2–5 `key_points`, each one independently gradable idea. Together they
    define a full-score answer.
  - The reference answer covers all the key points.
- Mix difficulties. Ids are `q1…qN`.
