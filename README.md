# Donke-YT-Uploader — Complete Donke Finance Video & YouTube Pipeline

End-to-end production workflow, agent skills, system prompts, local **audio.cpp (Fish Audio S2 Pro / Thaddeus)** TTS instructions, **LocalMaxxer `VIDEO_SKILL`** animation runtime integration, **1080p caption-free** rendering scripts, and reusable **YouTube Data API v3** uploader.

---

## Workflow Overview

```text
1. Master Script (6 Acts + TTS-ready "Donkey" track)
      ↓ prompts/01_script_master_prompt.md
2. Draft SRT / Narration Segments
      ↓ prompts/02_audio_cpp_thaddeus_prompt.md  (local audio.cpp + Thaddeus voice)
3. Exact Word-Level Alignment + Final .srt
      ↓ scripts/align_audio.py  (faster-whisper base.en)
4. 1080p Caption-Free Animation Script (LocalMaxxer VIDEO_SKILL)
      ↓ prompts/03_localmaxxer_video_skill.md + config/brand_style.md
5. Lo-Fi Bass Bed (-26 dB) + Synced SFX (-14 to -18 dB)
      ↓ scripts/synth_audio.py  (fast NumPy synth)
6. Headless Chrome Render + FFmpeg Mux (1920×1080 H.264 + 48 kHz AAC)
      ↓ scripts/render_video.py
7. High-CTR 16:9 Thumbnail & SEO Pack (Titles, Description, Chapters, Tags)
      ↓ prompts/04_thumbnail_prompt.md + prompts/05_youtube_seo_prompt.md
8. Reusable YouTube Data API v3 Upload (MP4 + Thumbnail + .srt + Playlist)
      ↓ scripts/upload_youtube.py  (auto-refreshes OAuth token)
```

---

## Repository Structure

| Path | What it holds |
| --- | --- |
| [`config/brand_style.md`](config/brand_style.md) | Donke Finance colors, character sheets (Donke, Bucky, Mr. Market, Ferdinand), audio mix targets |
| [`config/episode_template.md`](config/episode_template.md) | Blank 6-act Master Script + TTS-ready chunk template |
| [`config/youtube_oauth_setup.md`](config/youtube_oauth_setup.md) | Step-by-step GCP Console + OAuth Playground + Production setup |
| [`prompts/01_script_master_prompt.md`](prompts/01_script_master_prompt.md) | Script-writing prompt for deadpan ~7:30–8:30 episodes |
| [`prompts/02_audio_cpp_thaddeus_prompt.md`](prompts/02_audio_cpp_thaddeus_prompt.md) | Local `audio.cpp` (`fish-audio-s2-pro-q8_0.gguf` + **Thaddeus**) TTS workflow prompt |
| [`prompts/03_localmaxxer_video_skill.md`](prompts/03_localmaxxer_video_skill.md) | Verbatim LocalMaxxer `VIDEO_SKILL`, `STATIC_PROMPT`, `VIDEO_LOOKS`, UI settings note & tool schema |
| [`prompts/04_thumbnail_prompt.md`](prompts/04_thumbnail_prompt.md) | High-CTR 16:9 flat-cartoon thumbnail prompt template |
| [`prompts/05_youtube_seo_prompt.md`](prompts/05_youtube_seo_prompt.md) | Title, description, chapter timestamp, tag & pinned comment prompt |
| [`skills/donke-episode-pipeline/SKILL.md`](skills/donke-episode-pipeline/SKILL.md) | Drop-in agent skill covering the entire pipeline end to end |
| [`scripts/align_audio.py`](scripts/align_audio.py) | `faster-whisper` word-level aligner producing `timeline.json` and `.srt` |
| [`scripts/synth_audio.py`](scripts/synth_audio.py) | Fast NumPy lo-fi bass bed (`78 BPM`) + synced SFX WAV synthesizer |
| [`scripts/render_video.py`](scripts/render_video.py) | Headless Chrome + `ffmpeg` 1080p renderer (uses LocalMaxxer `videoKit.js`) |
| [`scripts/upload_youtube.py`](scripts/upload_youtube.py) | Reusable YouTube Data API v3 uploader with OAuth refresh + thumb + `.srt` + playlist |
| [`episodes/ep03_index_funds/`](episodes/ep03_index_funds/) | Complete reference assets for Episode 3 (*Index Funds — Buy the Whole Farm at Once*) |
| [`Privacy.md`](Privacy.md) | Privacy policy hosted for Google Cloud OAuth Production mode |

---

## Quickstart

### 1. Install dependencies
```bash
pip install -r requirements.txt
# System requirements: ffmpeg, ffprobe, Google Chrome (or Chromium), Node.js (to compile LocalMaxxer videoKit.ts)
```

### 2. Compile LocalMaxxer's `videoKit.js` runtime (one-time)
```bash
git clone --depth 1 https://github.com/LocalMaxxer/LocalMaxxer.git /tmp/LocalMaxxer
npm --prefix /tmp/LocalMaxxer/app install --no-audit --no-fund
/tmp/LocalMaxxer/app/node_modules/.bin/tsc -p /tmp/LocalMaxxer/app/tsconfig.renderer.json
# Compiled JS lives in /tmp/LocalMaxxer/app/ui/js/
```

### 3. Build an episode
```bash
# 3a. Generate voiceover WAV via local audio.cpp (see prompts/02_audio_cpp_thaddeus_prompt.md)

# 3b. Align narration to beat/chapter timeline & generate exact .srt
python scripts/align_audio.py \
  --wav path/to/episode_thaddeus.wav \
  --beats path/to/beats.json \
  --out-dir build/ep03

# 3c. Synthesize lo-fi bass bed + synced SFX cues
python scripts/synth_audio.py \
  --timeline build/ep03/timeline.json \
  --out build/ep03/lofi_sfx.wav

# 3d. Render clean 1920x1080 caption-free MP4 (48 kHz AAC)
python scripts/render_video.py \
  --script episodes/ep03_index_funds/episode3_index_funds.js \
  --timeline build/ep03/timeline.json \
  --narration path/to/episode_thaddeus.wav \
  --bg-audio build/ep03/lofi_sfx.wav \
  --video-kit-dir /tmp/LocalMaxxer/app/ui/js \
  --out build/ep03/episode3_index_funds.mp4 \
  --fps 20
```

### 4. Upload to YouTube (reusable OAuth refresh token)
Set these environment variables (see [`config/youtube_oauth_setup.md`](config/youtube_oauth_setup.md)):
```bash
export YOUTUBE_CLIENT_ID="..."
export YOUTUBE_CLIENT_SECRET="..."
export YOUTUBE_REFRESH_TOKEN="..."

python scripts/upload_youtube.py \
  --video build/ep03/episode3_index_funds.mp4 \
  --metadata episodes/ep03_index_funds/metadata.json \
  --thumbnail episodes/ep03_index_funds/thumbnail.jpg \
  --captions episodes/ep03_index_funds/episode3_index_funds.srt
```

> **Note:** Never commit `.env`, OAuth tokens, client secrets, or raw large `.wav`/`.mp4` files. All are ignored in `.gitignore`.
