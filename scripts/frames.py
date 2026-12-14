"""Extract local lecture stills. FFmpeg only; never contacts a video service."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path


def seconds(value):
    t = float(value)
    if not math.isfinite(t) or t < 0:
        raise argparse.ArgumentTypeError("Use nonnegative seconds")
    return t


def run(src, args, dest, seek=()):
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-nostats", "-loglevel", "info",
         *seek, "-protocol_whitelist", "file,pipe", "-i", str(src), "-map", "0:V:0",
         "-an", "-sn", "-dn", *args, "-threads", "1", str(dest)],
        stderr=subprocess.PIPE, encoding="utf8", errors="replace")
    if proc.returncode:
        raise SystemExit(proc.stderr[-1600:])
    return [float(x) for x in re.findall(r"Parsed_showinfo[^\n]*?\bpts_time:\s*([-.+0-9eE]+)", proc.stderr)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("out", type=Path, help="New folder for this pass")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--every", type=seconds, help="Preview interval, in seconds")
    mode.add_argument("--at", nargs="+", type=seconds, help="Native PNG at or after each second")
    opt = ap.parse_args()
    src = opt.video.resolve(strict=True)
    if not src.is_file() or opt.every == 0:
        ap.error("Expected a local video and a positive preview interval")
    opt.out.mkdir(parents=True, exist_ok=False)
    records = []
    if opt.every is not None:
        vf = (r"select=isnan(prev_selected_t)+gte(t-prev_selected_t\,"
              + str(opt.every) + r"),showinfo,scale=min(640\,iw):-2")
        times = run(src, ["-vf", vf, "-fps_mode", "vfr", "-q:v", "3"], opt.out / "%06d.jpg")
        files = sorted(opt.out.glob("*.jpg"))
        if not times or len(times) != len(files):
            raise SystemExit("Preview frame count and PTS disagree; inspect FFmpeg output.")
        records = [{"file": f.name, "seconds": t} for f,t in zip(files, times)]
    else:
        # Seek before decoding; keep the decoded frame PTS relative to the seek point.
        for i, t in enumerate(sorted(set(opt.at)), 1):
            dest = opt.out / f"{i:04d}_{round(t*1000)}ms.png"
            pts = run(src, ["-vf", "showinfo", "-frames:v", "1"], dest, ["-ss", str(t)])
            if not dest.is_file() or not pts:
                raise SystemExit(f"No frame at {t}s")
            records.append({"file": dest.name, "requested": t, "seconds": round(t+pts[0], 6)})
    (opt.out/"index.json").write_text(json.dumps(
        {"video":src.name,"frames":records}, ensure_ascii=False, indent=2),encoding="utf8")
    print(f"{len(records)} frames: {opt.out}")


if __name__ == "__main__":
    main()
