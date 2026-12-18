import os, sys, unittest, asyncio, math
from unittest.mock import patch
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "real-world-map-builder/scripts")
)
import streetview as g, streetfree as f


class Street(unittest.TestCase):
    def test_missing(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(
            g, "build_opener"
        ) as op:
            with self.assertRaisesRegex(g.Failure, "KEY_MISSING"):
                g.inspect_view(0, 0, 0)
            op.assert_not_called()

    def test_invalid(self):
        for v in [91, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                g.link(v, 0, 0, 0, 60)

    def test_denied(self):
        for e in [
            "ZERO_RESULTS",
            "REQUEST_DENIED",
            "OVER_QUERY_LIMIT",
            "UNKNOWN_ERROR",
        ]:
            with patch.object(g, "request", return_value=dict(status=e)) as fn:
                with self.assertRaisesRegex(g.Failure, e):
                    g.inspect_view(0, 0, 0, view=True)
                self.assertEqual(fn.call_count, 1)

    def test_distance(self):
        with patch.object(
            g,
            "request",
            return_value=dict(status="OK", pano_id="x", location=dict(lat=1, lng=0)),
        ) as fn:
            with self.assertRaisesRegex(g.Failure, "TOO_FAR"):
                g.inspect_view(0, 0, 0, view=True)
            self.assertEqual(fn.call_count, 1)

    def test_async(self):
        with patch.object(
            g,
            "request",
            side_effect=[
                dict(status="OK", pano_id="x", location=dict(lat=0, lng=0)),
                b"demo",
            ],
        ) as fn:
            meta, data = asyncio.run(g.background(0, 0, 90, view=True))
            self.assertEqual(data, b"demo")
            self.assertEqual(fn.call_args.args[0]["pano"], "x")
            self.assertFalse(meta["subject_verified"])

    def test_only_free(self):
        with patch.object(
            f, "fetch", return_value={"features": []}
        ) as fn, patch.object(g, "request") as api:
            r = f.query(13, 100)
            self.assertEqual(r["status"], "NO_MATCH")
            self.assertTrue(
                fn.call_args.args[0].startswith("https://api.panoramax.xyz/")
            )
            api.assert_not_called()

    def test_network(self):
        with patch.object(f, "fetch", side_effect=OSError):
            self.assertEqual(f.query(13, 100)["status"], "SEARCH_FAILED")

    def test_block(self):
        with self.assertRaises(ValueError):
            f.fetch("https://example.org/test.jpg", True)

    def test_local(self):
        import pano_local as l
        import numpy as np

        grid = np.zeros((256, 512, 3), np.uint8)
        grid[:, :, 0] = np.arange(512) // 2
        grid[:, :, 1] = np.arange(256)[:, None]
        for angle, x in [(0, 128), (90, 192), (270, 64)]:
            p = l.frame(grid, angle, 0, 70, 101)[50, 50]
            self.assertLessEqual(abs(int(p[0]) - x), 1)
            self.assertLessEqual(abs(int(p[1]) - 128), 1)
        with self.assertRaises(ValueError):
            l.frame(grid[:128], 0, 0, 60, 101)
