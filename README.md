# agent-video-vision

**Give any AI coding agent the ability to watch, inspect, and understand videos.**

`agent-video-vision` turns any video file (`.mp4`, `.mov`, `.webm`) into agent-ready visual and audio context — extracting evenly-spaced keyframe surveys, tiled `contact-sheet.jpg` grids, `audio.wav` tracks, and exact pixel hex colors using `ffmpeg` / `ffprobe` with **zero third-party Python dependencies**.

---

## Features

- **`watch`:** Probes metadata, extracts up to `N` evenly spaced frames, builds a tiled `contact-sheet.jpg`, and extracts `16 kHz` mono `audio.wav` + `manifest.json`.
- **Audio & Voice Support:** Extracts a clean `16 kHz` mono `audio.wav` track whenever the video has audio, ready for multimodal agents to listen to directly or pass to any STT/Whisper model for timestamped transcripts.
- **`frames`:** Extracts high-FPS frames for any specific `[start, end]` timestamp window.
- **`color`:** Samples exact RGB hex colors at any `(x, y)` coordinate from a frame.
- **`probe`:** Returns clean JSON metadata (duration, resolution, FPS, codecs, audio presence).
- **Zero-dependency MCP Server (`mcp_server.py`):** Exposes `probe_video`, `watch_video`, `extract_frames`, and `sample_pixel_color` over stdio JSON-RPC.
- **Agent Skill (`SKILL.md`):** Drop into `~/.claude/skills/agent-video-vision/` so any coding agent knows how to watch videos automatically.

---

## Requirements

- **Python 3.10+** (standard library only)
- **FFmpeg & FFprobe** in `PATH`

---

## Quick Start (CLI)

```bash
git clone https://github.com/sandeep-rajputt/agent-video-vision.git
cd agent-video-vision

# Watch a video (creates out/contact-sheet.jpg, out/frames/, out/audio.wav, out/manifest.json)
python watch_video.py watch path/to/video.mp4 --out out --max-frames 24

# Zoom into a specific 3-second transition at 10 fps
python watch_video.py frames path/to/video.mp4 --start 2.0 --end 5.0 --fps 10 --out out/zoom

# Sample exact hex color at (960, 540)
python watch_video.py color out/frames/f_0002.png 960 540
```

## MCP Server Setup

Add to your MCP config (Claude Code, Cursor, etc.):
```json
{
  "mcpServers": {
    "agent-video-vision": {
      "command": "python",
      "args": ["/path/to/agent-video-vision/mcp_server.py"]
    }
  }
}
```

---

## Companion Repo

- [`agent-video-render`](https://github.com/sandeep-rajputt/agent-video-render) — Fast, hardware-aware GPU video rendering for AI agents.

## License

MIT
