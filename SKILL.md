---
name: agent-video-vision
description: Lets any AI coding agent watch, inspect, and review videos (.mp4, .mov, .webm) by extracting evenly-spaced keyframe surveys, tiled contact sheets, audio tracks, and exact pixel colors via ffmpeg/ffprobe.
---

# Agent Video Vision

Use `watch_video.py` whenever you need to watch, review, or reverse-engineer a video file.

## 1. Watch a Video (Contact Sheet + Frames + Audio)
```bash
python watch_video.py watch <video.mp4> --out out/ --max-frames 24
```
Then open `out/contact-sheet.jpg` with your image-reading tool to see the entire timeline at once, and `out/audio.wav` if you need to inspect or transcribe the audio.

## 2. Zoom Into a Specific Moment (10 fps)
```bash
python watch_video.py frames <video.mp4> --start 12.0 --end 16.0 --fps 10 --out out/zoom
```

## 3. Sample Exact Hex Colors
```bash
python watch_video.py color out/frames/f_0004.png 960 540
```
