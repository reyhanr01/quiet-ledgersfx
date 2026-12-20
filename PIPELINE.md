# Quiet Ledger (`@.quietledger`) — Viral 3D Video Pipeline (v3 Standard)

> **Remember this pipeline & every viral rule below for Video #2, #3, #4…**
> Modeled on the brother's `make-reel-stack.md` deterministic web-video engine (`Three.js 0.160.0` + headless Chrome + local **Kokoro-82M** + **Faster-Whisper** + Python foley/music + FFmpeg) **plus** the winning viral patterns analyzed from `@talib.notes`, `@explained.in.3d` (`100.2K` likes), `@oddlylogicalwhatifs`, and `@whatif.sim` (`158.5K` likes / `72.5K` saves).

## Brand Identity
- **Name:** Quiet Ledger (`@.quietledger`, watermark: `QUIET LEDGER`)
- **Niche:** Money Psychology & Quiet Wealth Stories
- **Platforms (cross-post one watermark-free `1080×1920` MP4):**
  - **TikTok** (Personal account, **61–66s** fast pacing to qualify for Creator Rewards!)
  - **Instagram Reels** (Creator account — affiliates, guides, DM funnels)
  - **YouTube Shorts** (Shorts pool + future long-form compilations)
- **Palette:** Charcoal `#0D0C0B` · Espresso Wood `#422D1F` · Cream `#F3EFE6` · Warm Gold `#E5BE67` · Alert Coral/Red `#EB5C48`

## Mandatory Pre-Video Check
**ALWAYS ask the user before generating each video:**
- Audio style for *this* video:
  1. **Voiceover + bold karaoke captions** *(default for 60s+ TikTok Creator Rewards)*
  2. **Text + ambient music/SFX** *(calm, silent, lower friction)*

## Viral Rules Learned From Reference Reels
1. **Start with an EXTREME emotional close-up (first 0–2s):** Fill ~70% of the frame with our upgraded expressive blocky face (**white sclera + dark pupils + white specular eye glints + drooping eyelids + 3D nose + curved frown/smile mouth**) so emotion lands instantly.
2. **Instant 1-second dark-mode UI premise (`studio/hud.css`):**
   - Timestamp pill (`.ql-time-pill`: **`2:47 AM`**, **`PAYDAY · 9:00 AM`**)
   - Slightly tilted phone notification card (`.ql-notif-card`: **`BANK ALERT · -$780.00`**, **`DIRECT DEPOSIT · +$10,000`**)
3. **Live game-like HUD meters (`studio/hud.css`):**
   - Animated ECG heartbeat meter (`.ql-ecg-pill`: **`HEART RATE · 126 BPM`**) during stressed/debt scenes
   - Cream rule card (`.ql-rule-card`: **`QUIET RULE #1 · PAY YOURSELF FIRST`**) for the bookmarkable takeaway
   - Animated live dollar counters (`$8,000 → $47,000`) & sparklines
4. **Comment-bait / dilemma hook & caption:** Open with a relatable personal gut-check (*"Be honest…"*, *"Would you rather…"*) so viewers debate in the comments.
5. **Fast-paced flashy rhythm:**
   - **Kokoro-82M `warm_storyteller`** (`78% am_michael + 22% bm_george`) at **`1.14×–1.16×` speed**, `0.06s` scene gaps, targeting **61–65s** total!
   - **Multi-shot cuts every 1.6–2.8s**, golden shockwave rings, subtle impact micro-shakes, crimson stress flush/vignette, dynamic split-screen spotlights.
   - **2–3 word bold karaoke captions** (gold active pop OR solid highlight box `.ql-caption-box`).
   - **No floating soap bubbles!** Clean air, wood-grain & asphalt textures, feathered radial glow sprites, soft moonlit gradients.
   - **Soft modern 98 BPM ambient pulse + gentle rain + synced impacts/chimes/coins** (well beneath voiceover loudness, mastered to `-14 LUFS` target).

## Studio Files (`c:\Users\tbnrr\sightline\quietledger\`)
- `studio/diorama3d.js` — Upgraded expressive beveled Three.js character rig (glints, eyelids, nose, curved mouth) + props/textures
- `studio/hud.css` — Reusable viral HUD overlays (time pill, tilted notif card, ECG meter, rule card, highlight-box captions)
- `studio/motion.js` & `studio/render.mjs` — Deterministic easing, cameras, whip-pans & headless Chrome renderer (`stills`, `segment`, `render`)
- `studio/tts_kokoro.py` — Local Kokoro-82M voiceover + Faster-Whisper word-level alignment (`studio/kokoro_venv`)
- `studio/sfx.py`, `studio/music.py`, `studio/music_v3.py`, `studio/mix.py` — Pure-stdlib audio synth & FFmpeg mixer
- `video_01_v3/renders/video_01_v3_quiet_ledger.mp4` — **Ready-to-post Video #1 (63.99s, fast flashy 3D)**
