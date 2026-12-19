import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "real-world-map-builder/scripts"))
import camera
import multiview as m
import provenance
import streetshots as shots


class Views(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.row = dict(author="A", license="CC-BY-4.0",
                        license_url="https://creativecommons.org/licenses/by/4.0/",
                        lat=.0001, lon=0, url="https://example.org/image.jpg")

    def test_exclude_unclear(self):
        for changes in [dict(author=""), dict(license="CC-BY-NC-4.0"),
                        dict(license_url="https://example.org"), dict(lat=1)]:
            self.assertFalse(list(m.order([dict(self.row, **changes)], 0, 0, 100)))

    def test_sectors(self):
        rows = [self.row, dict(self.row, lat=.0002), dict(self.row, lat=-.0003)]
        ranked = list(m.order(rows, 0, 0, 100))
        self.assertEqual([r["bearing"] for r in ranked], [0, 180, 0])

    def test_review_and_integrity(self):
        img = cv.imencode(".jpg", np.zeros((200, 200, 3), np.uint8))[1].tobytes()
        report = dict(status="FOUND", photos=[self.row, self.row], google_maps_link="link")
        folder = self.root / "candidates"
        with patch.object(m.streetfree, "query", return_value=report), patch.object(
                m, "commons", side_effect=OSError), patch.object(m.streetfree, "fetch", return_value=img):
            self.assertEqual(m.discover(0, 0, folder, 100, 5), 0)
        self.assertEqual(json.loads((folder / "views.json").read_text())["duplicates"], 1)
        m.select(folder, self.root / "chosen", [0])
        (folder / "view00.jpg").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            m.select(folder, self.root / "bad", [0])

    def test_offline_camera(self):
        rows = []
        for i, lat in enumerate([.0002, -.0002, -.0002]):
            name = f"p{i}.png"
            img = np.full((128, 256, 3), i*50, np.uint8)
            (self.root / name).write_bytes(cv.imencode(".png", img)[1].tobytes())
            rows.append(dict(self.row, file=name, lat=lat, heading=0))
        manifest = self.root / "p.json"
        manifest.write_text(json.dumps(dict(target=[0, 0], candidates=rows)))
        out = self.root / "out"
        with patch("socket.socket", side_effect=AssertionError):
            self.assertEqual(camera.shoot(manifest, out, 128, 90, 0), 2)
        data = json.loads((out / "CREDITS.json").read_text())["photos"]
        self.assertEqual([v["yaw"] for v in data], [180, 0])
        self.assertAlmostEqual(data[0]["f"], 64)

    def test_google_dedup(self):
        meta = dict(status="OK", pano_id="p", location=dict(lat=.0002, lng=0))
        with patch.object(shots.api, "request", return_value=meta):
            views = list(shots.cameras(0, 0, 25, 8, 0, 75))
        self.assertEqual(len(views), 1)
        self.assertEqual(views[0]["heading"], 180)

    def test_grant_and_scope(self):
        path = self.root / "private.json"
        path.write_text("{}")
        with self.assertRaises(shots.api.Failure):
            shots.grant(path, 0, 0)
        data = dict(target=[0, 0], agreement="test fixture", expires="2099-01-01",
                    provider="Google Street View", storage=True, analysis=True, texture=True)
        path.write_text(json.dumps(data))
        out = self.root / "out"
        with patch.object(shots.api, "request", side_effect=[
                dict(status="OK", pano_id="x", location=dict(lat=.0002, lng=0)), b"fixture"]):
            self.assertEqual(shots.main(["0","0","--count","1","--allow-billing",
                                         "--grant",str(path),"--out",str(out)]), 0)
        with self.assertRaises(ValueError):
            provenance.carry([out / "street00.jpg"], self.root, ["photogrammetry"])

    def test_survey_history_and_roads(self):
        import survey
        import csv
        roads = self.root / "map.json"
        roads.write_text(json.dumps(dict(elements=[dict(id=4,type="way",tags=dict(highway="service"),
            geometry=[dict(lat=0,lon=-.001),dict(lat=0,lon=.001)])])))
        entries = []
        rng = np.random.default_rng(44)
        for year in (2022,2025):
            name = str(year)+".png"
            pano = rng.integers(0,256,(128,256,3),dtype=np.uint8)
            (self.root/name).write_bytes(cv.imencode(".png",pano)[1].tobytes())
            entries.append(dict(self.row, file=name, heading=90, date=str(year)))
        manifest = self.root/"local.json"
        manifest.write_text(json.dumps(dict(candidates=entries+entries[:1])))
        out = self.root/"survey"
        with patch("socket.socket",side_effect=AssertionError):
            result = survey.main(["0","0",str(out),"--radius","50","--roads",str(roads),
                                  "--local",str(manifest),"--size","64"])
        self.assertEqual(result,0)
        stats = json.loads((out/"summary.json").read_text())
        self.assertEqual((stats["images"],stats["positions"],stats["duplicates"]),(48,1,1))
        self.assertEqual(stats["google"],"UNCHECKED")
        with (out/"index.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({r["date"] for r in rows},{"2022","2025"})
        self.assertEqual({int(r["heading"]) for r in rows},set(range(0,360,45)))
        self.assertTrue(all((out/r["file"]).is_file() for r in rows))

    def test_city_boundary(self):
        import city
        from types import SimpleNamespace
        cells, sx, sy = city.grid(13, 100, 2, 1, 100)
        self.assertEqual([t["offset"][0] for t in cells], [-100,100])
        self.assertAlmostEqual((cells[1]["center"][1]-cells[0]["center"][1])*sx,200)
        way = dict(type="way", id=5, tags=dict(highway="service"),
                   geometry=[dict(lat=13, lon=99.999),dict(lat=13, lon=100.001)])
        args = SimpleNamespace(lat=13,lon=100,cols=2,rows=1,half=100)
        tiles = city.split(dict(elements=[way]),args,sx,sy)
        self.assertEqual([t[0]["id"] for t in tiles],[5,5])
