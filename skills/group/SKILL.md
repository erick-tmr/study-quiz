---
name: group
description: Manages study-quiz study groups and their topics. A study group is one subject's workspace, optionally its own git/GitHub repo, public or private. Creates, switches and lists groups; sets up versioning; manages topics; and checks dependencies.
when_to_use: The user wants to create, switch or list study groups or topics, set up or change git/GitHub versioning for their quizzes, or check that study-quiz's dependencies are installed.
argument-hint: new <name> | use <name> | none | list | topics | topic <name> [title] | git on|off | setup | doctor
allowed-tools: Bash(study-quiz *)
---

# Study groups and topics

Arguments: `$ARGUMENTS`

Use `SQ` below to mean: `study-quiz --root "${user_config.quizzes_root}"`.
`study-quiz` is this plugin's command, already on PATH.

Organisation: **study group → topic → quiz**. A group is a folder
(`${user_config.quizzes_root}/<group>` by default) with its own git choice.

| Arguments | Do |
|---|---|
| (none) / `list` | `SQ group`, plus `SQ status` for the active group's topics |
| `new <name>` | **Create** (below) |
| `use <name>` | `SQ group use <name>`. If its `git` is null, run **Set up versioning**. |
| `none` | `SQ group none` |
| `topics` | `SQ topic` |
| `topic <name> [title/description]` | `SQ topic new <name> --title … [--description …]` (`topic set` if it exists) |
| `git on` / `git off` | `SQ git on` (then **Set up versioning** if there's no repo) / `SQ git off` |
| `setup` | **Set up versioning** for the active group |
| `doctor` | `SQ doctor`, then explain anything missing |

## Create

1. The name must be kebab-case. Confirm it, then run `SQ group new <name>`
   (`--path <dir>` if the user wants another location). This makes it the active
   group.
2. Run **Set up versioning**.
3. Offer to create the first topics, e.g. from the subject's syllabus, with
   `SQ topic new`.

## Set up versioning

Ask in one batch, using your question tool if available:
1. **Version this group in git?** (yes / no)
2. If yes: **create a GitHub repo for it?** (yes / keep it local)
3. If GitHub: **public or private?** Don't pre-select. Public means anyone can
   see the quizzes and their `sources/`.
4. If GitHub: **repo name**. Suggest `<user>/<group>`, where `<user>` comes from
   `gh api user --jq .login`.

Then:
- no → `SQ git off`
- local only → `SQ init-repo`
- GitHub → follow [references/github-setup.md](references/github-setup.md)

Report what was created: the folder, the repo URL and visibility, and that new
quizzes will be committed and pushed automatically.
