"""video-frames: pull frames out of a video URL and build a contact sheet.

This is the "watch a video link" capability, kept inside the workspace so it can be
reused without reinstalling anything:

    python tools/vidframes.py --url "<bilibili/youtube url>" --start 60 --dur 12 --fps 2

What it does
  1. yt-dlp (pure python wheel in tools/pylib3) downloads the lowest useful stream
  2. ffmpeg (tools/bin/ffmpeg.exe) extracts frames at the requested rate
  3. PIL builds sheet_*.png: a labelled grid you can read_image directly

Why not let ffmpeg download: ffmpeg's TLS stack fails certificate verification on
this machine ("Peer certificate failed verification"), so the download must go
through yt-dlp and ffmpeg only ever touches local files.
"""
import argparse
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PYLIB = os.path.join(HERE, "pylib3")
FFMPEG = os.path.join(HERE, "bin", "ffmpeg.exe")


def download(url, outdir, max_height=360):
    os.makedirs(outdir, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=PYLIB)
    fmt = f"bv*[height<={max_height}]/b[height<={max_height}]/b"
    cmd = [sys.executable, "-m", "yt_dlp", "-f", fmt,
           "-o", os.path.join(outdir, "video.%(ext)s"),
           "--no-warnings", "--no-playlist", "--newline", url]
    print("[1/3] downloading ...")
    subprocess.run(cmd, check=True, env=env)
    files = [f for f in glob.glob(os.path.join(outdir, "video.*"))
             if not f.endswith((".part", ".ytdl"))]
    if not files:
        raise SystemExit("download produced no file")
    return files[0]


def frames(video, outdir, start, dur, fps):
    fdir = os.path.join(outdir, "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in glob.glob(os.path.join(fdir, "*.png")):
        os.remove(f)
    print(f"[2/3] extracting {fps} fps from {start}s for {dur}s ...")
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", str(start),
           "-t", str(dur), "-i", video, "-vf", f"fps={fps}",
           os.path.join(fdir, "f_%03d.png")]
    subprocess.run(cmd, check=True)
    return sorted(glob.glob(os.path.join(fdir, "*.png")))


def sheet(files, outpath, cols=6, tile=(320, 180), start=0.0, fps=2.0):
    from PIL import Image, ImageDraw
    rows = (len(files) + cols - 1) // cols
    tw, th = tile
    img = Image.new("RGB", (cols * tw, rows * th), (10, 8, 14))
    d = ImageDraw.Draw(img)
    for i, f in enumerate(files):
        cell = Image.open(f).convert("RGB").resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * th
        img.paste(cell, (x, y))
        t = start + i / fps
        d.text((x + 4, y + 4), f"{int(t // 60)}:{t % 60:05.2f}", fill=(255, 255, 0))
    img.save(outpath)
    return outpath


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--dur", type=float, default=10)
    ap.add_argument("--fps", type=float, default=2)
    ap.add_argument("--height", type=int, default=360)
    ap.add_argument("--out", default=os.path.join(ROOT, "tools", "vid", "run"))
    a = ap.parse_args()

    video = download(a.url, a.out, a.height)
    files = frames(video, a.out, a.start, a.dur, a.fps)
    out = sheet(files, os.path.join(a.out, "sheet.png"),
                cols=6, start=a.start, fps=a.fps)
    print(f"[3/3] {len(files)} frames -> {out}")


if __name__ == "__main__":
    main()
