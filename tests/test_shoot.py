"""Regression tests for screenshot segmentation."""
import base64
import runpy
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHOT = runpy.run_path(str(ROOT / "scripts/shoot.py"))


class FakeCDP:
    def __init__(self):
        self.clips = []

    def call(self, method, **params):
        self.clips.append(params["clip"])
        # The helper only needs decodable bytes. Include the clip origin so a
        # repeated first segment would be observable in the fake output.
        payload = f"segment-y={params['clip']['y']}".encode()
        return {"data": base64.b64encode(payload).decode()}


class ShootSegmentationTest(unittest.TestCase):
    def test_tall_page_is_split_without_reusing_first_segment(self):
        cdp = FakeCDP()
        with tempfile.TemporaryDirectory() as directory:
            paths = SHOT["capture_page"](cdp, Path(directory), "page-light", 390, 9000, 2)
            self.assertEqual(len(paths), 3)
            self.assertEqual([clip["y"] for clip in cdp.clips], [0, 4000, 8000])
            self.assertEqual([path.name for path in paths], [
                "page-light-part-001.png", "page-light-part-002.png", "page-light-part-003.png",
            ])
            self.assertEqual([path.read_bytes() for path in paths], [
                b"segment-y=0", b"segment-y=4000", b"segment-y=8000",
            ])
