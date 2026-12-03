# GitHub repo for a study group

`SQ` = `study-quiz --root "${user_config.quizzes_root}"`.

1. **Check the tools**: run `SQ doctor --json` and look at `checks.gh` and
   `checks.gh_auth`.
   - `gh` missing: ask whether to install it. If the user agrees, run
     `SQ doctor --fix gh`. It downloads the official GitHub CLI release, verifies
     its SHA-256, and installs it into `~/.local/bin` without sudo. Relay any PATH
     note it prints.
     - On Windows, or if the user declines, give the `fix` command from the
       doctor output for them to run.
     - If they don't want `gh` at all, fall back to **Manual remote** below.
   - Not logged in: ask the user to run `! gh auth login`. It's interactive and
     must be theirs; never log in on their behalf. Continue once
     `SQ doctor --json` shows `gh_auth.ok`.
2. **Create**:
   `SQ init-repo --github <owner/name> --visibility <public|private> --description "<subject> study quizzes (study-quiz)"`.
   This commits the workspace (`.gitignore` keeps `attempts.json` out of git),
   creates the repo, sets `origin`, pushes, and turns git on for the group.
3. If it fails, show the error. "Name already exists" means asking for another
   name. Auth errors mean going back to step 1.

## Manual remote

The user creates an empty repo on github.com themselves, then:
`SQ init-repo --remote <git URL>`. This pushes, and later saves push automatically.
