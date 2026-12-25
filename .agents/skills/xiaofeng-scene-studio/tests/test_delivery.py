"""Exercise the actual comparison template and offline verifier together."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "references/scene-reconstruction/scripts"))
from comparison_page import build, render
from delivery_check import check


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.page = self.root / "review.html"
        shot = dict(camera="Main", frame=1, signature={"type": "PERSP"}, resolution=[8, 8])
        for label, gray in (("before", 80), ("after", 110)):
            path = self.root / (label + ".png")
            Image.new("RGB", (8, 8), (gray, gray, gray)).save(path)
            shot[label] = dict(file=path.name, sha256=sha256(path.read_bytes()).hexdigest(), exposure=0)
        manifest = self.root / "shots.json"
        manifest.write_text(json.dumps(dict(source={"blend": "model.blend"}, engine="fixture",
                                            samples=1, shots=[shot])), encoding="utf-8")
        self.book = build(manifest)

    def verify(self, text):
        self.page.write_text(text, encoding="utf-8")
        return check(self.root, {"files": [{"file": self.page.name, "kind": "comparison"}]})

    def test_protect_rgb_and_recheck(self):
        manifest=self.root/"shots.json"
        obj=json.loads(manifest.read_text(encoding="utf-8"))
        for label,color in (("before",(255,0,0)),("after",(0,76,0))):
            path=self.root/(label+".png")
            Image.new("RGB",(8,8),color).save(path)
            obj["shots"][0][label]["sha256"]=sha256(path.read_bytes()).hexdigest()
        manifest.write_text(json.dumps(obj),encoding="utf-8")
        book=build(manifest,regions={"Main":{"wall":dict(goal="protect",box=[0,0,1,1])}})
        region=book["shots"][0]["regions"]["wall"]
        self.assertFalse(region["pass"])
        self.assertEqual(region["mae"],0)
        self.assertEqual(region["rgb_peak"],255)
        self.assertAlmostEqual(region["rgb_mae"],331/3)
        self.assertFalse(self.verify(render(book))["issues"])
        region["rgb_peak"]=0
        self.assertIn("region mismatch",str(self.verify(render(book))["issues"]))

    def test_mask_outside(self):
        from image_compare import compare
        a=Image.new("RGB",(8,8),(255,0,0))
        b=a.copy()
        b.putpixel((2,2),(0,76,0))
        spec=dict(goal="protect",box=[0,0,1,1],exclude_polygon=[[.1,.1],[.55,.1],[.55,.55],[.1,.55]])
        self.assertTrue(compare(a,b,{"wall":spec})["pass"])
        b.putpixel((6,6),(0,76,0))
        self.assertFalse(compare(a,b,{"wall":spec})["pass"])
        with self.assertRaises(ValueError):
            compare(a,b,{"wall":dict(spec,exclude_polygon=[[0,0],[1,0],[1,1],[0,1]])})
        book=build(self.root/"shots.json",regions={"Main":{"wall":spec}})
        self.assertFalse(self.verify(render(book))["issues"])

    def test_return_view(self):
        from pinhole import Camera, project_landmarks
        cams={"入口": Camera(800,600,400,0,(0,-5,1)),
              "北窗": Camera(800,600,400,0,(0,5,1),yaw_deg=180)}
        pts={"东梯":(2,0,1),"南毯":(0,-2,0),"柜台":(0,0,1),"室外":(0,7,1)}
        r=project_landmarks(cams,pts,{"入口":{"东梯":(560,300)},"北窗":{"东梯":(560,300)}})
        self.assertEqual(r["入口"]["东梯"]["error_px"],0)
        self.assertAlmostEqual(r["北窗"]["东梯"]["error_px"],320)
        self.assertLess(r["入口"]["南毯"]["depth"],r["入口"]["柜台"]["depth"])
        self.assertGreater(r["北窗"]["南毯"]["depth"],r["北窗"]["柜台"]["depth"])
        self.assertEqual(r["北窗"]["室外"]["position"],"behind")
        with self.assertRaises(ValueError):
            project_landmarks(cams,pts,{"入口":{"不明物件":(1,1)}})

    def test_round_trip(self):
        report = self.verify(render(self.book))
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["files"][self.page.name]["embedded"], 2)

    def test_digest_mismatch(self):
        self.book["shots"][0]["after"]["sha256"] = "0" * 64
        self.assertIn("digest mismatch", str(self.verify(render(self.book))["issues"]))

    def test_region_mismatch(self):
        self.book["shots"][0]["regions"]["全图"]["mae"] += 1
        self.assertIn("region mismatch", str(self.verify(render(self.book))["issues"]))

    def test_wrong_template(self):
        self.assertTrue(self.verify("<html></html>")["issues"])

    def test_legacy_cards(self):
        page = ('<html><title>Blender A/B 试拍对照</title><h1 id="title"></h1>'
                '<div id="meta"></div><main id="shots"></main><script>const book = '
                + json.dumps(self.book) + '; for (const shot of book.shots) {}</script></html>')
        self.assertEqual(self.verify(page)["files"][self.page.name]["embedded"], 2)
