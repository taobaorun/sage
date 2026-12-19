"""Exercise size selection and the real FFmpeg export path."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from deliver import targets  # noqa: E402


def streams(path):
    data = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path])
    return json.loads(data)["streams"]


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.output = self.folder / "film test.mp4"

    def test_choices(self):
        landscape = (3840, 2160)
        self.assertEqual(list(targets(self.output, None, landscape)), [(1920, 1080)])
        sizes = ["4K", "2160p", "1440P", "1080", "FHD", "720p", "960×540"]
        outputs = targets(self.output, sizes, landscape)
        self.assertEqual(list(outputs), [(3840, 2160), (2560, 1440), (1920, 1080),
                                         (1280, 720), (960, 540)])
        self.assertEqual(outputs[landscape].name, "film test-3840x2160.mp4")
        vertical = targets(self.output, ["uhd", "1080p"], (2160, 3840))
        self.assertEqual(list(vertical), [(2160, 3840), (1080, 1920)])
        custom = targets(self.output, ["1080x1350"], (2160, 2700))
        self.assertEqual(custom[(1080, 1350)], self.output)

    def test_no_unrequested_resize_or_overwrite(self):
        for size in ("4k", "9:16", "720x1280", "2k", "0x0", "848x477"):
            with self.subTest(size=size), self.assertRaises(ValueError):
                targets(self.output, [size], (1280, 720))
        self.assertIn((3840, 2160), targets(self.output, ["4K"], (1280, 720), allow_upscale=True))
        prior = self.folder / "film test-1280x720.mp4"
        prior.write_bytes(b"prior version")
        with self.assertRaises(ValueError):
            targets(self.output, ["1080p", "720p"], (1920, 1080))
        self.assertEqual(prior.read_bytes(), b"prior version")
        self.assertFalse((self.folder / "film test-1920x1080.mp4").exists())

    def test_4k_portrait_and_repeated_flags(self):
        src = self.folder / "portrait.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=s=2160x3840:r=24:d=0.125", "-c:v", "libx264", src], check=True)
        cmd = [sys.executable, SCRIPTS / "deliver.py", src, self.output]
        subprocess.run([*cmd, "--resolution", "4K", "--resolution", "1080", "2160p"],
                       check=True, stdout=subprocess.PIPE)
        for size in [(2160, 3840), (1080, 1920)]:
            out = self.folder / f"film test-{size[0]}x{size[1]}.mp4"
            v, = streams(out)
            self.assertEqual((v["width"], v["height"]), size)
            self.assertEqual((v["nb_frames"], v["avg_frame_rate"]), ("3", "24/1"))
        self.assertEqual(len(list(self.folder.glob("film test*.mp4"))), 2)

    def test_original_size_is_retained_without_new_selection(self):
        src = self.folder / "small.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=s=320x180:r=25:d=0.12", "-c:v", "libx264", src], check=True)
        cmd = [sys.executable, SCRIPTS / "deliver.py", src, self.output]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
        v, = streams(self.output)
        self.assertEqual((v["width"], v["height"], v["nb_frames"]), (320, 180, "3"))

    def test_batch_keeps_audio_and_timing(self):
        src = self.folder / "master.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "testsrc2=s=320x180:r=30:d=0.5", "-f", "lavfi", "-i",
                        "sine=frequency=500:sample_rate=48000:duration=0.5",
                        "-c:v", "libx264", "-c:a", "aac", src], check=True)
        cmd = [sys.executable, SCRIPTS / "deliver.py", src, self.output, "--resolution"]
        subprocess.run([*cmd, "256x144", "160x90"], check=True, stdout=subprocess.PIPE)
        for w, h in [(256, 144), (160, 90)]:
            out = self.folder / f"film test-{w}x{h}.mp4"
            v, a = streams(out)
            self.assertEqual((v["width"], v["height"], v["nb_frames"]), (w, h, "15"))
            self.assertEqual((v["avg_frame_rate"], a["codec_name"]), ("30/1", "aac"))
            self.assertEqual((float(v["duration"]), float(a["duration"])), (.5, .5))
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", out, "-f", "null", "-"],
                           check=True)
        subprocess.run([*cmd, "160x90", "--mute"], check=True, stdout=subprocess.PIPE)
        self.assertEqual([s["codec_type"] for s in streams(self.output)], ["video"])


if __name__ == "__main__":
    unittest.main()
