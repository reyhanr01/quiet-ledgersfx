"""
Quiet Ledger — Non-Musical Foley Synthesizer (Pure Python Stdlib)
Generates crisp warm WAV sound effects matching the brother's sfx.py concept:
  - whoosh_soft.wav   : smooth whip-pan transition whoosh
  - coin_clink.wav    : subtle metallic matte-gold coin drop/clink
  - lamp_click.wav    : tactile desk lamp click for opening/closing moments
  - step_soft.wav     : muted driveway/stair step thud
  - paper_rustle.wav  : gentle bill/envelope stack rustle
  - room_tone.wav     : warm cozy midnight ambient bed (filtered noise)
"""

import math
import random
import struct
import wave
from pathlib import Path

SR = 44100


def write_wav(path: Path, samples: list[float], sample_rate: int = SR):
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = min(1.0, 0.92 / peak) if peak > 0 else 1.0
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            val = int(max(-1.0, min(1.0, s * scale)) * 32767.0)
            frames.extend(struct.pack("<h", val))
        wf.writeframes(frames)


def make_whoosh(duration: float = 0.42, seed: int = 11) -> list[float]:
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    lp = 0.0
    bp_prev = 0.0
    for i in range(n):
        t = i / n
        env = math.sin(math.pi * t) ** 1.8
        noise = rng.uniform(-1.0, 1.0)
        # Sweep cutoff up then down for smooth cinematic whip-pan feel
        cutoff = 0.04 + 0.24 * math.sin(math.pi * t)
        lp += cutoff * (noise - lp)
        hp = lp - bp_prev
        bp_prev += 0.015 * hp
        out.append((lp * 0.65 + hp * 0.55) * env * 0.75)
    return out


def make_coin_clink(duration: float = 0.28, pitch_mult: float = 1.0) -> list[float]:
    n = int(SR * duration)
    out = []
    freqs = [1680 * pitch_mult, 2890 * pitch_mult, 4120 * pitch_mult, 5400 * pitch_mult]
    decays = [16.0, 22.0, 30.0, 38.0]
    amps = [0.45, 0.30, 0.16, 0.09]
    for i in range(n):
        t = i / SR
        s = 0.0
        for f, d, a in zip(freqs, decays, amps):
            s += a * math.sin(2.0 * math.pi * f * t) * math.exp(-d * t)
        # Tiny woody desk tap underneath
        tap = 0.30 * math.sin(2.0 * math.pi * 210 * t) * math.exp(-55.0 * t)
        env = min(1.0, t / 0.002)
        out.append((s + tap) * env)
    return out


def make_lamp_click(duration: float = 0.09, seed: int = 7) -> list[float]:
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    for i in range(n):
        t = i / SR
        c1 = math.exp(-160.0 * t) * (0.7 * rng.uniform(-1, 1) + 0.6 * math.sin(2 * math.pi * 1200 * t))
        c2 = 0.5 * math.exp(-200.0 * max(0.0, t - 0.022)) * (1.0 if t >= 0.022 else 0.0) * rng.uniform(-1, 1)
        out.append((c1 + c2) * 0.7)
    return out


def make_step_soft(duration: float = 0.16, seed: int = 3) -> list[float]:
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        thud = math.sin(2.0 * math.pi * (88.0 - 30.0 * min(1.0, t / 0.08)) * t) * math.exp(-26.0 * t)
        lp += 0.08 * (rng.uniform(-1, 1) - lp)
        out.append((thud * 0.75 + lp * math.exp(-32.0 * t) * 0.5) * 0.8)
    return out


def make_paper_rustle(duration: float = 0.30, seed: int = 19) -> list[float]:
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    prev = 0.0
    for i in range(n):
        t = i / n
        env = (math.sin(math.pi * t) ** 1.3) * (0.65 + 0.35 * math.sin(2 * math.pi * 9 * t))
        x = rng.uniform(-1.0, 1.0)
        hp = x - prev
        prev = x * 0.72
        out.append(hp * env * 0.38)
    return out


def make_room_tone(duration: float = 72.0, seed: int = 42) -> list[float]:
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    b = 0.0
    lp = 0.0
    for i in range(n):
        # Soft warm brown-noise midnight room tone with tiny breeze drift
        b = (b + 0.02 * rng.uniform(-1.0, 1.0)) / 1.02
        lp += 0.035 * (b - lp)
        t = i / SR
        swell = 0.88 + 0.12 * math.sin(2.0 * math.pi * t / 11.0)
        out.append(lp * 3.8 * swell)
    return out


def generate_all(out_dir: Path, duration: float = 72.0):
    out_dir.mkdir(parents=True, exist_ok=True)
    write_wav(out_dir / "whoosh_soft.wav", make_whoosh())
    write_wav(out_dir / "coin_clink_1.wav", make_coin_clink(pitch_mult=0.96))
    write_wav(out_dir / "coin_clink_2.wav", make_coin_clink(pitch_mult=1.04))
    write_wav(out_dir / "coin_clink_3.wav", make_coin_clink(pitch_mult=1.12))
    write_wav(out_dir / "lamp_click.wav", make_lamp_click())
    write_wav(out_dir / "step_soft.wav", make_step_soft())
    write_wav(out_dir / "paper_rustle.wav", make_paper_rustle())
    write_wav(out_dir / "room_tone.wav", make_room_tone(duration=duration))
    print(f"[sfx] Generated 8 foley assets in {out_dir}")


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "sounds"
    generate_all(target)
