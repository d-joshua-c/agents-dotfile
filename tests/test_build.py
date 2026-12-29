"""Exercise the command line against a fresh copy for each test."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class RulesTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        shutil.copytree(Path(__file__).resolve().parents[1] / "context", self.root / "context")
        self.out = self.root / "generated/codex/AGENTS.md"
        self.recipe = self.root / "context/rules/recipes.toml"

    def cli(self, *args, machine="laptop", ok=True):
        result = subprocess.run(
            [sys.executable, "context/rules/build.py", *args], cwd=self.root,
            text=True, capture_output=True, env=dict(os.environ, AGENTS_MACHINE=machine))
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)
        return result.stdout + result.stderr

    def test_all_targets(self):
        self.cli()
        self.assertEqual(self.cli("--check").count("up to date"), 5)
        self.assertNotIn("Pi sessions", self.out.read_text())
        self.assertIn("Pi sessions", (self.root / "generated/pi/AGENTS.md").read_text())

    def test_missing(self):
        self.assertIn("missing", self.cli("--check", "codex", ok=False))
        self.assertFalse(self.out.exists())

    def test_drift_is_read_only(self):
        self.cli("codex")
        self.out.write_text("edited\n")
        self.assertIn("-edited", self.cli("--check", "codex", ok=False))
        self.assertEqual(self.out.read_text(), "edited\n")

    def test_machine(self):
        self.cli("codex", machine="ci")
        self.assertIn("non-interactively", self.out.read_text())
        self.assertIn("unknown machine", self.cli(machine="unknown", ok=False))

    def test_symlink(self):
        self.out.parent.mkdir(parents=True)
        self.out.symlink_to(self.recipe)
        self.assertIn("refusing symlink", self.cli("codex", ok=False))
        self.assertTrue(self.out.is_symlink())

    def test_escape(self):
        self.recipe.write_text(self.recipe.read_text().replace("generated/codex", "generated/.."))
        self.assertIn("outside allowed", self.cli("codex", ok=False))
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_cycle(self):
        self.recipe.write_text(self.recipe.read_text().replace("coding.md", "@common"))
        self.assertIn("cyclic group", self.cli("codex", ok=False))
