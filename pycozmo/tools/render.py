"""

Render Cozmo animations to video (MP4) or GIF without a robot.

Shows the OLED display as Cozmo would, labelled with the clip name, plus a small panel with head angle,
lift height, backpack lights, body motion and sound triggers.

Requires the Cozmo resources (pycozmo_resources download) and ffmpeg, either on the PATH or via
"pip install imageio-ffmpeg".

Examples:
    pycozmo_render --list --filter happy
    pycozmo_render --filter "^anim_bored_01$" -o bored.gif
    pycozmo_render -o all_animations.mp4 -j 6

"""

import argparse
import functools
import importlib
import multiprocessing
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import IO

from PIL import Image, ImageDraw, ImageFont

import pycozmo
from pycozmo import anim_encoder
from pycozmo import anim_renderer
from pycozmo import robot


WIDTH, HEIGHT = 640, 400
SCALE = 4
DISPLAY_POS = (64, 16)
BG = (16, 17, 21)
FG = (225, 228, 235)
MUTED = (130, 135, 148)
FACE_COLOR = (60, 205, 255)
ACCENT = (60, 205, 255)
TITLE_SIZES = range(24, 11, -1)
META_SIZE = 14
SMALL_SIZE = 12

# A clip to render: index, total number of clips, file name, clip.
Item = tuple[int, int, str, anim_encoder.AnimClip]
# Work for one worker process: clips, output file, ffmpeg, face animation directory, HUD, interpolation.
Segment = tuple[list[Item], str, str, str, bool, bool]


@functools.cache
def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """ DejaVu Sans if the system has it, else Pillow's built-in font, both at the given size. """
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        # Pillow < 10.1 has only a fixed-size default font.
        return ImageFont.load_default()


def title_font(draw: ImageDraw.ImageDraw, text: str, max_width: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """ Largest title font that fits text into max_width pixels. """
    for size in TITLE_SIZES:
        font = load_font(size, bold=True)
        if draw.textlength(text, font=font) <= max_width:
            return font
    return load_font(TITLE_SIZES[-1], bold=True)


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        imageio_ffmpeg = importlib.import_module("imageio_ffmpeg")
        return str(imageio_ffmpeg.get_ffmpeg_exe())
    except ImportError:
        sys.exit("ERROR: ffmpeg not found. Install it or run 'pip install imageio-ffmpeg'.")


def load_clips(anim_dir: pathlib.Path, pattern: str | None) -> list[tuple[str, anim_encoder.AnimClip]]:
    regex = re.compile(pattern) if pattern else None
    clips = []
    for fspec in sorted(anim_dir.glob("*.bin")):
        for clip in anim_encoder.AnimClips.from_fb_file(str(fspec)).clips:
            if regex is None or regex.search(clip.name):
                clips.append((fspec.name, clip))
    return clips


def draw_bar(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, value: float, lo: float, hi: float,
             text: str) -> None:
    w = 110
    draw.text((x, y), label, font=load_font(SMALL_SIZE), fill=MUTED)
    draw.rounded_rectangle((x + 48, y + 3, x + 48 + w, y + 11), radius=4, fill=(40, 42, 50))
    frac = min(1.0, max(0.0, (value - lo) / (hi - lo)))
    draw.rounded_rectangle((x + 48, y + 3, x + 48 + max(8, int(w * frac)), y + 11), radius=4, fill=ACCENT)
    draw.text((x + 48 + w + 8, y), text, font=load_font(SMALL_SIZE), fill=FG)


def compose(state: anim_renderer.RenderState, fname: str, clip_name: str, duration_ms: int, index: int,
            total: int, hud: bool) -> Image.Image:
    display = anim_renderer.to_display(state.face)
    display = display.resize((display.width * SCALE, display.height * SCALE), Image.Resampling.NEAREST)
    if not hud:
        return Image.merge("RGB", [display.point(lambda p, c=c: p * c // 255) for c in FACE_COLOR])

    canvas = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(canvas)
    x0, y0 = DISPLAY_POS
    draw.rounded_rectangle((x0 - 10, y0 - 10, x0 + display.width + 10, y0 + display.height + 10),
                           radius=14, fill=(4, 4, 6), outline=(48, 50, 58), width=2)
    canvas.paste(Image.new("RGB", display.size, FACE_COLOR), (x0, y0), display)

    # Clip information.
    y = y0 + display.height + 22
    draw.text((24, y), clip_name, font=title_font(draw, clip_name, 370), fill=FG)
    draw.text((24, y + 34), f"{fname}   ·   clip {index + 1} / {total}", font=load_font(META_SIZE), fill=MUTED)
    t = min(state.time_ms, duration_ms)
    draw.text((24, y + 56), f"{t / 1000:5.2f} s / {duration_ms / 1000:.2f} s", font=load_font(META_SIZE), fill=MUTED)
    bar_y = y + 82
    draw.rounded_rectangle((24, bar_y, 380, bar_y + 6), radius=3, fill=(40, 42, 50))
    frac = t / duration_ms if duration_ms else 1.0
    draw.rounded_rectangle((24, bar_y, 24 + max(6, int(356 * frac)), bar_y + 6), radius=3, fill=ACCENT)

    # Robot state panel.
    px = 410
    draw_bar(draw, px, y + 2, "Head", state.head_angle_deg, robot.MIN_HEAD_ANGLE.degrees,
             robot.MAX_HEAD_ANGLE.degrees, f"{state.head_angle_deg:+.0f}°")
    draw_bar(draw, px, y + 22, "Lift", state.lift_height_mm, robot.MIN_LIFT_HEIGHT.mm, robot.MAX_LIFT_HEIGHT.mm,
             f"{state.lift_height_mm:.0f} mm")
    draw.text((px, y + 44), "Lights", font=load_font(SMALL_SIZE), fill=MUTED)
    for i, rgb in enumerate(state.backpack):
        cx = px + 56 + i * 20
        lit = any(rgb)
        draw.ellipse((cx - 6, y + 45, cx + 6, y + 57), fill=rgb if lit else (40, 42, 50))
    # Keep HUD labels compatible with Pillow's fallback bitmap font.
    drive = "-"
    if state.body_motion:
        speed, radius = state.body_motion
        if radius == "TURN_IN_PLACE":
            drive = "turn " + ("left" if speed > 0 else "right")
        elif radius == "STRAIGHT":
            drive = "forward" if speed > 0 else "backward"
        else:
            drive = "curve " + ("forward" if speed > 0 else "backward")
    draw.text((px, y + 66), "Drive", font=load_font(SMALL_SIZE), fill=MUTED)
    draw.text((px + 48, y + 66), drive, font=load_font(SMALL_SIZE), fill=FG if state.body_motion else MUTED)
    draw.text((px + 140, y + 66), "sound" if state.audio else "", font=load_font(SMALL_SIZE), fill=ACCENT)
    return canvas


def write_frames(stream: IO[bytes], items: list[Item], face_dir: str, hud: bool, interpolate: bool) -> None:
    """ Write the frames of clips to a stream as raw RGB images. """
    frame = None
    for index, total, fname, clip in items:
        renderer = anim_renderer.ClipRenderer(clip, face_anim_dir=face_dir, interpolate=interpolate)
        for state in renderer:
            frame = compose(state, fname, clip.name, renderer.duration_ms, index, total, hud)
            stream.write(frame.tobytes())
        # Short pause after each clip, holding the last frame, so clips are distinguishable.
        if frame is not None:
            for _ in range(robot.FRAME_RATE // 3):
                stream.write(frame.tobytes())


def render_segment(args: Segment) -> str:
    """ Render a contiguous list of clips to one video file (runs in a worker process). """
    items, out, ffmpeg, face_dir, hud, interpolate = args
    size = (WIDTH, HEIGHT) if hud else (128 * SCALE, 64 * SCALE)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
         "-r", str(robot.FRAME_RATE), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
         "-pix_fmt", "yuv420p", "-g", str(robot.FRAME_RATE * 2), out],
        stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        write_frames(proc.stdin, items, face_dir, hud, interpolate)
    except BaseException:
        # Don't leave ffmpeg running, e.g. on Ctrl+C or a rendering error.
        proc.kill()
        proc.wait()
        raise
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {out}")
    return str(out)


def write_concat_list(path: str, segments: list[str]) -> None:
    """ Write an ffmpeg concat list in the given segment order. """
    with open(path, "w", encoding="utf-8") as f:
        # ffmpeg's concat format needs forward slashes, also on Windows.
        for segment in segments:
            # A literal apostrophe must be escaped outside the single-quoted part.
            name = pathlib.Path(segment).as_posix().replace("'", r"'\''")
            f.write(f"file '{name}'\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", help="regular expression for clip names")
    parser.add_argument("-o", "--output", default="animations.mp4", help="output file (.mp4 or .gif)")
    parser.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 1, help="parallel worker processes")
    parser.add_argument("--list", action="store_true", help="list matching clips and exit")
    parser.add_argument("--no-hud", action="store_true", help="render the display only, without labels")
    parser.add_argument("--no-interpolation", action="store_true",
                        help="show procedural face keyframes without interpolating between them")
    args = parser.parse_args()

    pycozmo.util.check_assets()
    anim_dir = pycozmo.util.get_cozmo_anim_dir()
    face_dir = anim_dir.parent / "faceAnimations"
    clips = load_clips(anim_dir, args.filter)
    if not clips:
        sys.exit("No matching clips.")

    if args.list:
        for fname, clip in clips:
            print(f"{clip.name:50} {anim_renderer.clip_duration_ms(clip, face_dir) / 1000:6.2f} s  {fname}")
        print(f"{len(clips)} clips")
        return

    ffmpeg = find_ffmpeg()
    total = len(clips)
    items = [(i, total, fname, clip) for i, (fname, clip) in enumerate(clips)]
    jobs = max(1, min(args.jobs, total))
    # Contiguous chunks of roughly equal duration keep the clip order in the final video.
    durations = [anim_renderer.clip_duration_ms(c, face_dir) + 333 for _, c in clips]
    target = sum(durations) / jobs
    chunks: list[list[Item]] = [[]]
    acc = 0.0
    for item, d in zip(items, durations):
        if acc >= target and len(chunks) < jobs:
            chunks.append([])
            acc = 0.0
        chunks[-1].append(item)
        acc += d

    out = pathlib.Path(args.output)
    destination = out.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        work = [(chunk, os.path.join(tmp, f"seg{i:03}.mp4"), ffmpeg, str(face_dir), not args.no_hud,
                 not args.no_interpolation) for i, chunk in enumerate(chunks)]
        print(f"Rendering {total} clips with {len(chunks)} worker(s)...")
        with multiprocessing.Pool(len(chunks)) as pool:
            segments = pool.map(render_segment, work)
        concat = os.path.join(tmp, "concat.txt")
        write_concat_list(concat, segments)
        # Stage the finished video on the destination filesystem so failures preserve existing output.
        with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
            staged_output = pathlib.Path(staging) / out.name
            is_gif = out.suffix.lower() == ".gif"
            mp4 = os.path.join(tmp, "all.mp4") if is_gif else str(staged_output)
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat,
                            "-c", "copy", "-movflags", "+faststart", mp4], check=True)
            if is_gif:
                subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", mp4, "-vf",
                                "fps=15,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none",
                                str(staged_output)], check=True)
            staged_output.replace(destination)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
