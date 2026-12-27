#!/usr/bin/env python3
"""Fast NumPy synthesizer for Donke Finance lo-fi bass bed (~ -26 dB) + SFX cues.

Avoids browser OfflineAudioContext convolver stalls on 8+ minute tracks.
"""
import argparse
import json
import wave
from pathlib import Path

import numpy as np

RATE = 48000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", required=True, type=Path, help="Path to timeline.json")
    ap.add_argument("--out", required=True, type=Path, help="Output stereo 48kHz WAV path")
    ap.add_argument("--bpm", type=float, default=78.0)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    tl = json.loads(args.timeline.read_text(encoding="utf-8"))
    dur = float(tl["total_duration"])
    n_samples = int(np.ceil(dur * RATE))
    segs = {s["id"]: s for s in tl["segments"]}

    rng = np.random.default_rng(args.seed)
    mix_L = np.zeros(n_samples, dtype=np.float32)
    mix_R = np.zeros(n_samples, dtype=np.float32)

    def add_mono(t0, sig, vol=1.0, pan=0.0):
        i0 = int(round(t0 * RATE))
        if i0 >= n_samples or i0 < 0:
            return
        m = min(len(sig), n_samples - i0)
        if m <= 0:
            return
        gl = vol * np.cos((pan + 1.0) * np.pi * 0.25)
        gr = vol * np.sin((pan + 1.0) * np.pi * 0.25)
        mix_L[i0 : i0 + m] += sig[:m] * gl
        mix_R[i0 : i0 + m] += sig[:m] * gr

    def env_exp(n, attack=0.005, decay=0.2):
        t = np.arange(n, dtype=np.float32) / RATE
        return np.clip(t / max(attack, 1e-4), 0.0, 1.0) * np.exp(-t / max(decay, 1e-4))

    hz = lambda m: 440.0 * (2.0 ** ((m - 69) / 12.0))

    # Warm lo-fi bass bed (Fmaj7 -> Dm7 -> Bbmaj7 -> C7)
    beat_s = 60.0 / args.bpm
    bar_s = 4.0 * beat_s
    roots = [41, 38, 46, 48]
    chords = [[53, 57, 60, 64], [50, 53, 57, 60], [58, 62, 65, 69], [60, 64, 67, 70]]

    tk = np.arange(int(0.28 * RATE), dtype=np.float32) / RATE
    kick = np.sin(2 * np.pi * (48 + 75 * np.exp(-tk / 0.04)) * tk) * np.exp(-tk / 0.11)
    th = np.arange(int(0.06 * RATE), dtype=np.float32) / RATE
    hat = rng.standard_normal(len(th)).astype(np.float32) * np.exp(-th / 0.014) * 0.25

    n_bars = int(np.ceil(dur / bar_s))
    for b in range(n_bars):
        ci = b % 4
        bt = b * bar_s
        for sub, vel in [(0.0, 1.0), (2.5, 0.72)]:
            tn = np.arange(int(beat_s * 2.2 * RATE), dtype=np.float32) / RATE
            f = hz(roots[ci])
            bass = (np.sin(2 * np.pi * f * tn) + 0.18 * np.sin(4 * np.pi * f * tn)) * env_exp(len(tn), 0.02, 0.85)
            add_mono(bt + sub * beat_s, bass, vol=0.055 * vel)
        tp = np.arange(int(bar_s * 0.96 * RATE), dtype=np.float32) / RATE
        pad = sum(np.sin(2 * np.pi * hz(note) * tp) for note in chords[ci]) / len(chords[ci])
        pad = pad * np.clip(tp / 0.08, 0, 1) * np.exp(-tp / 2.2)
        add_mono(bt, pad, vol=0.024, pan=-0.12 if ci % 2 == 0 else 0.12)
        add_mono(bt, kick, vol=0.038)
        add_mono(bt + 2.0 * beat_s, kick, vol=0.026)
        add_mono(bt + 1.0 * beat_s, hat, vol=0.032, pan=0.25)
        add_mono(bt + 3.0 * beat_s, hat, vol=0.032, pan=-0.25)

    # Clean SFX generators
    def sfx_pop(f0=420, f1=720, sd=0.09):
        t = np.arange(int(sd * RATE), dtype=np.float32) / RATE
        return np.sin(2 * np.pi * (f0 + (f1 - f0) * np.clip(t / sd, 0, 1)) * t) * env_exp(len(t), 0.004, 0.035)

    def sfx_paper(sd=0.22):
        noise = rng.standard_normal(int(sd * RATE)).astype(np.float32)
        return np.diff(noise, prepend=0) * env_exp(len(noise), 0.02, 0.08) * 0.6

    def sfx_ding(f=1046.5, sd=0.55):
        t = np.arange(int(sd * RATE), dtype=np.float32) / RATE
        return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2 * t)) * env_exp(len(t), 0.003, 0.22)

    def sfx_coin():
        s1, s2 = sfx_ding(1318.5, 0.22), sfx_ding(1760.0, 0.35)
        out = np.zeros(int(0.45 * RATE), dtype=np.float32)
        out[: len(s1)] += s1 * 0.6
        o2 = int(0.065 * RATE)
        out[o2 : o2 + len(s2)] += s2 * 0.8
        return out

    def sfx_whistle_drop(sd=0.65):
        t = np.arange(int(sd * RATE), dtype=np.float32) / RATE
        f = 1200 * np.exp(-t / 0.32)
        return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.clip(t / 0.02, 0, 1) * np.exp(-t / 0.35)

    def sfx_thud(sd=0.28):
        t = np.arange(int(sd * RATE), dtype=np.float32) / RATE
        f = 46 + 110 * np.exp(-t / 0.04)
        return (np.sin(2 * np.pi * np.cumsum(f) / RATE) + 0.25 * rng.standard_normal(len(t)).astype(np.float32)) * env_exp(len(t), 0.003, 0.09)

    def sfx_buzzer(sd=0.42):
        t = np.arange(int(sd * RATE), dtype=np.float32) / RATE
        return np.sign(np.sin(2 * np.pi * 155 * t)) * env_exp(len(t), 0.008, 0.25) * 0.35

    def sfx_whoosh(sd=0.38):
        n = int(sd * RATE)
        t = np.linspace(0, 1, n, dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * t)) ** 1.6  # clamp avoids float NaN click
        noise = rng.standard_normal(n).astype(np.float32)
        return np.convolve(noise, np.ones(18, dtype=np.float32) / 18, mode="same") * env * 1.1

    def sfx_chime():
        out = np.zeros(int(0.95 * RATE), dtype=np.float32)
        for i, note in enumerate([60, 64, 67, 72]):
            d = sfx_ding(hz(note), 0.65)
            o = int(i * 0.08 * RATE)
            m = min(len(d), len(out) - o)
            out[o : o + m] += d[:m] * 0.45
        return out

    def sfx_boing(sd=0.38):
        t = np.arange(int(sd * RATE), dtype=np.float32) / RATE
        f = 230 + 180 * np.sin(2 * np.pi * 12 * t) * np.exp(-t / 0.16)
        return np.sin(2 * np.pi * np.cumsum(f) / RATE) * env_exp(len(t), 0.004, 0.18)

    def sfx_wind(sd=3.8):
        n = int(sd * RATE)
        t = np.linspace(0, 1, n, dtype=np.float32)
        noise = rng.standard_normal(n).astype(np.float32)
        return np.convolve(noise, np.ones(45, dtype=np.float32) / 45, mode="same") * np.maximum(0.0, np.sin(np.pi * t)) * 0.5

    # Generic chapter-card pops for any episode
    for s in tl["segments"]:
        if s["type"] == "chapter":
            add_mono(s["start"] + 0.15, sfx_pop(360, 680, 0.11), 0.24)

    # Episode-3 specific beat cues if present (safe no-op for future episodes)
    if "act1_cold_open" in segs:
        s1a, s1b, s1c = segs["act1_cold_open"], segs["act1_pros"], segs["act1_haystack"]
        add_mono(s1a["start"] + 0.5, sfx_paper(), 0.22, -0.3)
        add_mono(s1a["start"] + 3.0, sfx_paper(), 0.20, 0.3)
        add_mono(s1a["start"] + s1a["dur"] * 0.38, sfx_ding(987.7), 0.22)
        add_mono(s1a["start"] + s1a["dur"] * 0.63, sfx_whistle_drop(), 0.20)
        add_mono(s1a["start"] + s1a["dur"] * 0.72, sfx_thud(), 0.30)
        add_mono(s1a["start"] + s1a["dur"] * 0.78, sfx_buzzer(), 0.16)
        for i in range(9):
            st = s1b["start"] + s1b["dur"] * 0.42 + i * ((s1b["dur"] * 0.58 * 0.65) / 9) + 0.15
            add_mono(st, sfx_thud(0.14) * 0.85, 0.20, -0.4 + (i % 5) * 0.2)
        add_mono(s1c["start"] + s1c["dur"] * 0.46, sfx_chime(), 0.26)
        add_mono(s1c["start"] + s1c["dur"] * 0.58, sfx_thud(), 0.22)
    if "act2_bucky" in segs:
        s2a, s2b = segs["act2_bucky"], segs["act2_basket"]
        add_mono(s2a["start"] + 2.0, sfx_coin(), 0.20)
        add_mono(s2a["start"] + s2a["dur"] * 0.45, sfx_wind(4.0), 0.18)
        add_mono(s2b["start"] + 0.2, sfx_whoosh(), 0.22)
        add_mono(s2b["start"] + s2b["dur"] * 0.44 + 2.2, sfx_coin(), 0.20, 0.2)
        add_mono(s2b["start"] + s2b["dur"] * 0.44 + 3.6, sfx_ding(1318.5, 0.35), 0.18)
    if "act3_conveyor" in segs:
        s3a, s3b = segs["act3_conveyor"], segs["act3_asymmetric"]
        add_mono(s3a["start"] + s3a["dur"] * 0.45, sfx_whoosh(), 0.20, -0.4)
        add_mono(s3a["start"] + s3a["dur"] * 0.70, sfx_chime(), 0.24, 0.2)
        add_mono(s3b["start"] + 2.2, sfx_thud(), 0.26, -0.3)
        add_mono(s3b["start"] + s3b["dur"] * 0.42, sfx_ding(1174.6), 0.22, 0.3)
    if "act4_ferdinand" in segs:
        s4a, s4b = segs["act4_ferdinand"], segs["act4_math"]
        add_mono(s4a["start"] + 0.4, sfx_whoosh(0.32), 0.18, 0.4)
        add_mono(s4a["start"] + s4a["dur"] * 0.38, sfx_paper(), 0.22)
        add_mono(s4b["start"] + s4b["dur"] * 0.46, sfx_ding(1046.5), 0.22, -0.25)
        add_mono(s4b["start"] + s4b["dur"] * 0.62, sfx_thud(0.24), 0.28, 0.25)
        add_mono(s4b["start"] + s4b["dur"] * 0.72, sfx_whistle_drop(0.45), 0.14, 0.4)
    if "act5_etf" in segs:
        s5a, s5b = segs["act5_etf"], segs["act5_dca"]
        add_mono(s5a["start"] + s5a["dur"] * 0.55, sfx_chime(), 0.20)
        add_mono(s5b["start"] + 0.4, sfx_thud(0.18), 0.24, -0.4)
        add_mono(s5b["start"] + s5b["dur"] * 0.25, sfx_wind(3.5), 0.14, -0.3)
        add_mono(s5b["start"] + s5b["dur"] * 0.72, sfx_coin(), 0.22, 0.2)
    if "act6_rules" in segs:
        s6a, s6b = segs["act6_rules"], segs["act6_hook"]
        d = s6a["dur"] / 3.0
        for i in range(3):
            add_mono(s6a["start"] + i * d + 0.1, sfx_pop(400 + i * 80, 760 + i * 80, 0.10), 0.24)
        add_mono(s6b["start"] + 0.2, sfx_boing(), 0.22)
        add_mono(s6b["end"] - 7.8, sfx_pop(900, 320, 0.035) * 0.8, 0.28)
        add_mono(s6b["end"] - 7.5, sfx_chime(), 0.26)

    # Smooth tail fade
    fo = min(n_samples, int(2.5 * RATE))
    fade = np.linspace(1.0, 0.0, fo, dtype=np.float32)
    mix_L[-fo:] *= fade
    mix_R[-fo:] *= fade

    stereo = np.empty(n_samples * 2, dtype=np.int16)
    stereo[0::2] = np.clip(mix_L, -0.95, 0.95) * 32767
    stereo[1::2] = np.clip(mix_R, -0.95, 0.95) * 32767

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(args.out), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(stereo.tobytes())
    print(f"Saved {args.out} ({args.out.stat().st_size / 1e6:.1f} MB, {dur:.1f}s)")


if __name__ == "__main__":
    main()
