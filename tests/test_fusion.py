import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1] / "real-world-map-builder"
sys.path.insert(0,str(root/"scripts"))
import fusion


class FusionTests(unittest.TestCase):
    def setUp(self):
        self.job=json.loads((root/"references/example45.json").read_text())
        self.xy=np.array([[1,3],[9,3],[9,7],[1,7]],float)
        self.layer=self.job["fusion"]["satellite"]
        self.shape=(320,480)
        self.uv=fusion.pixels(self.xy,self.layer,self.shape)

    def test_roundtrip(self):
        np.testing.assert_allclose(fusion.metric(self.uv,self.layer,self.shape), self.xy)
        self.assertAlmostEqual(fusion.overlap(self.xy,self.xy),1)

    def test_map_rotation(self):
        angle=.6
        pts=self.xy@np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
        np.testing.assert_allclose(fusion.rectangle(pts[::-1],pts),pts,atol=1e-5)

    def test_rectification(self):
        image=np.zeros(self.shape,np.uint8)
        image[150:160,245:255]=255
        points=np.vstack([self.xy,[5,5],[4,6]])
        uv=fusion.pixels(points,self.layer,self.shape)+[10,-5]
        layer=dict(self.layer,controls=np.column_stack([points,uv]).tolist())
        registered,_=fusion.register(image,layer)
        self.assertEqual(registered[160,240],255)
        layer["controls"][-1][-1]+=50
        with self.assertRaises(ValueError):
            fusion.register(image,layer)

    def test_no_borrowed_roof(self):
        with TemporaryDirectory() as d:
            def read(path,mode=1):
                if path=="roof45.png":
                    return np.zeros((*self.shape,3),np.uint8)
                return cv.imdecode(np.fromfile(root/"references"/path,np.uint8),mode)
            out=Path(d)
            fusion.prepare(self.job,root,read,lambda _: self.xy,out)
            self.assertEqual(len(self.job["views"]),3)
            self.assertNotIn("roof",self.job["parts"]["House"]["paint"])
            self.assertFalse(json.loads((out/"fusion.json").read_text())["House"]["roof_used"])

    def test_match_and_mask(self):
        arr=cv.imdecode(np.fromfile(root/"references/roof45.png",np.uint8),1)
        self.assertGreater(fusion.match(arr,self.uv)[1],.95)
        self.assertIsNone(fusion.match(arr,self.uv,np.zeros(self.shape,np.uint8))[0])

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            fusion.pixels(self.xy,dict(self.layer,mpp=0),self.shape)
        with self.assertRaises(ValueError):
            fusion.rectangle([[1,2],[2,3],[3,4]])
