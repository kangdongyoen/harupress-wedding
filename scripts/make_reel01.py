# -*- coding: utf-8 -*-
"""HARU PRESS Wedding · Reels #1 v2 (9:16, 1080x1920, 24fps, 2-pass 5 Mbps slow)

"부모님도 한때는 스무 살이었습니다" · parents' old photos come alive (Before -> After).

v2 (2026-12-21, reverse-engineering revision):
- Hook: headline + caption are visible from frame 0 (no fade-in), photo card sits inside
  the Reels/Shorts safe area (y 220..1580), single caption line, motion starts at 0.92s.
- No on-screen price panel / CTA pill: price moves to caption + pinned comment + DM keyword.
- Beat-matched cuts: music starts at 16.093s (first strong onset 17.01s) so each flash
  transition lands on a strong musical onset (0.92s, 3.92s, 7.92s, 11.92s, end 16.13s).
- SFX: shutter click + soft shimmer at each still->motion flash, low riser before each flash,
  final chime on the end card.
- Mid-beat punch-in cut (~1.5s after each flash) keeps cut tempo ~2s.
- End card (3.0s): full-bleed "today" frame, no price table, one keyword line + handle + AI note.

Output : assets/reel01/HARUPRESS_wedding_reel01_parents_1080x1920.mp4
"""
import os
import subprocess
import sys
import math
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(BASE, "assets", "reel01")
CLIPS = os.path.join(R, "clips")
SRC = os.path.join(R, "src")
QA = os.path.join(R, "qa")
FONTS = os.path.abspath(os.path.join(BASE, "..", "wedding-video-kit-01", "assets", "fonts"))
AUDIO_SRC = os.path.abspath(os.path.join(BASE, "..", "wedding-video-kit-01", "assets", "audio", "our_story_score.mp3"))

W, H, FPS = 1080, 1920, 24
# Card + text kept inside Reels/Shorts safe area (top 220, bottom 1600)
CARD_X, CARD_Y, CARD_W, CARD_H = 240, 392, 600, 1067
BEFORE_F = 22          # 0.917s still photo before the flash (motion visible from 0.92s, clear by 1.5s)
MUSIC_START = 16.093   # s in our_story_score.mp3 (first strong onset at 17.01s = video 0.917s)
END_FADE = 8

NAVY = (13, 27, 42)
CREAM = (245, 240, 230)
CREAM2 = (224, 213, 195)
BRASS = (214, 186, 140)
BRASS_S = (231, 206, 147)
BRASS_D = (196, 154, 44)
MUTED = (172, 158, 138)
DIM = (140, 130, 116)

def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

F_H1 = F("NanumMyeongjo-Bold.ttf", 58)
F_H1S = F("NanumMyeongjo-Bold.ttf", 66)
F_CAP = F("NanumMyeongjo-Bold.ttf", 40)
F_AI = F("NanumGothic-Regular.ttf", 20)
F_END_BRAND = F("LiberationSerif-Regular.ttf", 26)
F_END_H = F("NanumMyeongjo-Bold.ttf", 62)
F_END_SUB = F("NanumGothic-Regular.ttf", 29)
F_END_CTA = F("NanumGothic-Bold.ttf", 33)
F_END_F = F("NanumGothic-Regular.ttf", 23)
F_END_AI = F("NanumGothic-Regular.ttf", 20)

def text_w(draw, s, font, tracking=0):
    if tracking == 0:
        b = draw.textbbox((0, 0), s, font=font)
        return b[2] - b[0]
    w = 0
    for ch in s:
        b = draw.textbbox((0, 0), ch, font=font)
        w += (b[2] - b[0]) + tracking
    return w - tracking

def draw_center(draw, y, s, font, fill, tracking=0, shadow=False):
    w = text_w(draw, s, font, tracking)
    x = (W - w) // 2
    if tracking == 0:
        if shadow:
            draw.text((x, y + 3), s, font=font, fill=(0, 0, 0, 170))
        draw.text((x, y), s, font=font, fill=fill)
    else:
        cx = x
        for ch in s:
            b = draw.textbbox((0, 0), ch, font=font)
            if shadow:
                draw.text((cx, y + 3), ch, font=font, fill=(0, 0, 0, 170))
            draw.text((cx, y), ch, font=font, fill=fill)
            cx += (b[2] - b[0]) + tracking
    return w

def build_bg(still_path):
    im = Image.open(still_path).convert("RGB")
    scale = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * scale + 1), int(im.height * scale + 1)), Image.LANCZOS)
    l = (im.width - W) // 2
    t = (im.height - H) // 2
    im = im.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(42))
    im = ImageEnhance.Brightness(im).enhance(0.46)
    im = ImageEnhance.Color(im).enhance(0.85)
    navy = Image.new("RGB", (W, H), NAVY)
    return Image.blend(im, navy, 0.34)

def build_border():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rectangle((CARD_X - 12, CARD_Y - 6, CARD_X + CARD_W + 12, CARD_Y + CARD_H + 18), fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(20))
    sh_arr = np.asarray(sh).copy()
    sh_arr[CARD_Y:CARD_Y + CARD_H, CARD_X:CARD_X + CARD_W, 3] = 0
    ov = Image.alpha_composite(ov, Image.fromarray(sh_arr, "RGBA"))
    d = ImageDraw.Draw(ov)
    d.rectangle((CARD_X - 11, CARD_Y - 11, CARD_X + CARD_W + 10, CARD_Y + CARD_H + 10), outline=(196, 154, 44, 110), width=1)
    d.rectangle((CARD_X - 5, CARD_Y - 5, CARD_X + CARD_W + 4, CARD_Y + CARD_H + 4), outline=(240, 232, 216, 240), width=5)
    return ov

def beat_overlay(headline_lines, cap, h_font, head_top):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = head_top
    lh = 70 if len(headline_lines) > 1 else 78
    for ln in headline_lines:
        draw_center(d, y, ln, h_font, CREAM + (255,), shadow=True)
        y += lh
    # single caption line under the card, inside safe area
    draw_center(d, 1478, cap, F_CAP, CREAM + (255,), shadow=True)
    # AI disclosure (always visible, inside safe area)
    draw_center(d, 1546, "AI 생성 영상 · 가상 인물 예시", F_AI, DIM + (235,))
    return ov

def grade_still(f0):
    im = ImageEnhance.Color(f0).enhance(0.86)
    im = ImageEnhance.Brightness(im).enhance(0.95)
    im = ImageEnhance.Contrast(im).enhance(1.02)
    return im

def zoom_crop(im, z):
    if z <= 1.0001:
        return im
    w, h = im.size
    nw, nh = int(w / z), int(h / z)
    l, t = (w - nw) // 2, (h - nh) // 2
    return im.crop((l, t, l + nw, t + nh)).resize((w, h), Image.LANCZOS)

def run(cmd, **kw):
    p = subprocess.run(cmd, stdout=kw.get("stdout"), stderr=subprocess.PIPE)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode("utf-8", "ignore")[-3000:])
        raise SystemExit(1)
    return p

# ---------------- end card ----------------
def build_end_card():
    # full-bleed "today" frame from c4_recent (frame at 2.6s -> 720x1280 -> 1080x1920)
    tmp = os.path.join(QA, "end_bg_today.jpg")
    run(["ffmpeg", "-v", "error", "-y", "-ss", "2.6", "-i", os.path.join(CLIPS, "c4_recent.mp4"),
         "-frames:v", "1", "-vf", "scale=1080:1920:flags=lanczos", tmp])
    bg = Image.open(tmp).convert("RGB")
    bg = ImageEnhance.Brightness(bg).enhance(0.80)
    bg = ImageEnhance.Color(bg).enhance(0.94)
    arr = np.asarray(bg).astype(np.float32)
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    # top gradient (0..760 -> 0.90..0), bottom gradient (1080..1920 -> 0..0.95)
    top = np.clip((760 - yy) / 760.0, 0, 1) ** 1.15 * 0.90
    bot = np.clip((yy - 1080) / (H - 1080), 0, 1) ** 1.1 * 0.95
    alpha = np.clip(top + bot, 0, 0.96)
    navy = np.array(NAVY, dtype=np.float32)[None, None, :]
    arr = arr * (1 - alpha) + navy * alpha
    card = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_center(d, 224, "HARU PRESS · WEDDING", F_END_BRAND, BRASS + (245,), tracking=7, shadow=True)
    draw_center(d, 292, "부모님의 스무 살을,", F_END_H, CREAM + (255,), shadow=True)
    draw_center(d, 368, "결혼식 3분으로 초대합니다", F_END_H, CREAM + (255,), shadow=True)
    d.rectangle((W // 2 - 36, 470, W // 2 + 36, 473), fill=BRASS_D + (255,))
    draw_center(d, 508, "사진 3장이면 시작합니다 · 감사 문구는 저희가 씁니다", F_END_SUB, CREAM2 + (250,), shadow=True)
    draw_center(d, 1362, "댓글에 '감사영상' 남겨주시면 가격표·샘플을 DM으로", F_END_CTA, BRASS_S + (255,), shadow=True)
    draw_center(d, 1426, "하루프레스 웨딩 스튜디오 · @harupress.wedding", F_END_F, CREAM2 + (245,), shadow=True)
    draw_center(d, 1484, "AI 생성 영상 · 가상 인물 예시", F_END_AI, DIM + (235,))
    return Image.alpha_composite(card, ov).convert("RGB")

# ---------------- SFX synthesis ----------------
def sfx_track(dur, flash_times, end_time, sr=48000):
    n = int(round(dur * sr))
    tr = np.zeros(n, dtype=np.float32)

    def add(buf, t0, amp=1.0):
        i0 = int(round(t0 * sr))
        if i0 < 0:
            buf = buf[-i0:]
            i0 = 0
        i1 = min(n, i0 + len(buf))
        if i1 > i0:
            tr[i0:i1] += buf[:i1 - i0] * amp

    rng = np.random.default_rng(7)

    def band_noise(length, lo, hi):
        x = rng.standard_normal(length).astype(np.float32)
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(length, 1.0 / sr)
        X[(f < lo) | (f > hi)] = 0
        y = np.fft.irfft(X, length).astype(np.float32)
        return y / (np.max(np.abs(y)) + 1e-9)

    def shutter():
        n1 = int(0.035 * sr)
        b1 = band_noise(n1, 2400, 9000) * np.exp(-np.arange(n1) / (0.010 * sr))
        n2 = int(0.06 * sr)
        b2 = band_noise(n2, 1600, 6000) * np.exp(-np.arange(n2) / (0.018 * sr))
        out = np.zeros(int(0.14 * sr), dtype=np.float32)
        out[:n1] += b1 * 0.30
        k = int(0.055 * sr)
        out[k:k + n2] += b2 * 0.20
        # low thump
        tt = np.arange(int(0.12 * sr)) / sr
        th = np.sin(2 * np.pi * 72 * tt) * np.exp(-tt / 0.035) * 0.16
        out[:len(th)] += th
        return out

    def riser():
        L = int(0.36 * sr)
        x = np.linspace(0, 1, L, dtype=np.float32)
        env = (x ** 2.4) * (1 - np.clip((x - 0.94) / 0.06, 0, 1))
        y = band_noise(L, 350, 3200) * env * 0.085
        return y

    def shimmer():
        L = int(0.95 * sr)
        tt = np.arange(L) / sr
        out = np.zeros(L, dtype=np.float32)
        for f0, a, tau in [(1046.5, 0.060, 0.26), (1318.5, 0.050, 0.30), (1568.0, 0.045, 0.34), (2093.0, 0.028, 0.22)]:
            out += a * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt / tau)
        # tiny attack smoothing
        att = np.clip(tt / 0.008, 0, 1)
        return out * att

    for t in flash_times:
        add(riser(), t - 0.36)
        add(shutter(), t)
        add(shimmer(), t + 0.04)
    add(shimmer(), end_time + 0.02)
    return tr

def write_wav(path, stereo, sr=48000):
    data = np.clip(stereo, -1, 1)
    pcm = (data * 32767.0).astype(np.int16)
    w = wave.open(path, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(pcm.tobytes())
    w.close()

def read_wav(path):
    w = wave.open(path, "rb")
    sr = w.getframerate()
    ch = w.getnchannels()
    d = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()
    if ch == 2:
        d = d.reshape(-1, 2)
    else:
        d = np.stack([d, d], axis=1)
    return d, sr

def measure_loudness(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    out = p.stderr
    I = None
    TP = None
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                I = float(s.split("I:")[1].split("LUFS")[0].strip())
            except Exception:
                pass
        if s.startswith("Peak:") and "dBFS" in s:
            try:
                TP = float(s.split("Peak:")[1].split("dBFS")[0].strip())
            except Exception:
                pass
    return I, TP

def main():
    os.makedirs(QA, exist_ok=True)
    BEATS = [
        dict(clip="c3_wedding.mp4", still="p3_parents_wedding.png", total=94, after=72,
             head=["부모님도 한때는", "스무 살이었습니다"], hfont=F_H1, htop=232,
             cap="결혼사진 한 장이 다시 움직입니다"),
        dict(clip="c1_mother.mp4", still="p1_young_mother.png", total=96, after=74,
             head=["엄마의 스무 살"], hfont=F_H1S, htop=258,
             cap="낡은 사진 속 미소가 다시 움직입니다"),
        dict(clip="c2_father.mp4", still="p2_young_father.png", total=96, after=74,
             head=["아빠의 스무 살"], hfont=F_H1S, htop=258,
             cap="자전거 끌고 걷던 그 골목, 그대로"),
        dict(clip="c4_recent.mp4", still="p8_recent_parents.png", total=101, after=79,
             head=["그리고 오늘"], hfont=F_H1S, htop=258,
             cap="40년이 지나, 여전히 서로를 바라봅니다"),
    ]
    assert all(b["total"] == BEFORE_F + b["after"] for b in BEATS)
    total_frames = sum(b["total"] for b in BEATS) + 72
    total_sec = total_frames / FPS
    print("total frames", total_frames, "sec", round(total_sec, 3))

    beat_starts = []
    acc = 0
    for b in BEATS:
        beat_starts.append(acc)
        acc += b["total"]
    end_start = acc
    flash_times = [(bs + BEFORE_F) / FPS for bs in beat_starts]
    end_time = end_start / FPS
    print("beat starts", beat_starts, "flash times", [round(x, 3) for x in flash_times], "end", round(end_time, 3))

    border = build_border()
    end_card = build_end_card()

    # ---- audio: music segment + sfx ----
    music_wav = os.path.join(QA, "reel01_v2_music_raw.wav")
    fo = total_sec - 2.4
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{MUSIC_START:.3f}", "-t", f"{total_sec:.3f}", "-i", AUDIO_SRC,
         "-af", f"aresample=48000,afade=t=in:st=0:d=0.12,afade=t=out:st={fo:.3f}:d=2.4:curve=qsin",
         "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", music_wav])
    mus, sr = read_wav(music_wav)
    n_total = int(round(total_sec * sr))
    if len(mus) < n_total:
        mus = np.vstack([mus, np.zeros((n_total - len(mus), 2), dtype=np.float32)])
    mus = mus[:n_total]
    sfx = sfx_track(total_sec, flash_times, end_time, sr)
    mix = mus.copy()
    mix[:, 0] += sfx
    mix[:, 1] += sfx
    # normalise to -14 LUFS (peak limited to -1.5 dBFS)
    tmp_mix = os.path.join(QA, "reel01_v2_mix_tmp.wav")
    write_wav(tmp_mix, mix, sr)
    I, TP = measure_loudness(tmp_mix)
    print("mix loudness", I, "TP", TP)
    gain_db = -14.0 - I
    if TP is not None and TP + gain_db > -1.5:
        gain_db = -1.5 - TP
    mix = mix * (10 ** (gain_db / 20.0))
    wav_final = os.path.join(QA, "reel01_v2_audio.wav")
    write_wav(wav_final, mix, sr)
    I2, TP2 = measure_loudness(wav_final)
    print("final loudness", I2, "TP", TP2, "gain_db", round(gain_db, 2))

    # ---- master encode through pipe ----
    master = os.path.join(R, "_reel01_master_v2.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav_final,
        "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart", master
    ], stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    frame_idx = 0
    qa_targets = {}
    last_frame = None

    def emit(img, label=None):
        nonlocal frame_idx, last_frame
        if label:
            qa_targets[label] = frame_idx
        rgb = img.convert("RGB")
        last_frame = rgb
        enc.stdin.write(rgb.tobytes())
        frame_idx += 1

    for bi, b in enumerate(BEATS):
        bg = build_bg(os.path.join(SRC, b["still"]))
        ov_beat = beat_overlay(b["head"], b["cap"], b["hfont"], b["htop"])
        ov_arr = np.asarray(ov_beat).astype(np.float32)

        p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(CLIPS, b["clip"]),
                              "-vf", f"scale={CARD_W}:{CARD_H}:flags=lanczos,unsharp=3:3:0.25",
                              "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def read_frame():
            buf = p.stdout.read(CARD_W * CARD_H * 3)
            if len(buf) < CARD_W * CARD_H * 3:
                return None
            return Image.frombytes("RGB", (CARD_W, CARD_H), buf)

        f0 = read_frame()
        graded = grade_still(f0)

        # BEFORE: still photo, slow push-in, text fully visible from frame 0
        for i in range(BEFORE_F):
            z = 1.0 + 0.0011 * i
            card = zoom_crop(graded, z)
            fr = bg.copy()
            fr.paste(card, (CARD_X, CARD_Y))
            fr = Image.alpha_composite(fr.convert("RGBA"), border)
            fr = Image.alpha_composite(fr, ov_beat)
            lab = None
            if i == 0:
                lab = f"b{bi+1}_hook_f0"
            if i == 10:
                lab = f"b{bi+1}_before"
            emit(fr, lab)

        # AFTER: skip 1st clip frame; 3-frame white flash; punch-in cut at midpoint
        _ = read_frame()
        flash = [0.92, 0.55, 0.22]
        after = b["after"]
        mid = after // 2
        for i in range(after):
            cf = read_frame()
            if cf is None:
                cf = graded
            if i >= mid:
                cf = zoom_crop(cf, 1.12 + 0.0006 * (i - mid))
            fr = bg.copy()
            fr.paste(cf, (CARD_X, CARD_Y))
            fr = Image.alpha_composite(fr.convert("RGBA"), border)
            fr = Image.alpha_composite(fr, ov_beat)
            if i < len(flash):
                white = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * flash[i])))
                fr = Image.alpha_composite(fr, white)
            elif i == mid:
                white = Image.new("RGBA", (W, H), (255, 255, 255, 30))
                fr = Image.alpha_composite(fr, white)
            lab = None
            if i == 0:
                lab = f"b{bi+1}_flash"
            if i == len(flash):
                lab = f"b{bi+1}_after0"
            if i == 24:
                lab = f"b{bi+1}_after"
            if i == mid:
                lab = f"b{bi+1}_punch"
            emit(fr, lab)
        p.stdout.close()
        p.wait()

    # END card: crossfade from last beat frame over END_FADE frames, hold for rest
    end_rgba = end_card.convert("RGBA")
    for i in range(72):
        if i < END_FADE:
            a = (i + 1) / END_FADE
            fr = Image.blend(last_frame.convert("RGB"), end_card, a)
        else:
            fr = end_card
        emit(fr, "end" if i == 24 else None)

    enc.stdin.close()
    err = enc.stderr.read().decode("utf-8", "ignore")
    if enc.wait() != 0:
        sys.stderr.write(err[-3000:])
        raise SystemExit(1)
    print("frames written", frame_idx, "expected", total_frames)

    # ---- 2-pass 5 Mbps slow ----
    out = os.path.join(R, "HARUPRESS_wedding_reel01_parents_1080x1920.mp4")
    log = os.path.join(QA, "ffpass_v2")
    vargs = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-level", "4.2",
             "-pix_fmt", "yuv420p", "-b:v", "5M", "-minrate", "4M", "-maxrate", "6M", "-bufsize", "8M"]
    run(["ffmpeg", "-v", "error", "-y", "-i", master, *vargs, "-pass", "1", "-passlogfile", log, "-an", "-f", "null", "-"])
    run(["ffmpeg", "-v", "error", "-y", "-i", master, "-i", wav_final, *vargs, "-pass", "2", "-passlogfile", log,
         "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", out])
    print("OUT", out)

    # QA frames from the final encoded file
    frames_dir = os.path.join(QA, "v2_frames")
    os.makedirs(frames_dir, exist_ok=True)
    for label, fi in sorted(qa_targets.items()):
        t = fi / FPS
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", out, "-frames:v", "1",
             os.path.join(frames_dir, f"final_{label}.jpg")])
    print("QA", len(qa_targets), "frames ->", frames_dir)

if __name__ == "__main__":
    main()
