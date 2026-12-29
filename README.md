# agents-dotfile

One Python CLI builds Markdown instructions for five coding tools from shared fragments.
Change a convention once, keep tool-specific rules separate, and inspect drift with a read-only diff.

This public edition uses fictional machine profiles. It has no model dependencies, credentials,
network calls, or automatic installation into your home directory.

[Read the design essay · What should a coding agent remember?](https://d-joshua-c.github.io/projects/agents-dotfile/)


## Try it

With [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer, run these commands from the repository root.

```sh
uv run context/rules/build.py
uv run context/rules/build.py --check
```

Open `generated/codex/AGENTS.md` and `generated/pi/AGENTS.md`. Both contain the shared
Python convention. Only Pi includes the extra tool-output instruction.
Edit a line in the generated Codex file, then run the following commands.

```sh
uv run context/rules/build.py --check codex
uv run context/rules/build.py codex
uv run context/rules/build.py --check codex
```

The first check prints a unified diff and exits with status 1. Rebuilding replaces the local preview.
The final check exits with status 0. To keep a change, edit the source fragment.

## How the pieces fit

- **Rules** load by default. [The recipe](context/rules/recipes.toml) defines an ordered list for each target. Named groups expand recursively. The machine profile supplies the local environment instructions.
- **Skills** apply when a task matches. [Inline notes](context/skills/inline-notes/SKILL.md) distinguishes quoting a question in chat from asking to edit a note.
- **Tasks** start with a human decision. [Study workshop](context/tasks/workshop.md) lets the learner set a goal and influence the next exercise.

Only the rules are compiled. Skills and tasks are standalone examples. Review the output before
copying it to a tool. A matching file says nothing about whether a model will follow the instructions.

## Customize and test

Choose a profile and a subset of targets. Use the same profile when checking.

```sh
AGENTS_MACHINE=ci uv run context/rules/build.py codex pi
AGENTS_MACHINE=ci uv run context/rules/build.py --check codex pi
uv run --python 3.11 --no-project python -m unittest discover -s tests -v
```

The builder reads fragments under `context/rules/` and writes only beneath `generated/`.
It rejects symlinks along those paths, unknown targets and circular references. Use trusted recipes
and review all changes before publishing your own fragments. The tests work in temporary directories.

## License

MIT. See [LICENSE](LICENSE).
