#!/usr/bin/env python3
"""agent-video-vision: Turn any video into agent-ready visual & audio context.

Zero third-party Python dependencies (requires ffmpeg & ffprobe in PATH).
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def run_cmd(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return res.stdout.strip()


def probe_video(video_path: Path) -> dict:
    raw = run_cmd([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate:stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
        "-of", "json", str(video_path)
    ])
    data = json.loads(raw)
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fps = 0.0
    if v_stream and "/" in str(v_stream.get("r_frame_rate", "")):
        num, den = v_stream["r_frame_rate"].split("/", 1)
        fps = round(float(num) / max(1.0, float(den)), 3)
    return {
        "file": str(video_path.resolve()),
        "duration_s": round(float(fmt.get("duration", 0.0)), 3),
        "size_bytes": int(fmt.get("size", 0)),
        "width": v_stream.get("width") if v_stream else None,
        "height": v_stream.get("height") if v_stream else None,
        "fps": fps,
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "has_audio": a_stream is not None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
    }


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def transcribe_audio(audio_path: Path, out_dir: Path, model_size: str = "base.en") -> dict | None:
    # 1. Try faster-whisper if installed
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(str(audio_path), word_timestamps=True)
        segs_out, srt_lines = [], []
        for idx, seg in enumerate(segments, 1):
            words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for w in (seg.words or [])]
            segs_out.append({"s": round(seg.start, 3), "e": round(seg.end, 3), "text": seg.text.strip(), "words": words})
            srt_lines.append(f"{idx}\n{_fmt_srt_time(seg.start)} --> {_fmt_srt_time(seg.end)}\n{seg.text.strip()}\n")
        t_json = out_dir / "transcript.json"
        t_srt = out_dir / "transcript.srt"
        t_json.write_text(json.dumps(segs_out, indent=2), encoding="utf-8")
        t_srt.write_text("\n".join(srt_lines), encoding="utf-8")
        return {"engine": "faster-whisper", "transcript_json": str(t_json.resolve()), "transcript_srt": str(t_srt.resolve()), "segments": len(segs_out)}
    except ImportError:
        pass

    # 2. Fallback: hyperframes transcribe (Parakeet) if npx is available
    import os, shutil
    npx = (os.name == "nt" and shutil.which("npx.cmd")) or shutil.which("npx")
    if npx:
        res = subprocess.run([npx, "--yes", "hyperframes@0.8.140", "transcribe", str(audio_path), "--json"], capture_output=True, text=True)
        if res.returncode == 0:
            t_json = audio_path.with_name("transcript.json")
            if t_json.exists():
                return {"engine": "parakeet", "transcript_json": str(t_json.resolve())}
    return None


def watch_video(video_path: Path, out_dir: Path, max_frames: int = 24, tile_cols: int = 6, transcribe: bool = True) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(exist_ok=True)
    for old in frames_dir.glob("f_*.png"):
        old.unlink()

    info = probe_video(video_path)
    dur = max(0.1, info["duration_s"])
    fps = min(10.0, max(0.05, max_frames / dur))

    # Extract evenly spaced frames
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
        "-vf", f"fps={fps:.5f}", "-frames:v", str(max_frames),
        "-start_number", "0", str(frames_dir / "f_%04d.png")
    ], check=True)

    extracted = sorted(frames_dir.glob("f_*.png"))
    count = len(extracted)
    rows = max(1, math.ceil(count / tile_cols))

    # Build tiled contact sheet (480x270 per tile)
    contact_sheet = out_dir / "contact-sheet.jpg"
    if count > 0:
        subprocess.run([
            "ffmpeg", "-v", "error", "-y",
            "-i", str(frames_dir / "f_%04d.png"),
            "-vf", f"scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2,tile={tile_cols}x{rows}",
            "-frames:v", "1", str(contact_sheet)
        ], check=True)

    # Extract audio if present
    audio_out = None
    if info["has_audio"]:
        audio_out = out_dir / "audio.wav"
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", str(audio_out)
        ], check=True)

    # Transcribe audio if present and faster-whisper is installed
    transcript = None
    if transcribe and audio_out and audio_out.exists():
        transcript = transcribe_audio(audio_out, out_dir)

    manifest = {
        "probe": info,
        "frames_count": count,
        "sample_fps": round(fps, 4),
        "contact_sheet": str(contact_sheet.resolve()) if contact_sheet.exists() else None,
        "frames_dir": str(frames_dir.resolve()),
        "audio_wav": str(audio_out.resolve()) if audio_out and audio_out.exists() else None,
        "transcript": transcript,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def extract_range(video_path: Path, out_dir: Path, start: float, end: float, fps: float = 10.0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("r_*.png"):
        old.unlink()
    dur = max(0.1, end - start)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(dur),
        "-i", str(video_path), "-vf", f"fps={fps}",
        "-start_number", "0", str(out_dir / "r_%04d.png")
    ], check=True)
    files = sorted(str(p.resolve()) for p in out_dir.glob("r_*.png"))
    return {"start_s": start, "end_s": end, "fps": fps, "frames": files}


def watch_full(video_path: Path, out_dir: Path, fps: float = 5.0, cols: int = 5, rows: int = 5) -> dict:
    """Extract the full video at `fps` (default 5 fps) and tile into cols x rows contact sheets."""
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames"
    sheets_dir = out_dir / "sheets"
    frames_dir.mkdir(exist_ok=True)
    sheets_dir.mkdir(exist_ok=True)

    meta = probe_video(video_path)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
        "-vf", f"fps={fps},scale=480:-1",
        str(frames_dir / "f_%05d.png")
    ], check=True)

    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(frames_dir / "f_%05d.png"),
        "-vf", f"tile={cols}x{rows}",
        "-q:v", "3",
        str(sheets_dir / "sheet_%04d.jpg")
    ], check=True)

    audio_wav = None
    if meta.get("has_audio"):
        audio_wav = out_dir / "audio.wav"
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(video_path),
            "-vn", "-ac", "1", "-ar", "16000", str(audio_wav)
        ], check=True)

    frames = sorted(frames_dir.glob("f_*.png"))
    sheets = sorted(sheets_dir.glob("sheet_*.jpg"))
    return {
        "probe": meta,
        "fps": fps,
        "total_frames": len(frames),
        "sheets_count": len(sheets),
        "sheets": [str(s) for s in sheets],
        "audio_wav": str(audio_wav) if audio_wav else None,
    }


def sample_pixel(image_path: Path, x: int, y: int) -> str:
    res = subprocess.run([
        "ffmpeg", "-v", "error", "-i", str(image_path),
        "-vf", f"crop=1:1:{x}:{y}", "-frames:v", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"
    ], capture_output=True, check=True)
    r, g, b = res.stdout[0], res.stdout[1], res.stdout[2]
    return f"#{r:02X}{g:02X}{b:02X}"


def main():
    ap = argparse.ArgumentParser(description="agent-video-vision CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Probe video metadata")
    p_probe.add_argument("video", type=Path)

    p_watch = sub.add_parser("watch", help="Extract contact sheet, frames, and audio for agent inspection")
    p_watch.add_argument("video", type=Path)
    p_watch.add_argument("--out", type=Path, default=Path("out"))
    p_watch.add_argument("--max-frames", type=int, default=24)
    p_watch.add_argument("--cols", type=int, default=6)

    p_full = sub.add_parser("watch-full", help="Extract full video at N fps (default 5 fps) into 5x5 contact sheets")
    p_full.add_argument("video", type=Path)
    p_full.add_argument("--out", type=Path, default=Path("out_full"))
    p_full.add_argument("--fps", type=float, default=5.0)
    p_full.add_argument("--cols", type=int, default=5)
    p_full.add_argument("--rows", type=int, default=5)

    p_range = sub.add_parser("frames", help="Extract high-fps frames for a specific time window")
    p_range.add_argument("video", type=Path)
    p_range.add_argument("--start", type=float, required=True)
    p_range.add_argument("--end", type=float, required=True)
    p_range.add_argument("--fps", type=float, default=10.0)
    p_range.add_argument("--out", type=Path, default=Path("out/zoom"))

    p_col = sub.add_parser("color", help="Sample hex color at (x, y) from an image/frame")
    p_col.add_argument("image", type=Path)
    p_col.add_argument("x", type=int)
    p_col.add_argument("y", type=int)

    args = ap.parse_args()
    if args.cmd == "probe":
        print(json.dumps(probe_video(args.video), indent=2))
    elif args.cmd == "watch":
        print(json.dumps(watch_video(args.video, args.out, args.max_frames, args.cols), indent=2))
    elif args.cmd == "watch-full":
        print(json.dumps(watch_full(args.video, args.out, args.fps, args.cols, args.rows), indent=2))
    elif args.cmd == "frames":
        print(json.dumps(extract_range(args.video, args.out, args.start, args.end, args.fps), indent=2))
    elif args.cmd == "color":
        print(json.dumps({"hex": sample_pixel(args.image, args.x, args.y)}))


if __name__ == "__main__":
    main()
