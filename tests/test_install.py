import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
src = root / "real-world-map-builder"
sys.path.insert(0, str(src / "scripts"))
import bootstrap


class SetupTests(unittest.TestCase):
    def test_plugin_contents(self):
        market = json.loads((root / ".agents/plugins/marketplace.json").read_text())
        entry = market["plugins"][0]
        plugin = root / entry["source"]["path"]
        for path in ("plugin.json", ".codex-plugin/plugin.json"):
            manifest = json.loads((plugin / path).read_text())
            self.assertEqual(manifest["name"], entry["name"])
            self.assertEqual(manifest["version"], "4.2.1")
        self.assertEqual(bootstrap.files(src), bootstrap.files(plugin / "skills" / src.name))

    def test_copy_rerun_and_upgrade(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / "skills" / src.name
            bootstrap.put(target, False)
            self.assertFalse(bootstrap.check_target(target, False))
            (target / "local.txt").write_text("keep")
            with self.assertRaises(RuntimeError):
                bootstrap.put(target, False)
            bootstrap.put(target, True)
            saved = list((Path(folder) / "rwm-backups").glob("*/local.txt"))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].read_text(), "keep")

    def test_refuse_non_skill(self):
        with TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):
                bootstrap.check_target(Path(folder), True)

    def test_prefer_explicit_blender(self):
        with TemporaryDirectory() as folder, patch.object(bootstrap, "probe", return_value=True):
            path = Path(folder) / "custom blender.exe"
            self.assertEqual(bootstrap.blender(Path(folder), path, None), str(path.resolve()))

    def test_no_fallback_on_bad_explicit_path(self):
        with TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):
                bootstrap.blender(Path(folder), Path(folder) / "missing", None)
