import unittest

from workflow_core.production.material_export_audit import audit


class MaterialExportAuditTest(unittest.TestCase):
    def test_missing_base_color_is_review(self):
        data = {
            "materials": [{"name": "leaf"}, {"name": "stone", "pbrMetallicRoughness": {"baseColorFactor": [0.2, 0.3, 0.4, 1]}}],
            "meshes": [{"primitives": [{"material": 0}]}, {"primitives": [{"material": 1}]}],
            "nodes": [{"name": "Leaf_A", "mesh": 0}, {"name": "Stone_A", "mesh": 1}],
        }
        result = audit(data)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["missingBaseColor"], ["leaf"])
        self.assertIn("Leaf_A", result["materials"][0]["usedByNodes"])

    def test_explicit_base_color_passes(self):
        data = {"materials": [{"name": "leaf", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}], "textures": [{}], "meshes": [], "nodes": []}
        result = audit(data)
        self.assertEqual(result["status"], "ok")


if __name__ == "__main__":
    unittest.main()
