"""
Quiet Ledger Studio — Local Kokoro-82M Voiceover + Faster-Whisper Word Timings
Runs inside studio/kokoro_venv (Python 3.12). 100% free, local, commercial-safe.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel

BASE_STUDIO = Path(__file__).resolve().parent
MODEL_PATH = BASE_STUDIO / "kokoro_models" / "kokoro-v1.0.onnx"
VOICES_PATH = BASE_STUDIO / "kokoro_models" / "voices-v1.0.bin"

LEAD_IN = 0.14
PAUSE_BETWEEN = 0.26
CROSSFADE = 0.30
TAIL_HOLD = 1.05


def find_ffmpeg() -> str:
    # Prefer system Python's imageio_ffmpeg binary if available
    candidates = [
        Path(r"C:\Users\tbnrr\AppData\Roaming\Python\Python315\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return "ffmpeg"


def normalize_word(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def align_words_to_script(script_text: str, whisper_words: list[dict], dur: float) -> list[dict]:
    """Keep crisp script spelling/punctuation while borrowing exact Whisper timestamps."""
    tokens = script_text.split()
    if not whisper_words:
        step = max(dur - 0.1, 0.4) / max(len(tokens), 1)
        return [{"text": tok, "start": i * step, "end": (i + 1) * step} for i, tok in enumerate(tokens)]

    aligned = []
    w_idx = 0
    for i, tok in enumerate(tokens):
        nt = normalize_word(tok)
        matched = None
        for look in range(w_idx, min(w_idx + 4, len(whisper_words))):
            nw = normalize_word(whisper_words[look]["word"])
            if nt and nw and (nt == nw or nt.startswith(nw) or nw.startswith(nt)):
                matched = whisper_words[look]
                w_idx = look + 1
                break
        if matched:
            aligned.append({"text": tok, "start": float(matched["start"]), "end": float(matched["end"])})
        else:
            # Interpolate smoothly from neighbor
            prev_end = aligned[-1]["end"] if aligned else 0.0
            frac = (i + 1) / max(len(tokens), 1)
            est_end = min(dur, max(prev_end + 0.18, frac * dur))
            aligned.append({"text": tok, "start": prev_end, "end": est_end})
    return aligned


def generate_video_voice(scenes_json: Path, out_dir: Path, voice_name: str = "am_michael", speed: float = 1.03):
    scenes = json.loads(scenes_json.read_text(encoding="utf-8"))
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    print(f"[kokoro] Loading model from {MODEL_PATH}...")
    kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))

    # Soft, warm blended storyteller voice: 75% am_michael + 25% bm_george (natural warmth, not robotic!)
    if voice_name == "warm_storyteller":
        v_a = kokoro.get_voice_style("am_michael")
        v_b = kokoro.get_voice_style("bm_george")
        voice_style = 0.78 * v_a + 0.22 * v_b
    elif voice_name == "soft_female":
        voice_style = kokoro.get_voice_style("af_heart")
    else:
        voice_style = kokoro.get_voice_style(voice_name)

    print("[whisper] Loading faster-whisper base.en for exact word alignment...")
    whisper = WhisperModel("base.en", device="cpu", compute_type="int8")

    # Quick trim helper to kill leading/trailing dead silence so pacing feels crisp & alive
    def trim_silence(samples: np.ndarray, sr: int, thresh: float = 0.008) -> np.ndarray:
        idx = np.where(np.abs(samples) > thresh)[0]
        if len(idx) == 0:
            return samples
        pad_l = int(0.04 * sr)
        pad_r = int(0.06 * sr)
        a = max(0, idx[0] - pad_l)
        b = min(len(samples), idx[-1] + pad_r)
        return samples[a:b]

    scene_timings = []
    for sc in scenes:
        sid = sc["id"]
        text = sc["text"]
        # Use slightly softer natural prose punctuation for Kokoro prosody
        out_wav = audio_dir / f"vo_{sid:02d}.wav"
        print(f"[kokoro] Scene {sid}: {text}")
        samples, sr = kokoro.create(text, voice=voice_style, speed=speed, lang="en-us")
        samples = trim_silence(np.asarray(samples, dtype=np.float32), sr)
        sf.write(str(out_wav), samples, sr)
        dur = len(samples) / float(sr)

        # Pass resampled 16kHz float32 numpy array directly (skips PyAV completely!)
        if sr != 16000:
            new_len = max(1, int(round(len(samples) * 16000.0 / sr)))
            audio_16k = np.interp(
                np.linspace(0.0, 1.0, new_len, endpoint=False),
                np.linspace(0.0, 1.0, len(samples), endpoint=False),
                samples,
            ).astype(np.float32)
        else:
            audio_16k = samples

        segments, _ = whisper.transcribe(audio_16k, word_timestamps=True, language="en")
        w_words = []
        for seg in segments:
            if seg.words:
                for w in seg.words:
                    w_words.append({"word": w.word.strip(), "start": w.start, "end": w.end})

        words = align_words_to_script(text, w_words, dur)
        (audio_dir / f"vo_{sid:02d}.json").write_text(json.dumps(words, indent=2), encoding="utf-8")

        scene_timings.append({
            "id": sid,
            "image": sc.get("image", ""),
            "audio": str(out_wav),
            "vo_duration": dur,
            "words": words,
            "gold_words": sc.get("gold_words", []),
            "text": text,
        })

    # Compute crisp global timeline
    t_cursor = 0.0
    for i, sc in enumerate(scene_timings):
        pause = sc.get("pause", PAUSE_BETWEEN)
        if i == 0:
            vo_local = LEAD_IN
            clip_dur = vo_local + sc["vo_duration"] + PAUSE_BETWEEN + CROSSFADE * 0.5
        elif i == len(scene_timings) - 1:
            vo_local = CROSSFADE * 0.5 + 0.08
            clip_dur = vo_local + sc["vo_duration"] + TAIL_HOLD
        else:
            vo_local = CROSSFADE * 0.5 + 0.08
            clip_dur = vo_local + sc["vo_duration"] + pause + CROSSFADE * 0.5

        sc["clip_start_global"] = t_cursor
        sc["vo_start_global"] = t_cursor + vo_local
        sc["clip_duration"] = clip_dur
        t_cursor += clip_dur - (CROSSFADE if i < len(scene_timings) - 1 else 0.0)

    total_dur = t_cursor
    payload = {
        "voice": voice_name,
        "speed": speed,
        "total_duration": total_dur,
        "scenes": scene_timings,
    }
    out_meta = out_dir / "timings.json"
    out_meta.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\n[timeline] Total duration = {total_dur:.2f}s (voice={voice_name}, speed={speed})")
    for sc in scene_timings:
        print(f"  Scene {sc['id']}: clip={sc['clip_start_global']:.2f}s ({sc['clip_duration']:.2f}s) | vo={sc['vo_start_global']:.2f}s ({sc['vo_duration']:.2f}s)")


if __name__ == "__main__":
    s_json = Path(sys.argv[1])
    o_dir = Path(sys.argv[2])
    v_name = sys.argv[3] if len(sys.argv) > 3 else "warm_storyteller"
    spd = float(sys.argv[4]) if len(sys.argv) > 4 else 1.03
    generate_video_voice(s_json, o_dir, v_name, spd)
