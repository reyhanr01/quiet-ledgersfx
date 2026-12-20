# Quiet Ledger

Automated short-form 3D video pipeline built for **Quiet Ledger** (`@.quietledger`), a money psychology storytelling channel on TikTok, Instagram Reels, and YouTube Shorts.

Instead of editing timelines by hand in CapCut or Premiere, every video is built as a deterministic **Three.js + HTML/CSS** webpage synced to local voiceover timestamps, rendered frame by frame in headless Chrome, and mixed with custom sound effects generated from scratch in Python.

![Quiet Ledger Cover](video_01_v3/renders/video_01_v3_cover.jpg)

---

## How It Works

```mermaid
flowchart LR
  A["Script JSON"] --> B["Kokoro-82M TTS"]
  B --> C["Faster-Whisper Word Timings"]
  C --> D["Three.js 3D + HUD Webpage"]
  C --> E["Python Procedural SFX + Music"]
  D --> F["Headless Chrome (30 fps)"]
  E --> G["FFmpeg Audio Mix (-14 LUFS)"]
  F --> H["Final 1080x1920 MP4"]
  G --> H
```

1. **Voiceover & Word Sync (`studio/tts_kokoro.py`)**  
   Local **Kokoro-82M** (`kokoro-onnx`, blended `78% am_michael + 22% bm_george`) turns each scene's script line into `.wav` audio. **Faster-Whisper** (`base.en`, `word_timestamps=True`) extracts the exact start and end timestamp of every spoken word into `timings.json`.
2. **Deterministic 3D Web Scenes (`studio/diorama3d.js`, `studio/motion.js`, `video_01_v3/index.html`)**  
   Every animation frame is a pure function of time `t` (`window.__seekTo(t)`). Beveled blocky 3D character rigs, lighting, wood/asphalt procedural textures, camera cuts, coin drops, split-screen spotlights, dynamic counters, and karaoke captions all pull trigger times straight from `timings.json`.
3. **Frame-by-Frame Capture (`studio/render.mjs`)**  
   **Playwright-Core** drives local Chrome with WebGL to capture `1080×1920` JPEG frames at `30 fps` and pipes them straight into **FFmpeg** (`H.264`).
4. **From-Scratch Procedural Audio (`studio/sfx.py`, `studio/music.py`, `studio/music_v3.py`)**  
   Zero external audio libraries and zero stock audio files—built with only Python's standard library (`math`, `random`, `struct`, `wave`). Every sound is generated mathematically from raw waveforms:
   - **Coin clinks & chimes (`coin_clink_*.wav`, `ding_gold_*.wav`):** Layered sine harmonics with exponential decay
   - **Whooshes & rain (`whoosh_fast.wav`, `night_rain.wav`):** Filtered noise with swept cutoffs and sparse droplet pings
   - **Impact sub-thumps & footsteps (`impact_sub.wav`, `step_soft.wav`):** Pitch-dropping sine envelopes
   - **Background music (`bg_pad_music.wav`, `bg_pulse_music.wav`):** Synthesized `Fmaj7 → Em7 → Dm9 → Cmaj7` chord progressions with sidechain-style swell and gentle felt-piano pulse
5. **Mixing & Loudness Leveling (`video_01_v3/mix_v3.py`, `studio/mix.py`)**  
   **FFmpeg** places every voice clip and SFX cue at its exact millisecond timestamp, applies gentle vocal EQ, layers the background music and rain softly underneath, and normalizes loudness (`loudnorm`) for mobile playback.

---

## Expressive Rig & HUD Kit (v2 / v3)

Built with reusable close-up character expressions (white sclera, specular eye glints, drooping eyelids, beveled 3D nose, 3-segment curved mouth) and HTML/CSS overlays (`studio/hud.css`):

| Stressed Alert Card | ECG Meter & Rule Card |
| :---: | :---: |
| ![Stressed Rig](studio/rig_test/stills/rig_stressed_alert.jpg) | ![Happy Rig](studio/rig_test/stills/rig_happy_rule.jpg) |

---

## Tech Stack

- **3D & Rendering:** Three.js (`0.160.0`), GSAP, Node.js, Playwright-Core (headless Chrome WebGL)
- **Voice & Alignment:** Kokoro-82M (`kokoro-onnx`), Faster-Whisper (`base.en`) in an isolated Python 3.12 `uv` venv
- **Audio & Video:** Pure Python stdlib waveform synthesis, FFmpeg (`imageio-ffmpeg`), Pillow (cover thumbnails)

---

## Project Structure

```text
quietledger/
├── PIPELINE.md          # Channel rules, visual standards & production workflow
├── brand/               # Profile logo assets
├── studio/
│   ├── diorama3d.js     # Reusable beveled 3D characters, props & canvas textures
│   ├── motion.js        # Deterministic easing, blinks, camera moves & whip-pans
│   ├── hud.css          # Timestamp pill, notification card, ECG meter & rule card
│   ├── render.mjs       # Headless Chrome frame renderer (stills / segment / render)
│   ├── tts_kokoro.py    # Kokoro-82M + Faster-Whisper word-timestamp pipeline
│   ├── sfx.py           # Pure-Python foley synthesizer
│   ├── music.py         # Ambient felt-piano pad, rain & chime synthesizer
│   ├── music_v3.py      # 98 BPM soft pulse, sub-impact, fast whoosh & riser
│   └── mix.py           # Reusable FFmpeg audio mixer
└── video_01_v3/         # Latest fast-paced 64s Video #1 composition & scripts
```

---

## Running Locally

```powershell
# 1. Install JS dependencies
npm --prefix studio install

# 2. Set up Python 3.12 voice + alignment environment (requires uv)
uv venv studio/kokoro_venv --python 3.12
uv pip install --python studio/kokoro_venv/Scripts/python.exe kokoro-onnx soundfile faster-whisper

# 3. Download Kokoro-82M model files into studio/kokoro_models/
#    - kokoro-v1.0.onnx
#    - voices-v1.0.bin

# 4. Generate voiceover, timestamps, SFX, and music
studio\kokoro_venv\Scripts\python.exe studio\tts_kokoro.py video_01_v3\scenes_script.json video_01_v3 warm_storyteller 1.15
python studio\sfx.py studio\sounds
python studio\music.py studio\sounds
python studio\music_v3.py

# 5. Preview stills -> render MP4 -> mix audio
node studio\render.mjs stills video_01_v3 <path-to-ffmpeg>
node studio\render.mjs render video_01_v3 <path-to-ffmpeg>
python video_01_v3\mix_v3.py
```

*(Earlier draft iterations `video_01/`, `video_01_3d/`, and `video_01_v2/` are kept locally in the repo history/folders for reference.)*
