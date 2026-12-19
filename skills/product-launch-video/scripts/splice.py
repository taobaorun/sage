# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=2,<3", "pillow>=11,<14"]
# ///
"""An original 10 s motion study for the fictional sound editor Seam.
Run with uv run splice.py new-preview.mp4 --resolution 4k 1080p. Requires ffmpeg.
"""

import argparse
from functools import lru_cache
from math import ceil
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from deliver import encoders, output_options, targets


# One clock drives the score, edit, display, cursor and mix.
RATE, FPS, LENGTH = 48000, 60, 10
PLAY, GAP, PRESS, JOIN, REPLAY, OUTRO = 0.15, 1.6, 3.95, 4.85, 5.10, 7.40
PAPER, INK, RED, GRAY = (249, 247, 240), (29, 32, 34), (226, 63, 30), (103, 105, 101)
LAYOUTS = {'16:9': (1280, 720), '9:16': (720, 1280)}


def ease(t, a, b):
    u = min(1, max(0, (t - a) / (b - a)))
    return u**3 * (10 - 15*u + 6*u*u)


def mix(a, b, amount):
    return tuple(round(x + (y-x)*amount) for x, y in zip(a, b))


def tone(freq, seconds, decay=6):
    t = np.arange(round(RATE * seconds)) / RATE
    phase = 2 * np.pi * freq * t
    note = np.sin(phase) + .35*np.sin(2.003*phase) + .14*np.sin(3.01*phase)
    return note * np.exp(-decay*t) * np.minimum(1, t/.003) * np.minimum(1, (seconds-t)/.03)


def phrase(notes):
    result = np.zeros(RATE)
    for beat, freq, level in notes:
        start = beat*RATE//8
        result[start:] += level * tone(freq, 1-start/RATE, 7)
    return result


LEFT = phrase([(0, 220, .34), (2, 329.63, .13), (3, 440, .26), (6, 554.37, .20)])
RIGHT = phrase([(0, 659.25, .30), (1, 554.37, .16), (3, 440, .24), (4, 329.63, .13),
                (6, 440, .31)])
TAKE = np.concatenate([LEFT, np.zeros(round(GAP*RATE)), RIGHT])
EDIT = np.concatenate([LEFT, RIGHT])


def soundtrack():
    track = np.zeros(RATE*LENGTH)

    def cue(at, signal):
        pos = round(RATE*at)
        track[pos:pos+len(signal)] += signal

    cue(PLAY, TAKE)
    cue(PRESS, .27*tone(890, .09, 52))
    glide = np.linspace(0, 1, round((JOIN-PRESS)*RATE), endpoint=False)
    cue(PRESS, .046*np.sin(2*np.pi*(JOIN-PRESS)*(94*glide+52*glide**3)) * np.sin(np.pi*glide)**3)
    cue(JOIN, .24*tone(165, .22, 21))
    cue(REPLAY, EDIT)
    for i, pitch in enumerate([220, 329.63, 554.37, 659.25]):
        cue(OUTRO+.48+i*.085, .15*tone(pitch, 1.6, 3.4))
    return np.round(np.clip(track, -1, 1)*32767).astype("<i2")


@lru_cache
def font(size, bold):
    weight = " Bold" if bold else ""
    paths = [f"/System/Library/Fonts/Supplemental/Arial{weight}.ttf",
             "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
             "arialbd.ttf" if bold else "arial.ttf"]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


# Source waveform peaks, kept intact on both sides of the edit.
PEAKS = [np.abs(side.reshape(40, -1)).max(axis=1) for side in (LEFT, RIGHT)]


def frame(t, layout, scale):
    width, height = layout
    portrait = height > width
    cx, cy = width/2, 590 if portrait else 344
    margin, title_y, ruler_y, control_y = (54, 200, 366, 930) if portrait else (100, 98, 166, 566)
    step = (width - 2*margin)/(len(TAKE)/RATE)  # pixels per second in this layout
    canvas = Image.new("RGB", (width*scale, height*scale), PAPER)
    draw = ImageDraw.Draw(canvas)

    def px(*coords):
        return tuple(round(v*scale) for v in coords)

    def box(x, y, width, height, color, radius=0):
        draw.rounded_rectangle(px(x-width/2, y-height/2, x+width/2, y+height/2),
                               radius=round(radius*scale), fill=color)

    def label(x, y, value, size, color=INK, bold=False, anchor="mm"):
        draw.text(px(x, y), value, font=font(round(size*scale), bold), fill=color, anchor=anchor)

    close = ease(t, PRESS+.04, JOIN)
    select = ease(t, .88, 1.40)
    leave = ease(t, OUTRO, OUTRO+.64)
    reveal = ease(t, OUTRO+.55, OUTRO+1.21)
    gap = GAP*(1-close)
    join_x = cx - 154*reveal
    edge = step*(1+gap/2)
    alpha = 1-leave
    active = PLAY <= t < PLAY+len(TAKE)/RATE or REPLAY <= t < REPLAY+len(EDIT)/RATE
    progress = (1-close) if t < REPLAY else 1
    elapsed = t - (REPLAY if t >= REPLAY else PLAY)
    head = cx - edge + step*elapsed

    # Only the filename, duration and time ruler are needed to read the operation.
    if alpha > 0:
        color = mix(PAPER, INK, alpha)
        label(margin, title_y, "Take 01", 38, color, True, "lm")
        label(width-margin, title_y, f"{2+gap:.2f} s", 38, color, True, "rm")
        for i in range(-36, 37):
            x = cx + i*step/20
            box(x, ruler_y, 1, 14 if i % 5 == 0 else 6, mix(PAPER, GRAY, .60*alpha))
        # Bars retain their source heights when the unwanted portion collapses.
        for direction, peaks in [(-1, PEAKS[0][::-1]), (1, PEAKS[1])]:
            for i, peak in enumerate(peaks):
                x = cx + direction*(step*(gap/2 + (i+.5)/40))
                lift = max(0, 1-abs(x-head)/50) if active else 0
                peak_height = (9+500*peak)*(1+lift*.12)*alpha
                ink = mix(INK, RED, progress) if x < head else INK
                box(x, cy, step*.015, peak_height, mix(PAPER, ink, alpha), 2.25)
        if active:
            # Split the line around the label while the playhead travels through the pause.
            opening = (1-ease(abs(cx-head), 88, min(195, step*.78)))*select*(1-close)
            half = 139-98*opening
            for sign in (-1, 1):
                box(head, cy+sign*(139-half/2), 2.4, half, RED)
            box(head, cy-141, 11, 11, RED, 6)

    # Selection handles survive the splice and become two strokes of the final mark.
    if gap > .05:
        for x in range(-int(step*GAP/16)+1, int(step*GAP/16)):
            box(cx+x*8*(1-close), cy, 3, 3, mix(GRAY, RED, select), 2)
    if select > 0:
        for sign in (-1, 1):
            offset = gap*step/2 + 1.6*close + 13*leave
            bar_height = (258-220*close+50*leave)*select
            box(join_x+sign*offset, cy, 2+18*leave, bar_height, RED, 10*leave)
        if leave > 0:
            for sign in (-1, 1):
                box(join_x+sign*44, cy, 20*leave, 40*leave, RED, 10*leave)
        amount = select*(1-ease(t, PRESS, PRESS+.21))
        if amount:
            label(cx, cy-57, f"{GAP:.1f} s", 64, mix(PAPER, RED, amount), True)
            label(cx, cy+52, "Silence", 27, mix(PAPER, INK, amount))

    # Hit testing and click sound use the same press time.
    button = ease(t, 2.62, 3.05)*(1-ease(t, PRESS+.10, PRESS+.42))
    if button:
        down = ease(t, PRESS-.08, PRESS) - ease(t, PRESS, PRESS+.16)
        y = control_y + (1-button)*20
        box(cx, y, 254-12*down, 76-5*down, mix(PAPER, INK, button), 40)
        label(cx, y-2, "Trim silence", 29-down, PAPER, True)
        if t > 3.02:
            travel = ease(t, 3.02, PRESS-.12)
            exit_move = ease(t, PRESS+.06, PRESS+.43)
            x = cx + 66 + (.26*width)*(1-travel) + 70*exit_move
            y = control_y + 14 + (height-control_y+20)*((1-travel)**2+exit_move)
            shape = [px(x+i, y+j) for i, j in [(0, 0), (3, 38), (13, 28), (28, 26)]]
            draw.polygon(shape, fill=INK)
            draw.line(shape+[shape[0]], fill=PAPER, width=3*scale, joint="curve")

    result = ease(t, JOIN-.10, JOIN+.20)*alpha
    if result:
        label(cx, control_y, f"{GAP:.1f} s removed", 34, mix(PAPER, INK, result), True)
    if reveal:
        label(join_x+89, cy-5+(1-reveal)*18, "Seam", 112, mix(PAPER, INK, reveal), True, "lm")
    return canvas


def render(paths, layout, mute):
    # Draw above the largest requested size. Every encoder samples that same frame.
    scale = max(2, ceil(1.25*max(w for w, h in paths)/layout[0]))
    width, height = (v*scale for v in layout)
    with tempfile.TemporaryDirectory() as folder:
        args = ["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-"]
        if not mute:
            audio = Path(folder) / "score.wav"
            with wave.open(str(audio), "wb") as dest:
                dest.setparams((1, 2, RATE, 0, "NONE", ""))
                dest.writeframes(soundtrack().tobytes())
            args += ["-i", str(audio)]
        args += encoders(paths, None if mute else 1, rgb_graphics=True)
        with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
            for index in range(FPS*LENGTH):
                proc.stdin.write(frame(index/FPS, layout, scale).tobytes())
        if proc.returncode:
            raise SystemExit(proc.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    output_options(parser)
    parser.add_argument("--aspect", choices=LAYOUTS, default="16:9")
    options = parser.parse_args()
    layout = LAYOUTS[options.aspect]
    try:
        paths = targets(options.output, options.resolution, layout, allow_upscale=True)
        render(paths, layout, options.mute)
        for (w, h), path in paths.items():
            print(f"{w}x{h}  {path}")
    except (ValueError, OSError) as error:
        parser.error(str(error))
