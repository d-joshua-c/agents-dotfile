# /// script
# requires-python = ">=3.11"
# ///
"""Compose rule fragments into local preview files, as listed in recipes.toml.

Usage: uv run context/rules/build.py                  # build every target
       uv run context/rules/build.py pi codex         # build only these targets
       uv run context/rules/build.py --check [names]  # show how outputs differ from the fragments; write nothing
"""
import difflib
import os
import sys
import tomllib
from tempfile import NamedTemporaryFile
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent
REPO_ROOT = RULES_DIR.parent.parent
recipes = tomllib.loads((RULES_DIR / "recipes.toml").read_text())

machine = os.environ.get("AGENTS_MACHINE", recipes["default_machine"])
if machine not in recipes["machines"]:
    sys.exit(f"unknown machine {machine!r}; defined: {', '.join(recipes['machines'])}")
# "@name" references: the current machine, or a named group of fragments
references = {"machine": recipes["machines"][machine]["fragments"], **recipes.get("groups", {})}


def expand(entries: list[str], stack=()) -> list[str]:
    """Resolve "@name" references recursively into an ordered list of fragment paths."""
    paths = []
    for entry in entries:
        if entry.startswith("@"):
            if entry in stack:
                sys.exit("cyclic group: " + " -> ".join((*stack, entry)))
            if entry[1:] not in references:
                sys.exit(f"unknown group: {entry}")
            paths += expand(references[entry[1:]], (*stack, entry))
        else:
            paths.append(entry)
    return paths


def local_path(base: Path, name: str) -> Path:
    """Keep inputs and generated files inside their own trees."""
    path = REPO_ROOT / name
    if not path.is_relative_to(base) or ".." in path.parts or Path(name).is_absolute():
        sys.exit(f"outside allowed directory: {name}")
    for component in (path, *path.parents):
        if component == REPO_ROOT:
            break
        if component.is_symlink():
            sys.exit(f"refusing symlink: {name}")
    return path


def compose(target: dict) -> tuple[list[str], str]:
    """Fragment list and the concatenated file body for one target."""
    fragments = expand(target["fragments"])
    return fragments, "\n\n".join(local_path(RULES_DIR, "context/rules/" + path).read_text(encoding="utf-8").strip() for path in fragments) + "\n"


def check(name: str, target: dict) -> bool:
    """Print a unified diff from the current output (a) to what the fragments would build (b); True when in sync."""
    output = local_path(REPO_ROOT / "generated", target["output"])
    _, expected = compose(target)
    if not output.exists():
        print(f"{name}: {target['output']} is missing, run build")
        return False
    current = output.read_text(encoding="utf-8")
    if current == expected:
        print(f"{name}: up to date")
        return True
    diff = difflib.unified_diff(current.splitlines(keepends=True), expected.splitlines(keepends=True),
                                fromfile=f"{target['output']} (current)", tofile=f"{target['output']} (from fragments)")
    sys.stdout.writelines(diff)
    return False


def build(name: str, target: dict) -> None:
    fragments, body = compose(target)
    output = local_path(REPO_ROOT / "generated", target["output"])
    output.parent.mkdir(parents=True, exist_ok=True)
    # Replace the directory entry without writing through an existing hard link.
    with NamedTemporaryFile("w", dir=output.parent, encoding="utf-8", delete=False) as temp:
        temp.write(body)
    os.replace(temp.name, output)
    print(f"{name:12s} -> {target['output']}  ({len(fragments)} fragments, {len(body)} chars, machine {machine})")


args = sys.argv[1:]
check_only = "--check" in args
selected = [arg for arg in args if arg != "--check"] or list(recipes["targets"])
unknown = set(selected) - recipes["targets"].keys()
if unknown:
    sys.exit("unknown targets: " + ", ".join(sorted(unknown)))
if check_only:
    in_sync = [check(name, recipes["targets"][name]) for name in selected]
    sys.exit(0 if all(in_sync) else 1)
for name in selected:
    build(name, recipes["targets"][name])
