---
name: donke-episode-pipeline
description: End-to-end production workflow for Donke Finance YouTube episodes — Master Script, audio.cpp Thaddeus voiceover alignment, LocalMaxxer videoKit.js 1080p caption-free MP4 rendering, thumbnail & SEO metadata pack, and YouTube Data API v3 upload.
---

# Donke Finance — Complete Episode Pipeline

Use this skill whenever creating, aligning, rendering, packaging, or uploading a **Donke Finance** episode.

## Production Rules (Always Enforce)
1. **Resolution & framing:** Always render native **`1920×1080`** (16:9, 20–24 fps, H.264 `yuv420p`, **`48 kHz` stereo AAC `192 kbps`**).
2. **NO burned-in subtitles:** Keep `SHOW_CAPTIONS = false` in the video script. Always ship a separate word-synced `.srt` file uploaded to YouTube captions.
3. **Brand palette & cast:** Follow `config/brand_style.md` exactly (`#F6F2CE` cream canvas, `#252418` ink outlines, Donke `#727882` fur / `#D4D8DF` muzzle & belly / `#2EBD59` tie / **NO hardhat**).
4. **TTS Hygiene:** Use `Donkey` in spoken TTS input (`audio.cpp` Fish Audio S2 Pro + **Thaddeus** voice); use `Donke` in scripts, cards, and `.srt` captions.
5. **No secrets in repo:** Never write OAuth tokens or client secrets to files inside the repo; read `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN` strictly from environment variables.

## End-to-End Steps

### Step 0 — Check Queue State
Read `episodes/state.json` first to pick the next `planned` episode in `queue` (never duplicate an already uploaded episode) and apply `defaults`. After completing each stage (and after uploading), update `episodes/state.json` and commit/push it back to `main`.

### Step 1 — Script
Draft the 6-act Master Script using `prompts/01_script_master_prompt.md` and `config/episode_template.md` (~1,100 words, ~7:30–8:30, 5 chapter cards, unified end card, TTS-ready track at bottom). Verify all financial math.

### Step 2 — Voiceover (`audio.cpp` + Thaddeus)
Follow `prompts/02_audio_cpp_thaddeus_prompt.md` on the local CUDA box (`fish-audio-s2-pro-q8_0.gguf`, `Thaddeus_en-announcervoice_M_1.wav`, seed `42`), then optionally upload the WAV to Google Drive.

### Step 3 — Word-Level Alignment & Final `.srt`
Run `scripts/align_audio.py` with `faster-whisper` (`base.en`, `ffmpeg` PCM pipe bypassing PyAV) against the Thaddeus WAV and a `beats.json` spec to emit:
- `timeline.json` (exact beat, chapter card, and end-card timestamps)
- `episodeX.srt` (word-synced display captions with `Donke`)

Confirm every beat matches (`match >= 0.85`).

### Step 4 — Animation Script (LocalMaxxer `VIDEO_SKILL`)
Follow `prompts/03_localmaxxer_video_skill.md` to write a pure deterministic `draw(ctx, t, W, H)` JavaScript file using LocalMaxxer's `KIT` functions (`shots`, `camera`, `key`, `seg`, `easeOut`, `easeBack`, `rect`, `circle`, `ellipse`, `polygon`, `line`, `arrow`, `snow`, `rain`). Scale logical `1280×720` coordinates cleanly via `ctx.scale(W / 1280, H / 720)` so 1080p renders razor-sharp. Keep `SHOW_CAPTIONS = false`.

> **Pitfalls to avoid:**
> - `snow()` and `rain()` in `videoKit.js` take positional args `(ctx, W, H, t, count, color)` and mutate `globalAlpha` — always wrap them in `ctx.save()` / `ctx.restore()`.
> - Pass `s.dur` into `drawChapterCard()` so fade-outs match actual inter-act pauses.
> - Always render `--snapshots-only` first and visually inspect keyframes across every act for overlapping labels, sign poles, or badges before full encoding.

### Step 5 — Lo-Fi Bed & Synced SFX
Run `scripts/synth_audio.py --timeline timeline.json --out lofi_sfx.wav` (avoids browser `OfflineAudioContext` convolver hangs on 8-minute tracks and produces zero NaNs).

### Step 6 — 1080p Render & Final Mux
Run `scripts/render_video.py` to:
1. Capture and verify keyframes (`Kit notes: []`, `Console errors: []`).
2. Render all frames in headless Chrome using LocalMaxxer's compiled `videoKit.js` and pipe JPEG frames to `ffmpeg` (`libx264 -crf 21 -pix_fmt yuv420p`).
3. Normalize Thaddeus WAV (`loudnorm=I=-16:TP=-1.5:LRA=11`, explicitly resampled with `aresample=48000` / `-ar 48000` so AAC is strictly `48 kHz`), sidechain-duck `lofi_sfx.wav` beneath narration, and mux final MP4 with `+faststart`.

Verify final MP4 with `ffprobe` (1920×1080, h264, aac 48000 Hz stereo, expected duration) and `volumedetect`.

### Step 7 — Thumbnail & YouTube SEO Pack
- Generate 16:9 thumbnail using `prompts/04_thumbnail_prompt.md` (≤ 2 MB, clear bottom-right timestamp zone).
- Generate `metadata.json` (titles, description with exact `timeline.json` chapters, `<500` char tags, pinned comment) using `prompts/05_youtube_seo_prompt.md`.

### Step 8 — Upload to YouTube
Run `scripts/upload_youtube.py` with `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN` set in the environment:
```bash
python scripts/upload_youtube.py \
  --video build/epX/episodeX.mp4 \
  --metadata episodes/epX/metadata.json \
  --thumbnail episodes/epX/thumbnail.jpg \
  --captions episodes/epX/episodeX.srt
```
Verify video ID returned, confirm thumbnail + captions upload succeeded, and remind the user to review & flip from `private` to `public` in YouTube Studio (if using an unaudited GCP project).
