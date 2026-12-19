"""Inspect local motion in a decoded shot. Needs ffmpeg and ffprobe, no Python dependencies."""

import argparse
import collections
import json
import math
from pathlib import Path
import re
import subprocess
import sys


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def measure(path, start, end, roi, threshold):
    probe = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                "stream=width,height,avg_frame_rate", "-of", "json", path)
    streams = json.loads(probe)["streams"]
    if not streams:
        raise ValueError("No video stream")
    stream = streams[0]
    width, height = stream["width"], stream["height"]
    x, y, w, h = roi or (0, 0, width, height)
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
        raise ValueError(f"Region must fit within encoded frame {width}x{height}")

    # Use source presentation times. Never resample time before measuring repeats.
    # YDIF compares consecutive decoded luma planes, including tiny compression changes.
    graph = ",".join([
        "setpts=PTS-STARTPTS", f"trim=start={start:f}:end={end:f}",
        f"crop={w}:{h}:{x}:{y}:exact=1", "format=yuv444p", "signalstats",
        "metadata=mode=print:key=lavfi.signalstats.YDIF:file=-",
    ])
    raw = run("ffmpeg", "-nostdin", "-loglevel", "error", "-xerror", "-noautorotate",
              "-t", f"{end:f}", "-i", path, "-map", "0:v:0", "-an", "-vf", graph,
              "-f", "null", "-")
    pairs = re.findall(r"pts_time:(\S+)\s+lavfi\.signalstats\.YDIF=(\S+)", raw)
    if len(pairs) < 2:
        raise ValueError("Need at least two decoded frames in [start, end)")
    times, diffs = zip(*[(float(t), float(d)) for t, d in pairs])
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("Non-increasing presentation timestamps")
    changes = [i for i in range(1, len(times)) if diffs[i] > threshold]
    gaps = collections.Counter(b - a for a, b in zip(changes, changes[1:]))
    holds = []
    for a, b in zip([0] + changes, changes + [len(times)]):
        if b - a >= 2:
            holds.append({"from_s": times[a], "through_s": times[b - 1], "frames": b - a})
    return {
        "encoded_size": [width, height], "stream_avg_fps": stream["avg_frame_rate"],
        "roi_xywh": [x, y, w, h], "threshold_y": threshold,
        "first_s": times[0], "last_s": times[-1], "frames": len(times),
        "changes_per_second": round(len(changes) / (times[-1] - times[0]), 2),
        "interval_frames_histogram": dict(sorted(gaps.items())),
        "longest_near_holds": sorted(holds, key=lambda item: -item["frames"])[:5],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--start", required=True, type=float, help="Start in seconds, inclusive")
    parser.add_argument("--end", required=True, type=float, help="End in seconds, exclusive")
    parser.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                        help="Pixel rectangle in the encoded frame, before rotation")
    parser.add_argument("--threshold", type=float, default=0.5,
                        help="Minimum mean absolute 8-bit luma difference for a change")
    args = parser.parse_args()
    if not all(map(math.isfinite, (args.start, args.end, args.threshold))) or not (
            0 <= args.start < args.end and 0 <= args.threshold < 255):
        parser.error("Provide finite 0 <= start < end and 0 <= threshold < 255")
    try:
        result = measure(args.video.resolve(strict=True), args.start, args.end,
                         args.roi, args.threshold)
    except subprocess.CalledProcessError as error:
        sys.exit(error.stderr.strip() or "Media analysis failed")
    except (ValueError, OSError) as error:
        sys.exit(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
