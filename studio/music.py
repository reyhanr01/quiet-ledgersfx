"""
Quiet Ledger — Soft Royalty-Free Late-Night Ambient Music, Gentle Rain & Chime Foley
Pure Python stdlib (zero copyright claims, zero external dependencies).
"""

import math
import random
import struct
import wave
from pathlib import Path

SR = 44100


def write_wav(path: Path, samples: list[float], peak_limit: float = 0.90):
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = min(1.0, peak_limit / peak) if peak > 0 else 1.0
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for s in samples:
            v = int(max(-1.0, min(1.0, s * scale)) * 32767.0)
            buf.extend(struct.pack("<h", v))
        wf.writeframes(buf)


def make_soft_ambient_music(duration: float = 72.0) -> list[float]:
    """
    Ultra-soft late-night felt-piano / warm ambient pad progression:
      Fmaj7 -> Em7 -> Dm9 -> Cmaj7 (8 seconds per chord, slow gentle bloom)
    """
    chords = [
        # (bass, voice1, voice2, voice3, bell_note)
        (87.31, 174.61, 220.00, 261.63, 329.63),  # Fmaj7
        (82.41, 164.81, 196.00, 246.94, 293.66),  # Em7
        (73.42, 146.83, 174.61, 220.00, 329.63),  # Dm9
        (65.41, 130.81, 164.81, 196.00, 246.94),  # Cmaj7
    ]
    chord_len = 8.0
    n = int(SR * duration)
    out = [0.0] * n

    for i in range(n):
        t = i / SR
        c_idx = int(t // chord_len) % len(chords)
        ct = t % chord_len
        chord = chords[c_idx]

        # Smooth crossfade-like envelope within each 8s chord
        env = math.sin(math.pi * (ct / chord_len)) ** 0.72
        # Soft felt-piano pluck accent at start of each chord + gentle 4s upper note
        arp_t = ct % 4.0
        arp_env = math.exp(-1.55 * arp_t) * min(1.0, arp_t / 0.03)
        arp_freq = chord[4] if ct < 4.0 else chord[3] * 2.0

        # Warm fundamental + subtle soft 2nd harmonic (no harsh upper partials)
        pad = 0.0
        pad += 0.34 * math.sin(2 * math.pi * chord[0] * t)
        pad += 0.24 * math.sin(2 * math.pi * chord[1] * t)
        pad += 0.20 * math.sin(2 * math.pi * chord[2] * t)
        pad += 0.16 * math.sin(2 * math.pi * chord[3] * t)
        pad += 0.05 * math.sin(2 * math.pi * (chord[1] * 2.002) * t)  # gentle warmth detune

        # Whisper-soft felt piano chime over pad
        keys = 0.14 * (
            math.sin(2 * math.pi * arp_freq * t)
            + 0.22 * math.sin(2 * math.pi * arp_freq * 2.0 * t) * math.exp(-2.8 * arp_t)
        ) * arp_env

        # Slow breathing swell
        lfo = 0.88 + 0.12 * math.sin(2 * math.pi * t / 14.0)
        out[i] = (pad * env * 0.65 + keys) * lfo

    # Gentle low-pass smoothing pass so it feels dreamy, distant, and velvety
    lp = 0.0
    for i in range(n):
        lp += 0.065 * (out[i] - lp)
        out[i] = lp
    return out


def make_soft_rain(duration: float = 72.0, seed: int = 99) -> list[float]:
    """Subtle distant window rain patter (soft filtered noise + tiny sparse droplets)."""
    rng = random.Random(seed)
    n = int(SR * duration)
    out = [0.0] * n
    lp1 = 0.0
    lp2 = 0.0
    for i in range(n):
        w = rng.uniform(-1.0, 1.0)
        lp1 += 0.18 * (w - lp1)
        lp2 += 0.04 * (lp1 - lp2)
        hiss = (lp1 - lp2) * 0.55
        t = i / SR
        swell = 0.85 + 0.15 * math.sin(2 * math.pi * t / 9.5)
        out[i] = hiss * swell

    # Add gentle soft raindrop ticks occasionally
    for _ in range(int(duration * 4.5)):
        pos = rng.randint(0, max(1, n - 1800))
        freq = rng.uniform(900, 1900)
        amp = rng.uniform(0.06, 0.14)
        for k in range(1400):
            dt = k / SR
            out[pos + k] += amp * math.sin(2 * math.pi * freq * dt) * math.exp(-38.0 * dt)
    return out


def make_ding_gold(freq: float = 1046.5, duration: float = 0.85) -> list[float]:
    """Warm, soft, glass-like gold chime ('ding!') for positive highlights & badges."""
    n = int(SR * duration)
    out = []
    for i in range(n):
        t = i / SR
        attack = min(1.0, t / 0.008)
        s = (
            0.55 * math.sin(2 * math.pi * freq * t) * math.exp(-4.8 * t)
            + 0.25 * math.sin(2 * math.pi * (freq * 1.5) * t) * math.exp(-7.2 * t)
            + 0.14 * math.sin(2 * math.pi * (freq * 2.0) * t) * math.exp(-9.5 * t)
        )
        out.append(s * attack)
    return out


def make_ding_soft_warn(duration: float = 0.52) -> list[float]:
    """Subtle muted low-mid soft chime for warning callouts ($780 / mo, Payment Due)."""
    n = int(SR * duration)
    out = []
    for i in range(n):
        t = i / SR
        attack = min(1.0, t / 0.010)
        s = (
            0.60 * math.sin(2 * math.pi * 392.0 * t) * math.exp(-6.5 * t)
            + 0.28 * math.sin(2 * math.pi * 311.13 * t) * math.exp(-5.8 * t)
        )
        out.append(s * attack)
    return out


def generate_music_and_chimes(out_dir: Path, duration: float = 72.0):
    out_dir.mkdir(parents=True, exist_ok=True)
    write_wav(out_dir / "bg_pad_music.wav", make_soft_ambient_music(duration))
    write_wav(out_dir / "night_rain.wav", make_soft_rain(duration))
    write_wav(out_dir / "ding_gold_hi.wav", make_ding_gold(1174.66))   # D6 warm chime
    write_wav(out_dir / "ding_gold_mid.wav", make_ding_gold(987.77))   # B5 warm chime
    write_wav(out_dir / "ding_gold_low.wav", make_ding_gold(783.99))   # G5 warm chime
    write_wav(out_dir / "ding_warn.wav", make_ding_soft_warn())
    print(f"[music+dings] Generated ambient music, rain, and chimes in {out_dir}")


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "sounds"
    generate_music_and_chimes(target)
