#!/usr/bin/env python3
"""Minimal stdio MCP server for agent-video-vision (zero external dependencies)."""
import json
import sys
from pathlib import Path

from watch_video import extract_range, probe_video, sample_pixel, watch_video

TOOLS = [
    {
        "name": "probe_video",
        "description": "Get video duration, resolution, fps, codecs, and audio presence.",
        "inputSchema": {
            "type": "object",
            "properties": {"video_path": {"type": "string"}},
            "required": ["video_path"],
        },
    },
    {
        "name": "watch_video",
        "description": "Extract a tiled contact-sheet.jpg, evenly spaced frames, and audio.wav so an AI agent can watch and review a video.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "video_path": {"type": "string"},
                "out_dir": {"type": "string", "default": "out"},
                "max_frames": {"type": "integer", "default": 24},
            },
            "required": ["video_path"],
        },
    },
    {
        "name": "extract_frames",
        "description": "Extract high-fps frames for a specific timestamp window (start..end seconds).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "video_path": {"type": "string"},
                "start": {"type": "number"},
                "end": {"type": "number"},
                "fps": {"type": "number", "default": 10.0},
                "out_dir": {"type": "string", "default": "out/zoom"},
            },
            "required": ["video_path", "start", "end"],
        },
    },
    {
        "name": "sample_pixel_color",
        "description": "Sample exact hex color at (x, y) from a video frame PNG.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_path": {"type": "string"},
                "x": {"type": "integer"},
                "y": {"type": "integer"},
            },
            "required": ["image_path", "x", "y"],
        },
    },
]


def handle_call(name: str, args: dict) -> dict:
    if name == "probe_video":
        return probe_video(Path(args["video_path"]))
    if name == "watch_video":
        return watch_video(Path(args["video_path"]), Path(args.get("out_dir", "out")), int(args.get("max_frames", 24)))
    if name == "extract_frames":
        return extract_range(Path(args["video_path"]), Path(args.get("out_dir", "out/zoom")), float(args["start"]), float(args["end"]), float(args.get("fps", 10.0)))
    if name == "sample_pixel_color":
        return {"hex": sample_pixel(Path(args["image_path"]), int(args["x"]), int(args["y"]))}
    raise ValueError(f"Unknown tool: {name}")


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        rid = req.get("id")
        method = req.get("method")
        if method == "initialize":
            res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "agent-video-vision", "version": "0.1.0"}}
        elif method == "tools/list":
            res = {"tools": TOOLS}
        elif method == "tools/call":
            params = req.get("params", {})
            out = handle_call(params["name"], params.get("arguments", {}))
            res = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
        elif method == "notifications/initialized":
            continue
        else:
            res = {}
        if rid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": res}) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
