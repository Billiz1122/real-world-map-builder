from pathlib import Path
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"real-world-map-builder/scripts"))
import surfaces
import zones


class SceneTests(unittest.TestCase):
    def test_blue_is_not_water(self):
        self.assertEqual(surfaces.classify("Blue_Pedestal","Blue")["material"],"unknown")
        self.assertEqual(surfaces.classify("Window","BlueGlass")["material"],"glass")

    def test_water(self):
        row=surfaces.classify("Marine",review=dict(kind="water_effect",material="water",
                                confidence="high",evidence="user marked this region"))
        self.assertEqual(row["water_mode"],"decorative_mesh")
        self.assertIsNone(row["roblox"])
        self.assertEqual(surfaces.classify("Water_1")["water_mode"],"terrain_candidate")
        self.assertEqual(surfaces.classify("WaveFoam")["material"],"foam")

    def test_material_tags(self):
        self.assertEqual(surfaces.classify("Building_3",tags={"building:material":"wood"})["roblox"],"Wood")
        self.assertEqual(surfaces.classify("SteelRailing")["material"],"steel")
        self.assertEqual(surfaces.classify("หิน")["material"],"stone")
        self.assertEqual(surfaces.classify("Steel_Wood")["material"],"unknown")
        with self.assertRaises(ValueError):
            surfaces.classify("block",review={"material":"water"})

    def test_zones(self):
        data={str(i):dict(triangles=10+i%4,bounds=[i,0,0,i+1,1,1]) for i in range(100)}
        result=zones.partition(data,70,5,4)
        self.assertEqual(sorted(sum(result,[])),sorted(data))
        self.assertEqual(result,zones.partition(dict(reversed(list(data.items()))),70,5,4))
        for group in result:
            self.assertLessEqual(len(group),5)
            self.assertLessEqual(sum(data[k]["triangles"] for k in group),70)
            self.assertLessEqual(max(map(int,group))-min(map(int,group)),4)

    def test_coincident_meshes(self):
        data={str(i):dict(triangles=5,bounds=[0]*6) for i in range(30)}
        self.assertTrue(all(len(g)<=3 for g in zones.partition(data,15,10,5)))
        with self.assertRaises(ValueError):
            zones.partition(data,4,10,5)
