# Prompt 02 — Local `audio.cpp` TTS Generation (Fish Audio S2 Pro / Thaddeus)

Use this exact prompt with your local Windows `audio.cpp` setup to generate the synced Thaddeus voiceover WAV from any episode SRT.

```text
Generate a synced TTS narration from the SRT below using my local audio.cpp setup:

- Server launcher: D:\audio.cpp\start_webui.bat (start it if http://127.0.0.1:8080/v1/models isn't running, using --ui --ui-management --models-root D:\audio.cpp\models --backend cuda)
- Model: fish-audio-s2-pro (D:\audio.cpp\models\Fish-Audio-S2-Pro-GGUF\fish-audio-s2-pro-q8_0.gguf)
- Voice: Thaddeus (D:\audio.cpp\voices\English\Thaddeus_en-announcervoice_M_1.wav)
- reference_text: "Current state of the art on-device TTS models sacrifice cloning quality, controllability, and multilingual performance for the ability to operate in real time on weaker hardware."
- Output WAV: D:\audio.cpp\output\<episode_name>.wav
- Reference script pattern: D:\audio.cpp\output\generate_thaddeus_tts.py
- Group SRT cues into natural sentences (split on pauses >= 0.5s or sentence ends so mid-sentence wraps stay smooth), use seed 42, trim silence edges, place segments on the SRT timeline without overlaps, and cache per-segment WAVs.
- [Optional] Speed-fit any segments that run long so the audio stays locked to exact SRT timestamps (pitch-preserving).
- [Optional] Upload the final WAV to my Google Drive and give me the link.

<paste SRT here>
```

## TTS Hygiene Notes
- Before generating audio, replace `Donke` → `Donkey`, `S&P 500` → `S and P Five Hundred`, and `ETF` → `E-T-F` inside the TTS input (keep `Donke` / `S&P 500` / `ETF` in the visual script and final `.srt`).
- After uploading the final WAV to Google Drive, run `scripts/align_audio.py` with `faster-whisper` (`base.en`) to snap every animation beat, chapter card, SFX cue, and the final `.srt` to the **actual** spoken timestamps inside the Thaddeus WAV.
