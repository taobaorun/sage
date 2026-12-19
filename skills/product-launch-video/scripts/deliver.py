"""Make matching H.264/SDR renditions from one master. Requires ffmpeg and ffprobe."""
import argparse
import json
from pathlib import Path
import re
import subprocess


SIZES = {"720": 720, "1080": 1080, "1440": 1440, "2160": 2160,
         "hd": 720, "fhd": 1080, "qhd": 1440, "uhd": 2160, "4k": 2160}


def output_options(parser, default='1080p'):
    parser.add_argument("output", type=Path, help="New .mp4 path. Multiple sizes add -WIDTHxHEIGHT.")
    parser.add_argument("--resolution", nargs="+", action="extend", metavar="SIZE",
                        help=f"720p, 1080p, 1440p, 4K/2160p or WIDTHxHEIGHT. Default {default}.")
    parser.add_argument("--mute", action="store_true", help="Omit audio streams.")


def targets(output, requests, source, *, allow_upscale=False):
    """Resolve geometry and all collisions before starting an expensive render."""
    if output.suffix.lower() != ".mp4":
        raise ValueError("Output must end in .mp4")
    sw, sh = source
    sizes = []
    for token in requests or ["1080p"]:
        name = token.strip().lower().replace("×", "x")
        if name.endswith("p") and name[:-1].isdigit():
            name = name[:-1]
        if name in SIZES:
            short = SIZES[name]
            w, h = (n * short // min(sw, sh) for n in source)
        elif re.fullmatch(r"[0-9]+x[0-9]+", name):
            w, h = map(int, name.split("x"))
        else:
            raise ValueError(f"Unknown resolution {token!r}. Use 720p, 1080p, 1440p, 4K or WIDTHxHEIGHT.")
        if min(w, h) < 2 or w % 2 or h % 2 or w * sh != h * sw:
            raise ValueError(f"{token} must use even dimensions and match the {sw}x{sh} composition. "
                             "Recompose the source to change aspect ratio.")
        if w > sw and not allow_upscale:
            raise ValueError(f"{w}x{h} exceeds the {sw}x{sh} master. Render the source at that size "
                             "or explicitly choose --allow-upscale for an interpolated copy.")
        if (w, h) not in sizes:
            sizes.append((w, h))
    paths = {}
    for w, h in sizes:
        path = output if len(sizes) == 1 else output.with_name(f"{output.stem}-{w}x{h}.mp4")
        if path.exists() or path.is_symlink():
            raise ValueError(f"Output already exists: {path}")
        paths[w, h] = path.absolute()
    return paths


def encoders(paths, audio_input, *, copy_aac=False, rgb_graphics=False):
    # Map from the original stream for each size to avoid serial generation loss.
    args = []
    for (w, h), path in paths.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        scale = f"scale={w}:{h}:flags=lanczos"
        if rgb_graphics:
            scale += ":out_color_matrix=bt709"
            scale += ",setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709"
        args += ["-map", "0:V:0", "-vf", scale + ",setsar=1",
                 "-fps_mode", "passthrough", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                 "-preset", "fast", "-crf", "16", "-threads:v", "4"]
        if audio_input is not None:
            args += ["-map", f"{audio_input}:a:0?"]
            args += ["-c:a", "copy"] if copy_aac else ["-c:a", "aac", "-b:a", "160k"]
        args += ["-movflags", "+faststart", str(path)]
    return args


def master_info(path):
    raw = subprocess.check_output(["ffprobe", "-v", "error",
                                   "-show_streams", "-of", "json", str(path)])
    streams = json.loads(raw)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    if video is None:
        raise ValueError("No video stream")
    audio = next((s.get("codec_name") for s in streams if s["codec_type"] == "audio"), None)
    if video.get("sample_aspect_ratio", "1:1") not in ("1:1", "0:1"):
        raise ValueError("Use a square-pixel master")
    if video.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        raise ValueError("HDR needs a separate color-managed export")
    rotation = next((side["rotation"] for side in video.get("side_data_list", [])
                     if "rotation" in side), 0)
    if rotation % 90:
        raise ValueError("Bake non-right-angle rotation into the composition first")
    w, h = video["width"], video["height"]
    return ((h, w) if rotation % 180 else (w, h)), audio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    output_options(parser, "source size")
    parser.add_argument("--allow-upscale", action="store_true",
                        help="Permit interpolated pixels above the source dimensions.")
    args = parser.parse_args()
    try:
        master = args.master.resolve(strict=True)
        source, audio = master_info(master)
        sizes = args.resolution or [f'{source[0]}x{source[1]}']
        paths = targets(args.output, sizes, source, allow_upscale=args.allow_upscale)
        if any(w > source[0] for w, _ in paths):
            print(f"Upscaling from {source[0]}x{source[1]}. Larger renditions are interpolated.", flush=True)
        subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-i", str(master),
                        *encoders(paths, None if args.mute else 0, copy_aac=audio == "aac")], check=True)
        for (w, h), path in paths.items():
            print(f"{w}x{h}  {path}")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
