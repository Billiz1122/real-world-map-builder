import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"real-world-map-builder/scripts"))
from game_profiles import profile


class GameProfiles(unittest.TestCase):
    def test_standard(self):
        self.assertEqual(profile("roblox","standard")["max_triangles"],18000)
        self.assertEqual(profile("roblox","standard")["texture"],2048)

    def test_mobile(self):
        for target in ("unity","godot","unreal","roblox"):
            config=profile(target,"mobile")
            self.assertEqual(config["max_triangles"],10000)
            self.assertEqual(config["texture"],1024)

    def test_budget(self):
        with self.assertRaises(ValueError):
            profile("roblox","standard",20001)
        with self.assertRaises(ValueError):
            profile("custom","standard")
        with self.assertRaises(ValueError):
            profile("godot","standard",ratio=0)
        self.assertEqual(profile("custom","standard",34000,1,512)["ratio"],1)
