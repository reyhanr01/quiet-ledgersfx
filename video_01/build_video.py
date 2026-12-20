"""
Quiet Ledger (@.quietledger) — Reusable 9:16 Video Builder
Modes supported:
  - "voiceover" : Edge-TTS narration + word-synced cream/gold captions + soft ambient bed
  - "ambient"   : Silent text-only pacing + soft ambient bed (no voiceover)

Outputs:
  - video_01_quiet_ledger.mp4  (1080x1920, 30fps, H.264/AAC, watermark-free for TikTok/IG/YT)
  - video_01_cover.jpg         (1080x1920 grid cover thumbnail)
  - captions.ass               (editable ASS subtitles)
"""

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

# ── Configuration ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
SCENES_DIR = BASE_DIR / "scenes"
AUDIO_DIR = BASE_DIR / "audio"
CLIPS_DIR = BASE_DIR / "clips"
OUT_VIDEO = BASE_DIR / "video_01_quiet_ledger.mp4"
OUT_COVER = BASE_DIR / "video_01_cover.jpg"
OUT_ASS = BASE_DIR / "captions.ass"
OUT_META = BASE_DIR / "timings.json"

WIDTH, HEIGHT, FPS = 1080, 1920, 30
VOICE = "en-US-AndrewNeural"  # warm, calm, grounded storytelling voice
RATE = "-6%"
PITCH = "-1Hz"
CROSSFADE = 0.45
PAUSE_BETWEEN_SCENES = 0.45
LEAD_IN = 0.25
TAIL_HOLD = 1.6

WATERMARK_TEXT = "Q U I E T   L E D G E R"

# Colors (ASS uses &HAABBGGRR)
CREAM_ASS = "&H00E6EFF3"   # #F3EFE6
GOLD_ASS = "&H0067BEE5"    # #E5BE67
OUTLINE_ASS = "&H000B0C0D" # #0D0C0B
WATERMARK_ASS = "&H66E6EFF3"

SCENES = [
    {
        "id": 1,
        "image": "scene_01.jpg",
        "motion": "zoom_in",
        "text": "Two coworkers got the exact same ten-thousand-dollar raise on a Friday afternoon.",
        "gold_words": {"ten-thousand-dollar", "raise", "exact", "same"},
    },
    {
        "id": 2,
        "image": "scene_02.jpg",
        "motion": "zoom_out",
        "text": "By Monday morning, the first one drove into the lot in a brand-new SUV. Same commute. Different monthly payment.",
        "gold_words": {"brand-new", "suv", "payment", "different"},
    },
    {
        "id": 3,
        "image": "scene_03.jpg",
        "motion": "pan_right",
        "text": "The second one kept his old sedan, went home, and split the raise before he ever saw it.",
        "gold_words": {"split", "raise", "kept", "old"},
    },
    {
        "id": 4,
        "image": "scene_04.jpg",
        "motion": "zoom_in",
        "text": "Two thousand for life. Better food, a trip, breathing room. The other eight thousand quietly vanished into savings and investments.",
        "gold_words": {"eight", "thousand", "quietly", "savings", "investments"},
    },
    {
        "id": 5,
        "image": "scene_05.jpg",
        "motion": "pan_up",
        "text": "Here is the strange part nobody warns you about. A raise does not make you richer. It just raises the floor of what feels normal.",
        "gold_words": {"richer", "raises", "floor", "normal"},
    },
    {
        "id": 6,
        "image": "scene_06.jpg",
        "motion": "zoom_in",
        "text": "Six months later, the SUV felt ordinary. The payment did not.",
        "gold_words": {"ordinary", "payment"},
    },
    {
        "id": 7,
        "image": "scene_07.jpg",
        "motion": "zoom_out",
        "text": "Meanwhile, the quiet coworker bought something you cannot park in a driveway. Months of his own life where he did not have to panic.",
        "gold_words": {"months", "own", "life", "panic"},
    },
    {
        "id": 8,
        "image": "scene_08.jpg",
        "motion": "zoom_in",
        "text": "Five years later, they earned the exact same salary. One needed next Friday's paycheck to survive. The other did not.",
        "gold_words": {"same", "salary", "survive", "other"},
    },
    {
        "id": 9,
        "image": "scene_09.jpg",
        "motion": "zoom_out",
        "text": "The raise was never the test. The gap between what you earn and what you keep is. Save this before your next paycheck.",
        "gold_words": {"gap", "earn", "keep", "save"},
    },
]

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def run_cmd(cmd: list[str], desc: str) -> str:
    print(f"[run] {desc}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("STDOUT:", res.stdout[-2000:])
        print("STDERR:", res.stderr[-2000:])
        raise RuntimeError(f"Command failed ({desc}): exit {res.returncode}")
    return res.stderr


def get_duration(media_path: Path) -> float:
    res = subprocess.run(
        [FFMPEG, "-i", str(media_path)],
        capture_output=True,
        text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", res.stderr)
    if not m:
        raise RuntimeError(f"Could not read duration for {media_path}")
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + s


def normalize_word(w: str) -> str:
    return re.sub(r"[^a-z0-9\-]", "", w.lower()).strip("-")


async def generate_voiceover_files():
    """Generate per-scene Edge-TTS mp3 + exact word boundary timestamps."""
    import edge_tts

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    scene_timings = []

    for sc in SCENES:
        sid = sc["id"]
        out_mp3 = AUDIO_DIR / f"vo_{sid:02d}.mp3"
        out_words = AUDIO_DIR / f"vo_{sid:02d}.json"

        print(f"[tts] Scene {sid}: {sc['text']}")
        communicate = edge_tts.Communicate(
            sc["text"],
            voice=VOICE,
            rate=RATE,
            pitch=PITCH,
            boundary="WordBoundary",
        )
        words = []
        audio_bytes = bytearray()

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_bytes.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                # offsets & durations are in 100-nanosecond ticks
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append(
                    {
                        "text": chunk["text"],
                        "start": start_s,
                        "end": start_s + dur_s,
                    }
                )

        out_mp3.write_bytes(bytes(audio_bytes))
        dur = get_duration(out_mp3)

        # Fallback linear word timing if WordBoundary wasn't emitted
        if not words:
            tokens = sc["text"].split()
            step = max(dur - 0.15, 0.5) / max(len(tokens), 1)
            for idx, tok in enumerate(tokens):
                words.append(
                    {
                        "text": tok,
                        "start": idx * step,
                        "end": (idx + 1) * step,
                    }
                )

        out_words.write_text(json.dumps(words, indent=2), encoding="utf-8")
        scene_timings.append(
            {
                "id": sid,
                "image": sc["image"],
                "motion": sc["motion"],
                "audio": str(out_mp3),
                "vo_duration": dur,
                "words": words,
                "gold_words": sorted(sc["gold_words"]),
                "text": sc["text"],
            }
        )

    return scene_timings


def fmt_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def chunk_words_for_captions(words: list[dict], max_words: int = 4, max_chars: int = 24):
    chunks = []
    cur = []
    cur_len = 0
    for w in words:
        tok = w["text"].strip()
        if not tok:
            continue
        add_len = len(tok) + (1 if cur else 0)
        # Break on sentence punctuation or length limit
        should_break = cur and (len(cur) >= max_words or cur_len + add_len > max_chars)
        if should_break:
            chunks.append(cur)
            cur = []
            cur_len = 0
        cur.append(w)
        cur_len += len(tok) + (1 if len(cur) > 1 else 0)
        if tok.endswith((".", "?", "!", ":")):
            chunks.append(cur)
            cur = []
            cur_len = 0
    if cur:
        chunks.append(cur)
    return chunks


def build_ass_subtitles(scene_timings: list[dict], total_duration: float):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {WIDTH}
PlayResY: {HEIGHT}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Segoe UI,68,{CREAM_ASS},{GOLD_ASS},{OUTLINE_ASS},&H90000000,-1,0,0,0,100,100,1,0,1,6,3,2,90,90,410,1
Style: Watermark,Segoe UI,28,{WATERMARK_ASS},{WATERMARK_ASS},{OUTLINE_ASS},&H00000000,-1,0,0,0,100,100,3,0,1,2,0,2,80,80,220,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    # Subtle persistent brand watermark above TikTok/IG bottom UI
    lines.append(
        f"Dialogue: 0,0:00:00.00,{fmt_ass_time(total_duration)},Watermark,,0,0,0,,{WATERMARK_TEXT}\n"
    )

    for sc in scene_timings:
        offset = sc["vo_start_global"]
        gold_set = set(sc["gold_words"])
        # Re-align punctuation from the original script onto word boundary tokens
        raw_tokens = sc["text"].split()
        words = sc["words"]

        # Map original punctuation back when token counts match nicely
        enriched = []
        raw_idx = 0
        for w in words:
            display = w["text"].strip()
            norm = normalize_word(display)
            # look ahead up to 2 tokens for matching punctuation
            for look in range(raw_idx, min(raw_idx + 3, len(raw_tokens))):
                if normalize_word(raw_tokens[look]) == norm:
                    display = raw_tokens[look]
                    raw_idx = look + 1
                    break
            enriched.append(
                {
                    "text": display,
                    "start": offset + w["start"],
                    "end": offset + w["end"],
                }
            )

        chunks = chunk_words_for_captions(enriched, max_words=4, max_chars=24)
        for idx, ch in enumerate(chunks):
            c_start = ch[0]["start"]
            c_end = ch[-1]["end"]
            # Hold slightly until next chunk starts for smooth reading
            if idx + 1 < len(chunks):
                nxt_start = chunks[idx + 1][0]["start"]
                if nxt_start - c_end < 0.40:
                    c_end = nxt_start
                else:
                    c_end += 0.20
            else:
                c_end += 0.30

            parts = []
            for w in ch:
                txt = w["text"]
                nw = normalize_word(txt)
                if nw in gold_set:
                    parts.append(f"{{\\c{GOLD_ASS}}}{txt}{{\\c{CREAM_ASS}}}")
                else:
                    parts.append(txt)
            # Subtle quick pop-in animation
            anim = "{\\fscx96\\fscy96\\t(0,85,\\fscx100\\fscy100)}"
            caption_text = anim + " ".join(parts)
            lines.append(
                f"Dialogue: 1,{fmt_ass_time(c_start)},{fmt_ass_time(c_end)},Caption,,0,0,0,,{caption_text}\n"
            )

    OUT_ASS.write_text("".join(lines), encoding="utf-8")
    print(f"[ass] Wrote {OUT_ASS}")


def make_scene_clip(image_path: Path, out_clip: Path, duration: float, motion: str):
    """Render one smooth 1080x1920 30fps Ken Burns clip from a static keyframe."""
    frames = max(1, int(round(duration * FPS)))
    # Pre-scale to 2x oversampled canvas for jitter-free smooth zoompan
    sw, sh = 1440, 2560
    if motion == "zoom_in":
        z_expr = f"1.0+0.08*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif motion == "zoom_out":
        z_expr = f"1.08-0.08*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif motion == "pan_up":
        z_expr = "1.08"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = f"(ih-ih/zoom)*(1.0-(on/{frames}))"
    elif motion == "pan_right":
        z_expr = "1.07"
        x_expr = f"(iw-iw/zoom)*(on/{frames})"
        y_expr = "ih/2-(ih/zoom/2)"
    else:
        z_expr = f"1.0+0.06*(on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"

    vf = (
        f"scale={sw}:{sh}:force_original_aspect_ratio=increase,"
        f"crop={sw}:{sh},"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"format=yuv420p"
    )
    cmd = [
        FFMPEG, "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf", vf,
        "-t", f"{duration:.3f}",
        "-r", str(FPS),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "17",
        "-pix_fmt", "yuv420p",
        str(out_clip),
    ]
    run_cmd(cmd, f"scene clip {out_clip.name} ({duration:.2f}s, {motion})")


def assemble_final_video(scene_timings: list[dict], total_duration: float):
    """Crossfade video clips, build master VO + soft night ambient bed, burn captions."""
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    clip_paths = []
    for sc in scene_timings:
        cp = CLIPS_DIR / f"clip_{sc['id']:02d}.mp4"
        make_scene_clip(SCENES_DIR / sc["image"], cp, sc["clip_duration"], sc["motion"])
        clip_paths.append(cp)

    # 1) Crossfade video clips into silent master video
    silent_video = BASE_DIR / "tmp_silent.mp4"
    inputs = []
    for cp in clip_paths:
        inputs.extend(["-i", str(cp)])

    vf_parts = []
    prev_label = "0:v"
    running_offset = 0.0
    for i in range(1, len(scene_timings)):
        running_offset += scene_timings[i - 1]["clip_duration"] - CROSSFADE
        out_label = f"v{i}"
        vf_parts.append(
            f"[{prev_label}][{i}:v]xfade=transition=fade:duration={CROSSFADE:.3f}:offset={running_offset:.3f}[{out_label}]"
        )
        prev_label = out_label

    # Gentle fade in & fade out at ends
    final_fade_start = max(0.0, total_duration - 1.1)
    vf_parts.append(
        f"[{prev_label}]fade=t=in:st=0:d=0.4,fade=t=out:st={final_fade_start:.3f}:d=1.1,format=yuv420p[vout]"
    )

    cmd_video = [
        FFMPEG, "-y",
        *inputs,
        "-filter_complex", ";".join(vf_parts),
        "-map", "[vout]",
        "-t", f"{total_duration:.3f}",
        "-r", str(FPS),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "17",
        "-pix_fmt", "yuv420p",
        str(silent_video),
    ]
    run_cmd(cmd_video, "crossfade video track")

    # 2) Mix per-scene VO clips at exact timestamps + warm soft night ambient brown-noise bed
    master_audio = BASE_DIR / "tmp_audio.m4a"
    a_inputs = []
    af_parts = []
    mix_labels = []
    for idx, sc in enumerate(scene_timings):
        a_inputs.extend(["-i", sc["audio"]])
        delay_ms = int(round(sc["vo_start_global"] * 1000))
        lbl = f"a{idx}"
        af_parts.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume=1.05[{lbl}]")
        mix_labels.append(f"[{lbl}]")

    # Ambient night bed generated cleanly via anoisesrc (warm lowpassed brown noise)
    amb_fade_out = max(0.0, total_duration - 1.5)
    af_parts.append(
        f"anoisesrc=color=brown:r=44100:a=0.12:d={total_duration:.3f},"
        f"lowpass=f=240,highpass=f=50,"
        f"afade=t=in:st=0:d=1.0,afade=t=out:st={amb_fade_out:.3f}:d=1.5,"
        f"pan=stereo|c0=c0|c1=c0,volume=0.22[amb]"
    )
    af_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:normalize=0:dropout_transition=0[vo_mix]"
    )
    # Soft gentle compression + limit + mix with ambient bed
    af_parts.append(
        "[vo_mix]aformat=sample_rates=44100:channel_layouts=stereo,"
        "acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120:makeup=2dB[vo_comp]"
    )
    af_parts.append(
        "[vo_comp][amb]amix=inputs=2:normalize=0:dropout_transition=0,"
        "alimiter=limit=0.95[aout]"
    )

    cmd_audio = [
        FFMPEG, "-y",
        *a_inputs,
        "-filter_complex", ";".join(af_parts),
        "-map", "[aout]",
        "-t", f"{total_duration:.3f}",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        str(master_audio),
    ]
    run_cmd(cmd_audio, "mix master voiceover + ambient bed")

    # 3) Burn ASS captions + watermark onto final MP4
    # Escape Windows colon/backslashes for ffmpeg subtitles filter
    ass_escaped = str(OUT_ASS).replace("\\", "/").replace(":", "\\:")
    cmd_final = [
        FFMPEG, "-y",
        "-i", str(silent_video),
        "-i", str(master_audio),
        "-vf", f"subtitles='{ass_escaped}'",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        "-shortest",
        str(OUT_VIDEO),
    ]
    run_cmd(cmd_final, "burn captions and export final MP4")

    # Clean temp files
    for tmp in (silent_video, master_audio):
        if tmp.exists():
            tmp.unlink()


def generate_cover_thumbnail():
    """Create a crisp 1080x1920 grid cover thumbnail using Scene 8 (split-screen contrast)."""
    src = Image.open(SCENES_DIR / "scene_08.jpg").convert("RGBA")
    src = src.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)

    # Subtle dark center/bottom wash so cover text pops cleanly in 3:4 / 4:5 grid crop
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for y in range(HEIGHT):
        # Soft dark band near top-middle & lower-middle
        dist_top = abs(y - 470)
        alpha = 0
        if y < 780:
            alpha = int(120 * max(0.0, 1.0 - dist_top / 360.0))
        if y > 1300:
            alpha = max(alpha, int(185 * min(1.0, (y - 1300) / 400.0)))
        draw.line([(0, y), (WIDTH, y)], fill=(13, 12, 11, alpha))

    img = Image.alpha_composite(src, overlay)
    draw = ImageDraw.Draw(img)

    font_path_bold = r"C:\Windows\Fonts\segoeuib.ttf"
    if not os.path.exists(font_path_bold):
        font_path_bold = r"C:\Windows\Fonts\arialbd.ttf"

    f_big = ImageFont.truetype(font_path_bold, 104)
    f_sub = ImageFont.truetype(font_path_bold, 38)
    f_tag = ImageFont.truetype(font_path_bold, 28)

    def draw_centered_text(y: int, text: str, font, fill, stroke_w=8):
        bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
        tw = bbox[2] - bbox[0]
        x = (WIDTH - tw) // 2
        draw.text(
            (x, y),
            text,
            font=font,
            fill=fill,
            stroke_width=stroke_w,
            stroke_fill=(13, 12, 11, 255),
        )

    draw_centered_text(275, "SAME $10K", f_big, (243, 239, 230, 255), stroke_w=10)
    draw_centered_text(390, "RAISE.", f_big, (229, 190, 103, 255), stroke_w=10)
    draw_centered_text(535, "DIFFERENT LIFE.", f_sub, (243, 239, 230, 255), stroke_w=6)
    draw_centered_text(1655, WATERMARK_TEXT, f_tag, (229, 190, 103, 215), stroke_w=3)

    img.convert("RGB").save(OUT_COVER, "JPEG", quality=95)
    print(f"[cover] Wrote {OUT_COVER}")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    if mode in ("tts", "all"):
        scene_timings = asyncio.run(generate_voiceover_files())
        # Compute exact global clip & VO timeline
        # With xfade=CROSSFADE between consecutive clips:
        # clip[i] visually starts at sum(clip_dur[0..i-1] - CROSSFADE)
        # We place VO of scene i right after the crossfade settles (so each visual lands smoothly).
        t_cursor = 0.0
        for i, sc in enumerate(scene_timings):
            if i == 0:
                vo_local_start = LEAD_IN
                # Add extra tail padding so scene stays alive during crossfade out
                clip_dur = vo_local_start + sc["vo_duration"] + PAUSE_BETWEEN_SCENES + CROSSFADE * 0.5
            elif i == len(scene_timings) - 1:
                vo_local_start = CROSSFADE * 0.5 + 0.15
                clip_dur = vo_local_start + sc["vo_duration"] + TAIL_HOLD
            else:
                vo_local_start = CROSSFADE * 0.5 + 0.15
                clip_dur = vo_local_start + sc["vo_duration"] + PAUSE_BETWEEN_SCENES + CROSSFADE * 0.5

            sc["clip_start_global"] = t_cursor
            sc["vo_start_global"] = t_cursor + vo_local_start
            sc["clip_duration"] = clip_dur
            t_cursor += clip_dur - (CROSSFADE if i < len(scene_timings) - 1 else 0.0)

        total_duration = t_cursor
        payload = {"total_duration": total_duration, "scenes": scene_timings}
        OUT_META.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"[timeline] Total video duration = {total_duration:.2f}s across {len(scene_timings)} scenes")
        for sc in scene_timings:
            print(
                f"  Scene {sc['id']}: clip={sc['clip_start_global']:.2f}s "
                f"({sc['clip_duration']:.2f}s) | vo={sc['vo_start_global']:.2f}s ({sc['vo_duration']:.2f}s)"
            )
    else:
        payload = json.loads(OUT_META.read_text(encoding="utf-8"))
        total_duration = payload["total_duration"]
        scene_timings = payload["scenes"]

    if mode in ("render", "all"):
        build_ass_subtitles(scene_timings, total_duration)
        assemble_final_video(scene_timings, total_duration)
        generate_cover_thumbnail()
        final_dur = get_duration(OUT_VIDEO)
        size_mb = OUT_VIDEO.stat().st_size / (1024 * 1024)
        print(f"\n[DONE] {OUT_VIDEO} | {final_dur:.2f}s | {size_mb:.2f} MB")


if __name__ == "__main__":
    main()
