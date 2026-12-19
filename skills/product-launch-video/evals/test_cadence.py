"""Run with python3 skills/product-launch-video/evals/test_cadence.py."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "cadence.py"


class CadenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.clip = Path(folder.name) / "mixed rates.mkv"
        # A 60 Hz composite. Left alternates at 24 Hz, right at 60 Hz, bottom is static.
        source = ("nullsrc=s=96x96:r=60:d=2,"
                  "geq=lum='if(gte(Y,64),60,16+180*mod(if(lt(X,48),floor(N*2/5),N),2))'"
                  ":cb=128:cr=128")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source,
                        "-c:v", "ffv1", cls.clip], check=True)

    def check_region(self, x, y, width, height, start=0, end=2):
        cmd = [sys.executable, SCRIPT, self.clip, "--start", start, "--end", end,
               "--roi", x, y, width, height]
        out = subprocess.check_output(list(map(str, cmd)), stderr=subprocess.PIPE)
        return json.loads(out)

    def test_slow_layer_inside_smooth_composite(self):
        slow = self.check_region(0, 0, 48, 64)
        full = self.check_region(0, 0, 96, 96)
        self.assertEqual(slow["frames"], 120)
        self.assertAlmostEqual(slow["changes_per_second"], 24, delta=0.5)
        self.assertEqual(set(slow["interval_frames_histogram"]), {"2", "3"})
        self.assertAlmostEqual(full["changes_per_second"], 60, delta=0.1)
        self.assertFalse(full["longest_near_holds"])

    def test_static_half_open_interval(self):
        still = self.check_region(0, 64, 96, 32, 0.5, 1)
        self.assertEqual(still["frames"], 30)
        self.assertEqual(still["first_s"], 0.5)
        self.assertLess(still["last_s"], 1)
        self.assertEqual(still["changes_per_second"], 0)
        self.assertEqual(still["longest_near_holds"][0]["frames"], 30)

    def test_invalid_windows_or_regions(self):
        for values in [(0, 0, 100, 96), (0, 0, 96, 96, 1, 1), (0, 0, 96, 96, 3, 4)]:
            with self.assertRaises(subprocess.CalledProcessError):
                self.check_region(*values)


if __name__ == "__main__":
    unittest.main()
