#!/usr/bin/env python3
"""Render a LocalMaxxer VIDEO_SKILL script to a clean 1080p MP4 with ffmpeg.

Uses compiled videoKit.js inside headless Chrome, pipes JPEG frames straight
into ffmpeg (libx264 yuv420p), normalizes narration via loudnorm (resampled back
to 48 kHz AAC stereo), and sidechain-ducks the lo-fi/SFX bed beneath narration.
"""
import argparse
import http.server
import json
import shutil
import socketserver
import subprocess
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright


def build_html(width: int, height: int, fps: int) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Donke Finance Renderer</title></head>
<body style="margin:0;background:#F6F2CE;">
<canvas id="c" width="{width}" height="{height}"></canvas>
<script type="module">
import {{ KIT, takeNotes, wrapText }} from '/js/videoKit.js';
const KIT_NAMES = Object.keys(KIT);
const HELPER_NAMES = [...KIT_NAMES, 'wrapText', 'images', 'module', 'exports', 'W', 'H', 'FPS', 'DURATION'];

async function init() {{
  const src = await (await fetch('/episode.js')).text();
  const W = {width}, H = {height}, FPS = {fps};
  const mod = {{ exports: {{}} }};
  const body = `"use strict";\\nreturn (function () {{\\n${{src}}\\n;return {{ video, audio, draw }};\\n}})();`;
  const fn = new Function(...HELPER_NAMES, body);
  const spec = fn(...KIT_NAMES.map(k => KIT[k]), wrapText, {{}}, mod, mod.exports, W, H, FPS, 500);
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d', {{ alpha: false }});
  window.__LMX = {{ spec, duration: spec.video.duration, W, H, canvas, ctx, takeNotes }};
  window.__LMX_READY = true;
}}

window.renderSnaps = async (list) => {{
  const {{ spec, W, H, canvas, ctx, takeNotes }} = window.__LMX;
  for (const [name, t] of list) {{
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.fillStyle = spec.video.background || '#F6F2CE';
    ctx.fillRect(0, 0, W, H);
    spec.draw(ctx, t, W, H);
    const blob = await new Promise(r => canvas.toBlob(r, 'image/png'));
    await fetch(`/snap/${{name}}`, {{ method: 'POST', body: blob }});
  }}
  return takeNotes();
}};

window.renderFrames = async (fps) => {{
  const {{ spec, duration, W, H, canvas, ctx, takeNotes }} = window.__LMX;
  const total = Math.ceil(duration * fps);
  const t0 = performance.now();
  for (let i = 0; i < total; i++) {{
    const t = Math.min(duration - 0.001, i / fps);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.fillStyle = spec.video.background || '#F6F2CE';
    ctx.fillRect(0, 0, W, H);
    spec.draw(ctx, t, W, H);
    const blob = await new Promise(r => canvas.toBlob(r, 'image/jpeg', 0.90));
    await fetch('/frame', {{ method: 'POST', body: blob }});
    if (i % 600 === 0 || i === total - 1) {{
      await fetch(`/progress?i=${{i + 1}}&total=${{total}}&sec=${{((performance.now() - t0) / 1000).toFixed(1)}}`);
    }}
  }}
  return {{ total, notes: takeNotes() }};
}};

init().catch(e => {{ window.__LMX_ERROR = String(e.stack || e); }});
</script>
</body>
</html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True, type=Path, help="Episode JS animation script")
    ap.add_argument("--timeline", required=True, type=Path, help="timeline.json for snapshots")
    ap.add_argument("--narration", required=True, type=Path, help="Narration WAV (e.g. Thaddeus)")
    ap.add_argument("--bg-audio", required=True, type=Path, help="Lo-fi + SFX WAV from synth_audio.py")
    ap.add_argument("--video-kit-dir", required=True, type=Path, help="Compiled LocalMaxxer app/ui/js directory")
    ap.add_argument("--out", required=True, type=Path, help="Final output MP4 path")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--snapshots-only", action="store_true")
    args = ap.parse_args()

    out_dir = args.out.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    snap_dir = out_dir / "snaps"
    snap_dir.mkdir(parents=True, exist_ok=True)
    video_only = out_dir / "_video_only.mp4"

    tl = json.loads(args.timeline.read_text(encoding="utf-8"))
    snaps = [(f"{i:02d}_{s['id']}.png", s["start"] + min(2.0, s["dur"] * 0.5)) for i, s in enumerate(tl["segments"], 1)]
    html_bytes = build_html(args.width, args.height, args.fps).encode("utf-8")

    ffmpeg_proc = None
    frame_lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            pass

        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/render.html":
                self._send(200, "text/html; charset=utf-8", html_bytes)
            elif p == "/episode.js":
                self._send(200, "text/javascript; charset=utf-8", args.script.read_bytes())
            elif p.startswith("/js/"):
                fp = args.video_kit_dir / p[4:]
                if fp.exists():
                    self._send(200, "text/javascript; charset=utf-8", fp.read_bytes())
                else:
                    self._send(404, "text/plain", b"not found")
            elif p == "/progress":
                print("  progress:", self.path, flush=True)
                self._send(200, "text/plain", b"ok")
            elif p == "/favicon.ico":
                self._send(204, "image/x-icon", b"")
            else:
                self._send(404, "text/plain", b"not found")

        def do_POST(self):
            data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            if self.path.startswith("/snap/"):
                (snap_dir / self.path[6:]).write_bytes(data)
                self._send(200, "text/plain", b"ok")
            elif self.path == "/frame":
                with frame_lock:
                    if ffmpeg_proc and ffmpeg_proc.stdin:
                        ffmpeg_proc.stdin.write(data)
                self._send(200, "text/plain", b"ok")
            else:
                self._send(404, "text/plain", b"not found")

        def _send(self, code, ctype, body):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    chrome_exe = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    launch_kwargs = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if chrome_exe:
        launch_kwargs["executable_path"] = chrome_exe

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": args.width, "height": args.height})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(f"http://127.0.0.1:{port}/render.html", wait_until="domcontentloaded")
            page.wait_for_function("() => window.__LMX_READY || window.__LMX_ERROR", timeout=30000)
            err = page.evaluate("() => window.__LMX_ERROR || null")
            if err:
                raise RuntimeError(f"Page init error: {err}")

            print(f"Capturing {len(snaps)} inspection snapshots in {snap_dir}...", flush=True)
            notes = page.evaluate("(list) => window.renderSnaps(list)", snaps)
            print("Kit notes:", notes, "| Console errors:", errors, flush=True)
            if args.snapshots_only:
                browser.close()
                return

            print(f"Encoding {args.width}x{args.height} @ {args.fps} fps ({tl['total_duration']:.1f}s)...", flush=True)
            ffmpeg_proc = subprocess.Popen([
                "ffmpeg", "-y", "-v", "error",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(args.fps), "-i", "-",
                "-c:v", "libx264", "-preset", "fast", "-crf", "21",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(video_only),
            ], stdin=subprocess.PIPE)
            vres = page.evaluate("(fps) => window.renderFrames(fps)", args.fps)
            with frame_lock:
                ffmpeg_proc.stdin.close()
            if ffmpeg_proc.wait() != 0:
                raise RuntimeError("ffmpeg video encode failed")
            print("Video encode done:", vres, flush=True)
            browser.close()
    finally:
        httpd.shutdown()

    print("Muxing final MP4 (normalized 48 kHz narration + ducked lo-fi/SFX)...", flush=True)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(video_only),
        "-i", str(args.narration),
        "-i", str(args.bg_audio),
        "-filter_complex",
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,asplit=2[vo1][vo2];"
        "[2:a]volume=0.85[bg];"
        "[bg][vo2]sidechaincompress=threshold=0.04:ratio=3:attack=25:release=250[bgd];"
        "[vo1][bgd]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(args.out),
    ])
    video_only.unlink(missing_ok=True)
    print(f"DONE! Saved {args.out} ({args.out.stat().st_size / (1024 * 1024):.1f} MB)")


if __name__ == "__main__":
    main()
