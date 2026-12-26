import json
import os
import unittest
from unittest.mock import patch

from nebius_diagnostics import diagnose, diagnose_bone, request_guidance, synthetic_rig


class DiagnosticTests(unittest.TestCase):
    def test_synthetic(self):
        report = diagnose(synthetic_rig())
        self.assertEqual(report["bone_count"], 5)
        self.assertEqual(len(report["flagged"]), 3)
        self.assertEqual(report["flagged"][0]["severity"], "High")
        self.assertEqual(report["flagged"][1]["fault"], "Potential unusually short bone")
        self.assertEqual(report["flagged"][2]["fault"], "Empty armature")

    def test_length_threshold(self):
        self.assertEqual(diagnose_bone("b", 0.000001, "a")["severity"], "High")
        self.assertEqual(diagnose_bone("b", 2.0, "a")["severity"], "None")
        self.assertEqual(diagnose_bone("b", float("nan"), "a")["severity"], "High")

    def test_relative_length(self):
        self.assertEqual(diagnose_bone("b", 0.05, "a", 2.0)["severity"], "Review")
        self.assertEqual(diagnose_bone("b", 0.2, "a", 2.0)["severity"], "None")
        self.assertEqual(diagnose_bone("b", 0.05, "a")["severity"], "None")

    def test_single_bone_no_relative_baseline(self):
        report = diagnose({"source": "fixture", "synthetic": True, "armatures": [
            {"name": "small", "bones": [{"name": "b", "length": 0.01}]},
            {"name": "large", "bones": [{"name": str(i), "length": 2.0} for i in range(3)]},
        ]})
        self.assertEqual(report["flagged"], [])
        self.assertIn("Not assessed", report["findings"][0]["relative_check"])

    def test_reference_positions(self):
        def rig(bones):
            return {"source": "fixture", "synthetic": True, "armatures": [{"name": "A", "bones": bones}]}
        original = {"name": "B", "length": 2., "head": [0, 0, 0], "tail": [0, 0, 2]}
        moved = {**original, "head": [1, 0, 0], "tail": [1, 0, 2]}
        new = {**original, "name": "New"}
        unchanged = diagnose(rig([original]), rig([original]))
        self.assertFalse(unchanged["flagged"])
        report = diagnose(rig([moved, new]), rig([original]))
        self.assertEqual(len(report["flagged"]), 2)
        self.assertEqual(report["flagged"][0]["endpoint_displacement"], 1.)
        self.assertIn("position unknown", report["flagged"][1]["fault"])

    def test_world_reference_positions(self):
        def rig(bone):
            return {"source": "fixture", "synthetic": True, "armatures": [{"name": "A", "bones": [bone]}]}
        original = {"name": "B", "length": 2., "head": [0, 0, 0], "tail": [0, 0, 2],
                    "world_head": [0, 0, 0], "world_tail": [0, 0, 2]}
        moved = {**original, "world_head": [3, 0, 0], "world_tail": [3, 0, 2]}
        report = diagnose(rig(moved), rig(original))
        self.assertEqual(report["flagged"][0]["coordinate_space"], "world")

    def test_missing_key(self):
        with patch.dict(os.environ, {"NEBIUS_API_KEY": ""}):
            self.assertIn("Unavailable", request_guidance(diagnose(synthetic_rig()))["ai_status"])

    def test_mock_api(self):
        report = diagnose(synthetic_rig())
        response = {"model": "mock", "choices": [{"message": {"content": "Inspect the test bone."}}], "usage": {"total_tokens": 42}}
        with patch.dict(os.environ, {"NEBIUS_API_KEY": "mock-key"}), patch("nebius_diagnostics.urlopen") as url:
            url.return_value.__enter__.return_value.read.return_value = json.dumps(response)
            result = request_guidance(report)
            self.assertEqual(result["ai_status"], "Nebius response received")
            self.assertEqual(result["usage"]["total_tokens"], 42)
            req = url.call_args.args[0]
            payload = json.loads(req.data)
            self.assertIn("Left_Arm", payload["messages"][1]["content"])
            self.assertNotIn("Right_Arm", payload["messages"][1]["content"])


if __name__ == "__main__":
    unittest.main()
