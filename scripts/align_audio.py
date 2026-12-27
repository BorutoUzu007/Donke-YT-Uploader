#!/usr/bin/env python3
"""Align a voiceover WAV to script beats & chapter cards using faster-whisper.

Outputs:
  <out-dir>/words.json
  <out-dir>/timeline.json
  <out-dir>/<name>.srt
"""
import argparse
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("donke", "donkey"))


def find_phrase(words_norm, phrase, min_idx=0, max_idx=None):
    target = [norm(x) for x in phrase.split() if norm(x)]
    k = len(target)
    hi = (len(words_norm) - k + 1) if max_idx is None else min(len(words_norm) - k + 1, max_idx)
    best_i, best_score = min_idx, -1.0
    ref = " ".join(target)
    for i in range(min_idx, max(min_idx + 1, hi)):
        sc = SequenceMatcher(None, " ".join(words_norm[i : i + k]), ref).ratio()
        if sc > best_score:
            best_score = sc
            best_i = i
    return best_i, best_score


def fmt_srt(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def wrap_srt(text: str, width: int = 42) -> str:
    ws = text.split()
    lines, cur = [], ""
    for w in ws:
        nxt = f"{cur} {w}".strip()
        if cur and len(nxt) > width:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    if cur:
        lines.append(cur)
    if len(lines) <= 2:
        return "\n".join(lines)
    if len(" ".join(ws)) <= width * 2 + 6:
        mid = len(text) // 2
        best = min(range(len(ws)), key=lambda i: abs(len(" ".join(ws[: i + 1])) - mid))
        return " ".join(ws[: best + 1]) + "\n" + " ".join(ws[best + 1 :])
    return "\n".join(lines[:2])


def build_srt_cues(vo_start, vo_end, display_text, word_timings):
    disp_words = display_text.split()
    chunks, cur = [], []
    for w in disp_words:
        cur.append(w)
        char_len = sum(len(x) + 1 for x in cur)
        end_sent = bool(re.search(r'[.!?]["’”]?$', w))
        end_clause = bool(re.search(r'[,;:—]["’”]?$', w))
        if (end_sent and len(cur) >= 3) or (end_clause and char_len >= 42) or char_len >= 72:
            chunks.append(cur)
            cur = []
    if cur:
        if chunks and len(cur) <= 2:
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
    cues = []
    td, ts = len(disp_words), len(word_timings)
    idx = 0
    for ci, ch in enumerate(chunks):
        if ts == 0:
            s = vo_start + (vo_end - vo_start) * (idx / td)
            idx += len(ch)
            e = vo_start + (vo_end - vo_start) * (idx / td)
        else:
            i0 = max(0, min(ts - 1, int(round(idx * ts / td))))
            idx += len(ch)
            i1 = max(i0, min(ts - 1, int(round(idx * ts / td)) - 1))
            s = word_timings[i0][1]
            e = word_timings[i1][2]
        if ci == 0:
            s = max(vo_start, s)
        if e - s < 0.7:
            e = s + 0.7
        cues.append((s, e, wrap_srt(" ".join(ch))))
    for i in range(len(cues) - 1):
        if cues[i][1] > cues[i + 1][0] - 0.04:
            cues[i] = (cues[i][0], max(cues[i][0] + 0.4, cues[i + 1][0] - 0.04), cues[i][2])
    return cues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav", required=True, type=Path, help="Input narration WAV (e.g. Thaddeus output)")
    ap.add_argument("--beats", required=True, type=Path, help="JSON file with 'beats' and 'chapters'")
    ap.add_argument("--out-dir", required=True, type=Path, help="Output directory")
    ap.add_argument("--srt-name", default="captions.srt")
    ap.add_argument("--model", default="base.en")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    spec = json.loads(args.beats.read_text(encoding="utf-8"))
    beats = spec["beats"]
    chapters = spec.get("chapters", {})  # { "next_beat_id": {"id": "ch1", "act": 2, "title": "I — ..."} }

    # Decode via ffmpeg to bypass PyAV compatibility issues
    raw_pcm = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(args.wav), "-ar", "16000", "-ac", "1", "-f", "f32le", "-"]
    )
    audio_np = np.frombuffer(raw_pcm, dtype=np.float32)

    print(f"Transcribing {args.wav.name} with faster-whisper ({args.model})...", flush=True)
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_np, word_timestamps=True, vad_filter=False)
    all_words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                all_words.append([w.word.strip(), round(float(w.start), 3), round(float(w.end), 3)])
    dur = round(float(info.duration), 3)
    (args.out_dir / "words.json").write_text(json.dumps({"duration": dur, "words": all_words}, indent=2))
    print(f"Transcribed {len(all_words)} words across {dur:.2f}s", flush=True)

    wnorm = [norm(w[0]) for w in all_words]
    starts = []
    cursor = 0
    for b in beats:
        i0, sc = find_phrase(wnorm, b["start_phrase"], min_idx=cursor)
        starts.append((b, i0, sc))
        print(f"  {b['id']:18s}: word[{i0:4d}] = {all_words[i0][1]:6.2f}s (match={sc:.2f})")
        cursor = min(len(all_words) - 1, i0 + 12)

    timeline, srt_cues = [], []
    prev_end = 0.0
    for idx, (b, i0, _) in enumerate(starts):
        i1 = (starts[idx + 1][1] - 1) if idx + 1 < len(starts) else len(all_words) - 1
        vo_s = all_words[i0][1] if idx > 0 else max(0.0, all_words[0][1])
        vo_e = all_words[i1][2]
        bwords = all_words[i0 : i1 + 1]

        if b["id"] in chapters:
            ch = chapters[b["id"]]
            gap = vo_s - prev_end
            if gap >= 1.2:
                c_start, c_end = prev_end, vo_s
            else:
                c_start = max(prev_end - 0.8, 0.0)
                c_end = c_start + 2.2
                if timeline:
                    timeline[-1]["end"] = round(c_start, 3)
                    timeline[-1]["dur"] = round(timeline[-1]["end"] - timeline[-1]["start"], 3)
            timeline.append({
                "id": ch["id"], "type": "chapter", "act": ch["act"], "title": ch["title"],
                "start": round(c_start, 3), "end": round(c_end, 3), "dur": round(c_end - c_start, 3),
            })
            prev_end = c_end

        seg_start = 0.0 if idx == 0 else prev_end
        seg_end = dur if idx == len(starts) - 1 else vo_e
        timeline.append({
            "id": b["id"], "type": "vo", "act": b["act"],
            "start": round(seg_start, 3),
            "vo_start": round(vo_s, 3),
            "vo_end": round(vo_e, 3),
            "end": round(seg_end, 3),
            "dur": round(seg_end - seg_start, 3),
            "vo_dur": round(vo_e - vo_s, 3),
            "display": b["display"],
            "words": bwords,
        })
        prev_end = seg_end
        srt_cues.extend(build_srt_cues(vo_s, vo_e, b["display"], bwords))

    tl_path = args.out_dir / "timeline.json"
    tl_path.write_text(json.dumps({"total_duration": dur, "segments": timeline, "srt_count": len(srt_cues)}, indent=2))
    srt_path = args.out_dir / args.srt_name
    srt_lines = [f"{i}\n{fmt_srt(s)} --> {fmt_srt(e)}\n{txt}\n" for i, (s, e, txt) in enumerate(srt_cues, 1)]
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"Saved {tl_path} and {srt_path} ({len(srt_cues)} cues)")


if __name__ == "__main__":
    main()
