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
