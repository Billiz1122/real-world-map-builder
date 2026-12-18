import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
skill = repo / "real-world-map-builder"
cli = skill / "scripts/rwm.py"


class PortableTest(unittest.TestCase):
    def test_local_config(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, RWM_CONFIG=str(Path(d) / "empty.json"), RWM_HOME=d)
            result = json.loads(
                subprocess.check_output([sys.executable, cli, "doctor"], env=env)
            )
            self.assertEqual(Path(result["model_root"]), Path(d) / "models")
            self.assertTrue(1 <= result["profile"]["threads"] <= 12)
            self.assertFalse(any(result["weights_present"].values()))

    def test_scan_needs_overlap(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(
                [sys.executable, cli, "scan", d, Path(d) / "empty"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("overlapping", r.stderr)

    def test_calibration_fixture(self):
        d = skill / "references"
        job = json.loads((d / "example.json").read_text())
        self.assertTrue(all((d / v["image"]).is_file() for v in job["views"]))
        held = {i for i, v in enumerate(job["views"]) if v.get("holdout")}
        self.assertTrue(held)
        for obj in job["parts"].values():
            for ids in obj.get("paint", {}).values():
                self.assertFalse(held.intersection(ids))

    def test_syntax(self):
        for f in repo.rglob("*.py"):
            compile(f.read_text(encoding="utf-8-sig"), str(f), "exec")


if __name__ == "__main__":
    unittest.main()
