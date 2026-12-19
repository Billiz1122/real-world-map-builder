import json
import subprocess
import sys
import unittest
from pathlib import Path

scripts = Path(__file__).resolve().parents[1]/"real-world-map-builder/scripts"
sys.path.insert(0,str(scripts))
import details
from shapely import box

class QualityTests(unittest.TestCase):
    def profile(self,*args):
        return json.loads(subprocess.check_output([sys.executable,scripts/"rwm.py","quality",*args]))

    def test_implicit_high(self):
        self.assertEqual(self.profile(), self.profile("--quality","high"))
        self.assertEqual(self.profile()["quality"],"high")

    def test_presets(self):
        h,m,l=[self.profile("--quality",key) for key in ("high","medium","low")]
        for k in ("scan","pixels_per_m","sources","segments","texture_passes"):
            self.assertGreater(h[k],m[k])
            self.assertGreater(m[k],l[k])

    def test_fixture_locations(self):
        nodes={0:dict(x=0,tags={"highway":"street_lamp"}),1:dict(x=9,tags={"amenity":"bench"}),2:dict(x=1,tags={"barrier":"bollard"})}
        for name,num in [("high",2),("medium",1),("low",0)]:
            batches={}
            c=details.fixtures(nodes,lambda n:(n["x"],0),box(-2,-2,2,2),batches,128,lambda t:0,name)
            self.assertEqual(sum(c.values()),num)
            self.assertNotIn("bench",c)
            for vs,fs in batches.values():
                self.assertTrue(all(0<=i<len(vs) for face in fs for i in face))

