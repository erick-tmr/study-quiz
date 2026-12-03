# Review quiz from mistakes

Argument: `from mistakes <topic>/<quiz>`.

1. Read `<workspace>/<topic>/<quiz>/quiz.json` and `attempts.json` (written by the
   local server, newest last). If there is no `attempts.json`, there's nothing to
   review: say so and offer a normal quiz.
2. Collect the weak spots:
   - MC attempts with `"correct": false`: the question and its explanation.
   - Open attempts with verdict `partial` or `wrong`: their `points_missed`.
   - If a question was later answered correctly, drop it.
3. Write a new quiz in the **same topic**, slug `<quiz>-review-N` (the next free
   N). It tests the same ideas from **new angles**: rephrased, a different
   scenario, applied rather than recalled. Don't copy the original questions.
4. Copy the original `sources/` into the new quiz.
5. Continue with "Save and serve" in SKILL.md.
