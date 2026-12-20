"""
Quiet Ledger — Master Audio Mixer (Voiceover + Foley SFX + Room Tone -> -14 LUFS)
"""

import json
import subprocess
import sys
from pathlib import Path
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def mix_audio(timings_path: Path, sfx_dir: Path, sfx_events_path: Path, out_m4a: Path):
    meta = json.loads(timings_path.read_text(encoding="utf-8"))
    total_dur = meta["total_duration"]
    scenes = meta["scenes"]
    sfx_events = json.loads(sfx_events_path.read_text(encoding="utf-8")) if sfx_events_path.exists() else []

    inputs = []
    af = []
    vo_labels = []
    idx = 0

    # Voiceover clips
    for sc in scenes:
        inputs.extend(["-i", sc["audio"]])
        delay_ms = max(0, int(round(sc["vo_start_global"] * 1000)))
        lbl = f"v{idx}"
        af.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume=1.08[{lbl}]")
        vo_labels.append(f"[{lbl}]")
        idx += 1

    # Soft midnight room tone + gentle ambient music pad + whisper-soft rain bed
    # ALL kept very soft well underneath the spoken narration!
    fade_out_st = max(0.0, total_dur - 2.0)
    bg_beds = []

    room_wav = sfx_dir / "room_tone.wav"
    if room_wav.exists():
        inputs.extend(["-i", str(room_wav)])
        af.append(
            f"[{idx}:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"lowpass=f=280,highpass=f=50,"
            f"afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_st:.3f}:d=2.0,"
            f"volume=0.09,pan=stereo|c0=c0|c1=c0[amb_room]"
        )
        bg_beds.append("[amb_room]")
        idx += 1

    music_wav = sfx_dir / "bg_pad_music.wav"
    if music_wav.exists():
        inputs.extend(["-i", str(music_wav)])
        af.append(
            f"[{idx}:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"lowpass=f=2400,highpass=f=70,"
            f"afade=t=in:st=0:d=1.8,afade=t=out:st={fade_out_st:.3f}:d=2.0,"
            f"volume=0.075,pan=stereo|c0=c0|c1=c0[amb_music]"
        )
        bg_beds.append("[amb_music]")
        idx += 1

    rain_wav = sfx_dir / "night_rain.wav"
    if rain_wav.exists():
        inputs.extend(["-i", str(rain_wav)])
        # Gently lift rain slightly during Scene 6 (38.5s - 43.3s) for cozy immersion
        af.append(
            f"[{idx}:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"lowpass=f=3200,highpass=f=220,"
            f"afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out_st:.3f}:d=2.0,"
            f"volume='if(between(t,38.4,43.3),0.085,0.032)':eval=frame,"
            f"pan=stereo|c0=c0|c1=c0[amb_rain]"
        )
        bg_beds.append("[amb_rain]")
        idx += 1

    # Foley SFX cues
    sfx_labels = []
    for ev in sfx_events:
        wav_path = sfx_dir / ev["file"]
        if not wav_path.exists():
            continue
        inputs.extend(["-i", str(wav_path)])
        delay_ms = max(0, int(round(ev["t"] * 1000)))
        vol = float(ev.get("vol", 0.30))
        lbl = f"s{idx}"
        af.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume={vol:.3f},pan=stereo|c0=c0|c1=c0[{lbl}]")
        sfx_labels.append(f"[{lbl}]")
        idx += 1

    af.append(
        f"{''.join(vo_labels)}amix=inputs={len(vo_labels)}:normalize=0:dropout_transition=0,"
        f"aformat=sample_rates=44100:channel_layouts=stereo,"
        f"highpass=f=75,"
        f"equalizer=f=220:t=q:w=1.1:g=2.2,"
        f"equalizer=f=3600:t=q:w=1.4:g=-1.2,"
        f"lowpass=f=11500,"
        f"acompressor=threshold=-18dB:ratio=2.6:attack=12:release=150:makeup=2.8dB[vo]"
    )

    mix_inputs = ["[vo]"] + bg_beds + sfx_labels
    af.append(
        f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:dropout_transition=0,"
        f"loudnorm=I=-14.0:TP=-1.5:LRA=7.0,alimiter=limit=0.95[aout]"
    )

    cmd = [
        FFMPEG, "-y",
        *inputs,
        "-filter_complex", ";".join(af),
        "-map", "[aout]",
        "-t", f"{total_dur:.3f}",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        str(out_m4a),
    ]
    print(f"[mix] Mixing {len(scenes)} VO clips + ambience + {len(sfx_labels)} SFX cues -> {out_m4a.name}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stderr[-2500:])
        raise RuntimeError(f"FFmpeg mix failed: {res.returncode}")

    # Verify integrated loudness
    check = subprocess.run(
        [FFMPEG, "-i", str(out_m4a), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    for line in check.splitlines():
        if "mean_volume" in line or "max_volume" in line:
            print(" ", line.strip())


if __name__ == "__main__":
    t_path = Path(sys.argv[1])
    s_dir = Path(sys.argv[2])
    ev_path = Path(sys.argv[3])
    out_path = Path(sys.argv[4])
    mix_audio(t_path, s_dir, ev_path, out_path)
