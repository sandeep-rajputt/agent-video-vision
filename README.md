# agent-video-vision

**Give any AI coding agent the ability to watch, inspect, and understand videos.**

`agent-video-vision` turns any video file (`.mp4`, `.mov`, `.webm`) into agent-ready visual and audio context — extracting keyframe surveys, tiled contact sheets, audio tracks, word-level transcripts, and exact color palettes so AI agents can review renders, catch visual bugs, and reverse-engineer motion design.

---

## Why This Exists

Most coding agents can read code and static images, but are blind to video timelines. When generating or reviewing motion graphics, UI walkthroughs, or screen recordings, an agent needs to:
- **See** what happens frame-by-frame across the timeline (not just a single still)
- **Hear / Read** what is spoken and when each word lands
- **Measure** exact colors, dimensions, frame rates, and A/V sync

`agent-video-vision` bridges that gap using deterministic local tools (`ffmpeg`, `ffprobe`, and optional transcription) — with zero cloud video-upload bloat.

---

## Core Capabilities

1. **Metadata & Stream Probe (`ffprobe`)**
   - Extracts resolution, FPS, duration, video/audio codecs, and bitrate.
2. **Keyframe Survey & Contact-Sheet Grids (`ffmpeg`)**
   - Samples frames at a configurable rate (e.g. `1 fps` or `10 fps`) and tiles them into compact `contact-sheet.jpg` grids so an agent can inspect an entire video in one glance.
3. **Exact Pixel Color Sampling**
   - Samples hex colors directly from video frames to extract brand palettes, backgrounds, and accent tokens.
4. **Audio & Word-Level Transcript Extraction**
   - Demuxes audio tracks and extracts timestamped transcripts for A/V sync verification.
5. **Agent / MCP Ready**
   - Designed to be invoked via CLI, a coding-agent skill (`SKILL.md`), or an MCP tool.

---

## Requirements

- **FFmpeg & FFprobe** (in `PATH`)
- **Python 3.10+** (or Node.js)

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/agent-video-vision.git
cd agent-video-vision

# 2. Probe a video
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 input.mp4

# 3. Extract a 1 fps frame survey + tiled contact sheet
mkdir -p out/frames
ffmpeg -v error -i input.mp4 -vf "fps=1" -start_number 0 out/frames/f_%04d.png
ffmpeg -v error -i out/frames/f_%04d.png -vf "scale=480:270,tile=6x6" -frames:v 1 out/contact-sheet.jpg
```

---

## License

MIT
