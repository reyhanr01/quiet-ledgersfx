"""
Quiet Ledger v3 — High-Energy Soft Mix (Fast VO + 98 BPM Soft Pulse + Rain + Impacts/Chimes/Coins -> -14 LUFS)
"""

import json
import re
import subprocess
from pathlib import Path
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE = Path(r"c:\Users\tbnrr\sightline\quietledger\video_01_v3")
SFX_DIR = Path(r"c:\Users\tbnrr\sightline\quietledger\studio\sounds")
data = json.loads((BASE / "timings.json").read_text(encoding="utf-8"))
sm = data["scenes"]
total = data["total_duration"]

def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower())
def wt(sid, needle, fb=0.5):
    sc = sm[sid - 1]
    n = norm(needle)
    for w in sc["words"]:
        if n in norm(w["text"]):
            return round(sc["vo_start_global"] + w["start"], 3)
    return round(sc["vo_start_global"] + sc["vo_duration"] * fb, 3)

cuts = [round(sc["clip_start_global"] + 0.14, 3) for sc in sm[1:]]
ev = [{"t": 0.06, "file": "lamp_click.wav", "vol": 0.34}]
for ct in cuts:
    ev.append({"t": max(0.0, round(ct - 0.10, 3)), "file": "whoosh_fast.wav", "vol": 0.32})

# Impacts & golden/warn chimes locked to exact spoken beats
t_raise = wt(1, "ten", 0.35)
t_pay = wt(2, "payment", 0.84)
t_sedan = wt(3, "sedan", 0.32)
t_walk = wt(3, "walked", 0.48)
t_two = wt(4, "two", 0.04)
t_eight = wt(4, "eight", 0.32)
t_47 = wt(4, "forty", 0.72)
t_floor = wt(5, "floor", 0.76)
t_s6pay = wt(6, "payment", 0.58)
t_mon = wt(7, "months", 0.46)
t_slp = wt(7, "sleep", 0.72)
t_zro = wt(7, "zero", 0.86)
t_s8one = wt(8, "one", 0.36)
t_s8oth = wt(8, "other", 0.74)
t_gap = wt(9, "gap", 0.34)
t_save = wt(9, "save", 0.70)

ev.extend([
    {"t": t_raise, "file": "impact_sub.wav", "vol": 0.28},
    {"t": t_raise, "file": "ding_gold_mid.wav", "vol": 0.22},
    {"t": t_pay, "file": "impact_sub.wav", "vol": 0.28},
    {"t": t_pay, "file": "ding_warn.wav", "vol": 0.24},
    {"t": t_sedan, "file": "ding_gold_low.wav", "vol": 0.20},
    {"t": max(0.0, round(t_47 - 0.55, 3)), "file": "riser_short.wav", "vol": 0.22},
    {"t": t_47, "file": "impact_sub.wav", "vol": 0.32},
    {"t": t_47, "file": "ding_gold_hi.wav", "vol": 0.26},
    {"t": t_floor, "file": "impact_sub.wav", "vol": 0.26},
    {"t": t_floor, "file": "ding_gold_mid.wav", "vol": 0.20},
    {"t": t_s6pay, "file": "impact_sub.wav", "vol": 0.30},
    {"t": t_s6pay, "file": "ding_warn.wav", "vol": 0.24},
    {"t": t_mon, "file": "ding_gold_low.wav", "vol": 0.18},
    {"t": t_slp, "file": "ding_gold_mid.wav", "vol": 0.18},
    {"t": t_zro, "file": "ding_gold_hi.wav", "vol": 0.20},
    {"t": t_s8one, "file": "ding_warn.wav", "vol": 0.18},
    {"t": max(0.0, round(t_s8oth - 0.55, 3)), "file": "riser_short.wav", "vol": 0.20},
    {"t": t_s8oth, "file": "impact_sub.wav", "vol": 0.30},
    {"t": t_s8oth, "file": "ding_gold_hi.wav", "vol": 0.24},
    {"t": t_gap, "file": "impact_sub.wav", "vol": 0.28},
    {"t": t_gap, "file": "ding_gold_hi.wav", "vol": 0.24},
    {"t": t_save, "file": "ding_gold_mid.wav", "vol": 0.22},
])

# Fast footsteps on Scene 3 walk
for k in range(4):
    ev.append({"t": round(t_walk + k * 0.40, 3), "file": "step_soft.wav", "vol": 0.18})

# Rapid coin cascade on Scene 4
ev.append({"t": t_two, "file": "coin_clink_1.wav", "vol": 0.28})
ev.append({"t": round(t_two + 0.18, 3), "file": "coin_clink_2.wav", "vol": 0.26})
rspan = max(1.2, (t_47 - 0.65) - t_eight)
for i in range(8):
    ev.append({"t": round(t_eight + (i / 8.0) * rspan, 3), "file": f"coin_clink_{(i % 3) + 1}.wav", "vol": 0.25})

# Scene 6 rain paper rustle
ev.append({"t": round(sm[5]["vo_start_global"] + 0.35, 3), "file": "paper_rustle.wav", "vol": 0.24})
ev.sort(key=lambda x: x["t"])
(BASE / "sfx_events.json").write_text(json.dumps(ev, indent=2), encoding="utf-8")

# Build FFmpeg filter graph
inputs = []
af = []
vo_labels = []
idx = 0
for sc in sm:
    inputs.extend(["-i", sc["audio"]])
    d_ms = max(0, int(round(sc["vo_start_global"] * 1000)))
    af.append(f"[{idx}:a]adelay={d_ms}|{d_ms},volume=1.10[v{idx}]")
    vo_labels.append(f"[v{idx}]")
    idx += 1

fade_out = max(0.0, total - 1.6)
# Upbeat soft 98 BPM ambient pulse bed (subtle & modern, well under voice!)
inputs.extend(["-i", str(SFX_DIR / "bg_pulse_music.wav")])
af.append(
    f"[{idx}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
    f"lowpass=f=2800,highpass=f=55,"
    f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out:.3f}:d=1.6,"
    f"volume=0.095,pan=stereo|c0=c0|c1=c0[bg_mus]"
)
idx += 1

# Whisper-soft rain bed lifting cleanly during Scene 6
s6_a = sm[5]["clip_start_global"]
s6_b = sm[6]["clip_start_global"]
inputs.extend(["-i", str(SFX_DIR / "night_rain.wav")])
af.append(
    f"[{idx}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
    f"lowpass=f=3200,highpass=f=220,"
    f"afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out:.3f}:d=1.6,"
    f"volume='if(between(t,{s6_a:.2f},{s6_b:.2f}),0.09,0.025)':eval=frame,"
    f"pan=stereo|c0=c0|c1=c0[bg_rain]"
)
idx += 1

sfx_labels = []
for item in ev:
    p = SFX_DIR / item["file"]
    if not p.exists(): continue
    inputs.extend(["-i", str(p)])
    d_ms = max(0, int(round(item["t"] * 1000)))
    af.append(f"[{idx}:a]adelay={d_ms}|{d_ms},volume={item['vol']:.3f},pan=stereo|c0=c0|c1=c0[s{idx}]")
    sfx_labels.append(f"[s{idx}]")
    idx += 1

af.append(
    f"{''.join(vo_labels)}amix=inputs={len(vo_labels)}:normalize=0:dropout_transition=0,"
    f"aformat=sample_rates=44100:channel_layouts=stereo,"
    f"highpass=f=75,equalizer=f=220:t=q:w=1.1:g=2.0,equalizer=f=3600:t=q:w=1.4:g=-1.0,"
    f"lowpass=f=12000,acompressor=threshold=-17dB:ratio=2.8:attack=10:release=120:makeup=3.0dB[vo]"
)
mix_all = ["[vo]", "[bg_mus]", "[bg_rain]"] + sfx_labels
af.append(
    f"{''.join(mix_all)}amix=inputs={len(mix_all)}:normalize=0:dropout_transition=0,"
    f"loudnorm=I=-14.0:TP=-1.5:LRA=7.0,alimiter=limit=0.95[aout]"
)

out_m4a = BASE / "renders" / "master_audio.m4a"
out_m4a.parent.mkdir(parents=True, exist_ok=True)
res = subprocess.run([
    FFMPEG, "-y", *inputs, "-filter_complex", ";".join(af),
    "-map", "[aout]", "-t", f"{total:.3f}", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(out_m4a)
], capture_output=True, text=True)
if res.returncode != 0:
    print(res.stderr[-2000:])
    raise SystemExit(1)

vol = subprocess.run([FFMPEG, "-i", str(out_m4a), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
print(f"[v3 mix] {len(ev)} SFX cues + upbeat pulse + rain -> {out_m4a.name}")
for line in vol.splitlines():
    if "mean_volume" in line or "max_volume" in line:
        print(" ", line.strip())
