# -*- coding: utf-8 -*-
"""Extract frames/contact sheets + scene cuts + audio energy profile for downloaded reels."""
import os, sys, subprocess, json, math, re
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(BASE, "vids")
OUT = os.path.join(BASE, "analysis")
os.makedirs(OUT, exist_ok=True)

def run(cmd, text=True):
    p = subprocess.run(cmd, capture_output=True, text=text)
    return p

def frame_at(video, t, w=270):
    p = run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
             "-vf", f"scale=-2:{int(w*16/9)}:flags=lanczos", "-f", "image2pipe", "-vcodec", "png", "-"], text=False)
    if p.returncode != 0 or not p.stdout:
        return None
    import io
    return Image.open(io.BytesIO(p.stdout)).convert("RGB")

def contact_sheet(video, times, out_path, cols=6, w=270, label=True):
    frames = []
    for t in times:
        im = frame_at(video, t, w)
        if im is None:
            continue
        frames.append((t, im))
    if not frames:
        return
    fw, fh = frames[0][1].size
    rows = math.ceil(len(frames)/cols)
    sheet = Image.new("RGB", (cols*fw, rows*fh), (0,0,0))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        font = ImageFont.load_default()
    for i,(t,im) in enumerate(frames):
        x=(i%cols)*fw; y=(i//cols)*fh
        sheet.paste(im,(x,y))
        if label:
            d.rectangle((x, y, x+90, y+26), fill=(0,0,0))
            d.text((x+4, y+2), f"{t:.2f}s", font=font, fill=(255,220,80))
    sheet.save(out_path, quality=88)

def scene_cuts(video, thresh=0.25):
    p = run(["ffmpeg", "-hide_banner", "-i", video, "-vf", f"select='gt(scene,{thresh})',showinfo", "-f", "null", "-"])
    times = []
    for line in p.stderr.splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            times.append(round(float(m.group(1)), 2))
    return times

def audio_profile(video, out_wav):
    run(["ffmpeg","-v","error","-y","-i",video,"-ac","1","-ar","16000","-vn",out_wav])
    import wave, numpy as np
    w = wave.open(out_wav,'rb')
    n = w.getnframes(); sr = w.getframerate()
    data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)/32768.0
    w.close()
    hop = int(sr*0.05)
    rms = []
    for i in range(0, len(data)-hop, hop):
        seg = data[i:i+hop]
        rms.append(float(np.sqrt(np.mean(seg*seg))+1e-9))
    rms = np.array(rms)
    db = 20*np.log10(rms)
    # best-effort beat/onset: positive energy diff
    onset = np.maximum(0, np.diff(db, prepend=db[0]))
    peaks = []
    for i in range(1,len(onset)-1):
        if onset[i] > 6 and onset[i] >= onset[i-1] and onset[i] >= onset[i+1]:
            peaks.append((round(i*0.05,2), round(float(onset[i]),1), round(float(db[i]),1)))
    return {"sr":sr, "dur":round(len(data)/sr,2), "db_median":round(float(np.median(db)),1),
            "db_max":round(float(db.max()),1), "db_min":round(float(db.min()),1),
            "silence_below_-45_before": round(next((i*0.05 for i,v in enumerate(db) if v>-45), -1),2),
            "onsets": peaks[:40], "rms_1s": [round(float(db[min(len(db)-1, int(s/0.05) // 1)]),1) for s in range(0, int(len(data)/sr))]}

def analyze(name, video):
    dur = float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",video]).stdout.strip() or 0)
    res = {"name": name, "duration": round(dur,2)}
    # hook: 0-3.0s every 0.25s
    import numpy as np
    hook_times = [round(i*0.25,2) for i in range(0, 13)]
    contact_sheet(video, hook_times, os.path.join(OUT, f"{name}_hook.jpg"), cols=4, w=270)
    # whole: every 1s (if dur>30, every 2s)
    step = 1 if dur <= 40 else (2 if dur <= 90 else 4)
    whole = [float(t) for t in range(0, int(dur)+1, step)]
    if whole[-1] < dur-0.5: whole.append(dur-0.2)
    contact_sheet(video, whole, os.path.join(OUT, f"{name}_whole.jpg"), cols=6, w=240)
    # sparse for long videos
    if dur > 45:
        sparse = [round(x,2) for x in list(np.arange(0, min(dur,20), 1.0)) + list(np.arange(20, dur, 5.0))]
        contact_sheet(video, sparse, os.path.join(OUT, f"{name}_sparse.jpg"), cols=6, w=220)
    res["scene_cuts_0.25"] = scene_cuts(video, 0.25)
    res["scene_cuts_0.12"] = scene_cuts(video, 0.12)
    res["audio"] = audio_profile(video, os.path.join(OUT, f"{name}.wav"))
    return res

if __name__ == "__main__":
    names = sys.argv[1:] or ["ig_wisfry_grandpa","ig_zoechinloy_dad","ig_weddingme_ai","tiktok_aheem","tiktok_happyevercrafter"]
    allres = {}
    for n in names:
        v = os.path.join(VID, n+".mp4")
        if not os.path.exists(v): continue
        r = analyze(n, v)
        allres[n] = r
        print("="*10, n, "dur", r["duration"])
        print("cuts@.25:", r["scene_cuts_0.25"][:40])
        print("onsets:", r["audio"]["onsets"][:20])
        print("audio:", {k:r["audio"][k] for k in ["db_median","db_max","db_min","silence_below_-45_before"]})
    json.dump(allres, open(os.path.join(OUT,"analysis.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
