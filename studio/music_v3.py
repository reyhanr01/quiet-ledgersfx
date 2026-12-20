"""
Quiet Ledger v3 — Upbeat Soft Motion-Design Pulse, Impact Thump, Fast Whoosh & Riser
Pure Python stdlib (100% royalty-free, zero copyright claims).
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


def make_upbeat_soft_pulse(duration: float = 78.0, bpm: float = 98.0) -> list[float]:
    """Modern soft sleek ambient pulse (~98 BPM): warm chords + subtle kick/tick momentum."""
    chords = [
        (87.31, 174.61, 220.00, 261.63, 329.63),  # Fmaj7
        (82.41, 164.81, 196.00, 246.94, 293.66),  # Em7
        (73.42, 146.83, 174.61, 220.00, 329.63),  # Dm9
        (65.41, 130.81, 164.81, 196.00, 246.94),  # Cmaj7
    ]
    beat = 60.0 / bpm
    bar = beat * 4.0
    chord_len = bar * 2.0  # 2 bars per chord (~4.9s)
    rng = random.Random(77)
    n = int(SR * duration)
    out = [0.0] * n

    for i in range(n):
        t = i / SR
        c_idx = int(t // chord_len) % len(chords)
        ct = t % chord_len
        chord = chords[c_idx]

        # Smooth pad with slight sidechain-like duck on each beat for modern groove!
        b_phase = (t % beat) / beat
        sidechain = 0.62 + 0.38 * min(1.0, b_phase / 0.28)
        env = (math.sin(math.pi * (ct / chord_len)) ** 0.55) * sidechain

        pad = (
            0.30 * math.sin(2 * math.pi * chord[0] * t)
            + 0.22 * math.sin(2 * math.pi * chord[1] * t)
            + 0.18 * math.sin(2 * math.pi * chord[2] * t)
            + 0.14 * math.sin(2 * math.pi * chord[3] * t)
        ) * env

        # Soft dreamy felt-piano eighth-note pulse
        step_len = beat * 0.5
        st = t % step_len
        s_idx = int(t // step_len) % 4
        note = chord[[1, 2, 4, 3][s_idx]] * (2.0 if s_idx == 2 else 1.0)
        arp = 0.11 * math.sin(2 * math.pi * note * t) * math.exp(-5.8 * st) * min(1.0, st / 0.01)

        # Whisper-soft muffled low kick thump on beats 1 & 3 (gentle momentum, never distracting!)
        kick_t = t % (beat * 2.0)
        kick_f = 95.0 - 48.0 * min(1.0, kick_t / 0.09)
        kick = 0.32 * math.sin(2 * math.pi * kick_f * kick_t) * math.exp(-16.0 * kick_t)

        # Ultra-soft muted tick on off-beats
        hat_t = (t + step_len) % beat
        hat = 0.035 * rng.uniform(-1.0, 1.0) * math.exp(-75.0 * hat_t)

        out[i] = pad * 0.58 + arp + kick + hat

    lp = 0.0
    for i in range(n):
        lp += 0.11 * (out[i] - lp)
        out[i] = lp
    return out


def make_impact_sub(duration: float = 0.48) -> list[float]:
    """Crisp warm cinema bass-pop for big number/callout impacts."""
    n = int(SR * duration)
    out = []
    for i in range(n):
        t = i / SR
        f = 135.0 * math.exp(-5.5 * t) + 46.0
        env = math.exp(-7.8 * t) * min(1.0, t / 0.006)
        snap = 0.25 * math.sin(2 * math.pi * 880 * t) * math.exp(-42.0 * t)
        out.append((math.sin(2 * math.pi * f * t) * 0.85 + snap) * env)
    return out


def make_whoosh_fast(duration: float = 0.22, seed: int = 23) -> list[float]:
    """Tight snappy whip-pan cut whoosh."""
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    lp = 0.0
    prev = 0.0
    for i in range(n):
        u = i / n
        env = math.sin(math.pi * u) ** 1.4
        noise = rng.uniform(-1.0, 1.0)
        cutoff = 0.06 + 0.38 * math.sin(math.pi * u)
        lp += cutoff * (noise - lp)
        hp = lp - prev
        prev += 0.03 * hp
        out.append((lp * 0.55 + hp * 0.65) * env * 0.85)
    return out


def make_riser_short(duration: float = 0.55, seed: int = 31) -> list[float]:
    """Short smooth golden anticipation swell into key reveals."""
    rng = random.Random(seed)
    n = int(SR * duration)
    out = []
    lp = 0.0
    for i in range(n):
        u = i / n
        t = i / SR
        env = (u ** 2.2) * (1.0 - max(0.0, (u - 0.92) / 0.08))
        noise = rng.uniform(-1.0, 1.0)
        cutoff = 0.04 + 0.30 * u
        lp += cutoff * (noise - lp)
        tone = 0.28 * math.sin(2 * math.pi * (240.0 + 360.0 * u * u) * t)
        out.append((lp * 0.55 + tone) * env * 0.72)
    return out


if __name__ == "__main__":
    out_dir = Path(r"c:\Users\tbnrr\sightline\quietledger\studio\sounds")
    write_wav(out_dir / "bg_pulse_music.wav", make_upbeat_soft_pulse())
    write_wav(out_dir / "impact_sub.wav", make_impact_sub())
    write_wav(out_dir / "whoosh_fast.wav", make_whoosh_fast())
    write_wav(out_dir / "riser_short.wav", make_riser_short())
    print("[v3 sfx] Generated upbeat pulse, impact sub, fast whoosh, and riser")
