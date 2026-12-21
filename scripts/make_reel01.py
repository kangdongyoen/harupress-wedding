# -*- coding: utf-8 -*-
"""HARU PRESS Wedding · Reels #1 (9:16, 1080x1920, 24fps, 2-pass 5 Mbps slow)

"부모님도 한때는 스무 살이었습니다" · parents' old photos come alive (Before -> After).
Sources: assets/reel01/src/p*.png (stills) + assets/reel01/clips/c*.mp4 (AI motion clips)
Output : assets/reel01/HARUPRESS_wedding_reel01_parents_1080x1920.mp4
"""
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(BASE, "assets", "reel01")
CLIPS = os.path.join(R, "clips")
SRC = os.path.join(R, "src")
QA = os.path.join(R, "qa")
FONTS = os.path.abspath(os.path.join(BASE, "..", "wedding-video-kit-01", "assets", "fonts"))
AUDIO_SRC = os.path.abspath(os.path.join(BASE, "..", "wedding-video-kit-01", "assets", "audio", "our_story_score.mp3"))
BOKEH = os.path.abspath(os.path.join(BASE, "..", "wedding-video-kit-01", "assets", "source", "parents", "p10_bokeh_bg.png"))

W, H, FPS = 1080, 1920, 24
CARD_X, CARD_Y, CARD_W, CARD_H = 162, 280, 756, 1344
BEFORE_F = 22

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

F_BRAND = F("LiberationSerif-Regular.ttf", 28)
F_H1 = F("NanumMyeongjo-Bold.ttf", 68)
F_H1S = F("NanumMyeongjo-Bold.ttf", 74)
F_CAP = F("NanumMyeongjo-Bold.ttf", 46)
F_SUB = F("NanumGothic-Regular.ttf", 28)
F_FOOT = F("NanumGothic-Regular.ttf", 22)
F_END_H = F("NanumMyeongjo-Bold.ttf", 68)
F_END_S = F("NanumMyeongjo-Regular.ttf", 36)
F_END_M = F("NanumGothic-Regular.ttf", 28)
F_END_B = F("NanumGothic-Bold.ttf", 42)
F_END_CTA = F("NanumGothic-Bold.ttf", 40)
F_END_F = F("NanumGothic-Regular.ttf", 26)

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
            draw.text((x, y + 3), s, font=font, fill=(0, 0, 0, 160))
        draw.text((x, y), s, font=font, fill=fill)
    else:
        cx = x
        for ch in s:
            b = draw.textbbox((0, 0), ch, font=font)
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
    # soft shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rectangle((CARD_X - 14, CARD_Y - 8, CARD_X + CARD_W + 14, CARD_Y + CARD_H + 22), fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    # punch out the card window so the shadow never dims the photo itself
    sh_arr = np.asarray(sh).copy()
    sh_arr[CARD_Y:CARD_Y + CARD_H, CARD_X:CARD_X + CARD_W, 3] = 0
    ov = Image.alpha_composite(ov, Image.fromarray(sh_arr, "RGBA"))
    d = ImageDraw.Draw(ov)
    # hairline brass outer
    d.rectangle((CARD_X - 13, CARD_Y - 13, CARD_X + CARD_W + 12, CARD_Y + CARD_H + 12), outline=(196, 154, 44, 110), width=1)
    # cream border
    d.rectangle((CARD_X - 6, CARD_Y - 6, CARD_X + CARD_W + 5, CARD_Y + CARD_H + 5), outline=(240, 232, 216, 235), width=6)
    return ov

def beat_overlay(headline_lines, caption_lines, sub, h_font=F_H1, head_top=118, cap_top=None):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_center(d, 50, "HARU PRESS · WEDDING", F_BRAND, BRASS + (235,), tracking=7)
    y = head_top
    for ln in headline_lines:
        draw_center(d, y, ln, h_font, CREAM + (255,), shadow=True)
        y += 82
    cy = 1648 if cap_top is None else cap_top
    for ln in caption_lines:
        draw_center(d, cy, ln, F_CAP, CREAM + (255,), shadow=True)
        cy += 60
    if sub:
        draw_center(d, cy + 8, sub, F_SUB, MUTED + (235,), shadow=True)
    draw_center(d, 1846, "AI 생성 영상 · 가상 인물 예시", F_FOOT, DIM + (220,))
    return ov

def grade_still(f0):
    """f0: PIL RGB 756x1344 -> slightly muted photo print look for the BEFORE state"""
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

def main():
    os.makedirs(QA, exist_ok=True)
    BEATS = [
        dict(clip="c3_wedding.mp4", still="p3_parents_wedding.png", after=84,
             head=["부모님도 한때는", "스무 살이었습니다"], hfont=F_H1, htop=106,
             cap=["그날의 설렘을, 결혼식 3분으로 초대합니다"], sub="AI 모션 · 사진 한 장이 살아 움직입니다"),
        dict(clip="c1_mother.mp4", still="p1_young_mother.png", after=72,
             head=["엄마의 스무 살"], hfont=F_H1S, htop=132,
             cap=["낡은 사진 속 미소가 다시 움직입니다"], sub="창가에 앉아 웃던 그날 그대로"),
        dict(clip="c2_father.mp4", still="p2_young_father.png", after=72,
             head=["아빠의 스무 살"], hfont=F_H1S, htop=132,
             cap=["자전거 끌고 걷던 그 골목, 그 시절 그대로"], sub="40년 전 어느 오후"),
        dict(clip="c4_recent.mp4", still="p8_recent_parents.png", after=84,
             head=["그리고 오늘"], hfont=F_H1S, htop=132,
             cap=["40년이 지나, 여전히 서로를 바라봅니다"], sub="부모님의 시간을 이어 붙여 드립니다"),
    ]
    END_F = 144
    total_frames = sum(BEFORE_F + b["after"] for b in BEATS) + END_F
    total_sec = total_frames / FPS
    print("total frames", total_frames, "sec", round(total_sec, 3))

    border = build_border()

    # ---- end card ----
    end = Image.open(BOKEH).convert("RGB")
    sc = max(W / end.width, H / end.height)
    end = end.resize((int(end.width * sc + 1), int(end.height * sc + 1)), Image.LANCZOS)
    l, t = (end.width - W) // 2, (end.height - H) // 2
    end = end.crop((l, t, l + W, t + H))
    end = ImageEnhance.Brightness(end).enhance(0.42).filter(ImageFilter.GaussianBlur(2))
    end = Image.blend(end, Image.new("RGB", (W, H), NAVY), 0.60).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_center(d, 148, "HARU PRESS · WEDDING", F_BRAND, BRASS + (245,), tracking=8)
    draw_center(d, 236, "부모님 감사·성장 영상", F_END_M, CREAM2 + (240,))
    draw_center(d, 318, "부모님의 스무 살을,", F_END_H, CREAM + (255,), shadow=True)
    draw_center(d, 408, "결혼식 3분으로 초대합니다", F_END_H, CREAM + (255,), shadow=True)
    d.rectangle((W // 2 - 42, 534, W // 2 + 42, 537), fill=BRASS_D + (255,))
    draw_center(d, 574, "사진 3장만 보내주세요.", F_END_S, CREAM2 + (250,))
    draw_center(d, 632, "감사 문구는 저희가 씁니다.", F_END_S, CREAM2 + (250,))

    # price panel
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    pd.rounded_rectangle((128, 730, 952, 1012), radius=20, fill=(10, 20, 32, 150), outline=(196, 154, 44, 120), width=2)
    ov = Image.alpha_composite(ov, panel)
    d = ImageDraw.Draw(ov)
    draw_center(d, 758, "LIGHT 89,000원부터", F_END_B, BRASS_S + (255,))
    draw_center(d, 828, "STANDARD 149,000원 · PREMIUM 259,000원", F_END_M, CREAM + (240,))
    draw_center(d, 878, "4일·6일·9일 제작 · 급행 48시간 옵션 +30,000원", F_END_M, CREAM2 + (235,))
    draw_center(d, 928, "수정 기본 포함 · 제작자 실수는 무제한 수정", F_END_M, MUTED + (235,))
    draw_center(d, 970, "1순위 부모님 감사·성장 영상", F_END_M, BRASS + (230,))

    # CTA pill
    cta = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cta)
    cd.rounded_rectangle((158, 1070, 922, 1170), radius=50, fill=(196, 154, 44, 255))
    ov = Image.alpha_composite(ov, cta)
    d = ImageDraw.Draw(ov)
    draw_center(d, 1092, "댓글에 '감사영상' 남겨주세요", F_END_CTA, NAVY + (255,))
    draw_center(d, 1202, "가격표와 샘플 링크를 DM으로 보내드려요", F_END_M, CREAM2 + (240,))
    draw_center(d, 1250, "DM 키워드: 감사영상 · 웨딩 · 스냅 · 웰컴보드", F_END_M, MUTED + (230,))
    draw_center(d, 1728, "하루프레스 웨딩 스튜디오 · @harupress.wedding", F_END_F, CREAM2 + (240,))
    draw_center(d, 1792, "AI 생성 영상 · 가상 인물 예시로 제작한 샘플입니다", F_END_F, DIM + (230,))

    # 4 recap thumbnails
    thumbs = []
    for b in BEATS[1:] + [BEATS[0]]:
        target = os.path.join(QA, "thumb_" + os.path.splitext(b["clip"])[0] + ".png")
        if not os.path.exists(target):
            run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", os.path.join(CLIPS, b["clip"]),
                 "-frames:v", "1", "-vf", "scale=180:320:flags=lanczos", target])
        thumbs.append(target)
    tw, th, gap = 180, 320, 16
    x0 = (W - (tw * 4 + gap * 3)) // 2
    for i, tp in enumerate(thumbs):
        im = Image.open(tp).convert("RGB")
        x = x0 + i * (tw + gap)
        y = 1318
        end.paste(im, (x, y))
        d = ImageDraw.Draw(end)
        d.rectangle((x - 3, y - 3, x + tw + 2, y + th + 2), outline=(240, 232, 216, 230), width=3)
    end = Image.alpha_composite(end, ov).convert("RGB")

    # ---- audio ----
    wav = os.path.join(QA, "reel01_audio.wav")
    dur = total_sec
    fo = dur - 2.6
    run(["ffmpeg", "-v", "error", "-y", "-ss", "11.0", "-t", f"{dur:.3f}", "-i", AUDIO_SRC,
         "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=in:st=0:d=0.25,afade=t=out:st={fo:.3f}:d=2.6:curve=qsin",
         "-ac", "2", "-ar", "48000", wav])
    # pad last 0.3s digital silence
    wav2 = os.path.join(QA, "reel01_audio_pad.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", f"apad=pad_dur=0.3,atrim=0:{dur:.3f}", wav2])

    # ---- encoder pipe (intermediate master) ----
    master = os.path.join(R, "_reel01_master.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav2,
        "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart", master
    ], stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    frame_idx = 0
    qa_targets = {}
    def emit(img, label=None):
        nonlocal frame_idx
        if label:
            qa_targets[label] = frame_idx
        enc.stdin.write(img.convert("RGB").tobytes())
        frame_idx += 1

    for bi, b in enumerate(BEATS):
        bg = build_bg(os.path.join(SRC, b["still"]))
        ov_beat = beat_overlay(b["head"], b["cap"], b["sub"], h_font=b["hfont"], head_top=b["htop"])
        ov_arr = np.asarray(ov_beat).astype(np.float32)

        # stream scaled clip frames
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

        # BEFORE frames: still photo with slow push-in + gentle text fade-in (first 5 frames)
        for i in range(BEFORE_F):
            z = 1.0 + 0.0009 * i
            card = zoom_crop(graded, z)
            fr = bg.copy()
            fr.paste(card, (CARD_X, CARD_Y))
            fr = Image.alpha_composite(fr.convert("RGBA"), border)
            a = min(1.0, (i + 1) / 4.0)
            ova = ov_arr.copy()
            ova[..., 3] *= a
            fr = Image.alpha_composite(fr, Image.fromarray(ova.astype(np.uint8), "RGBA"))
            lab = None
            if i == 6:
                lab = f"b{bi+1}_before"
            emit(fr, lab)

        # AFTER frames: skip 1st clip frame, start from frame 2
        _ = read_frame()
        flash = [0.92, 0.55, 0.22]
        for i in range(b["after"]):
            cf = read_frame()
            if cf is None:
                cf = graded
            fr = bg.copy()
            fr.paste(cf, (CARD_X, CARD_Y))
            fr = Image.alpha_composite(fr.convert("RGBA"), border)
            fr = Image.alpha_composite(fr, ov_beat)
            if i < len(flash):
                white = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * flash[i])))
                fr = Image.alpha_composite(fr, white)
            lab = None
            if i == 22:
                lab = f"b{bi+1}_after"
            emit(fr, lab)
        p.stdout.close()
        p.wait()

    # END card with fade-in over 8 frames
    end_rgba = end.convert("RGBA")
    for i in range(END_F):
        a = min(1.0, (i + 1) / 8.0)
        fr = Image.blend(Image.new("RGBA", (W, H), NAVY + (255,)), end_rgba, 0.25 + 0.75 * a) if a < 1 else end_rgba
        emit(fr, "end" if i == 30 else None)

    enc.stdin.close()
    err = enc.stderr.read().decode("utf-8", "ignore")
    if enc.wait() != 0:
        sys.stderr.write(err[-3000:])
        raise SystemExit(1)
    print("frames written", frame_idx, "expected", total_frames)

    # ---- 2-pass 5 Mbps slow ----
    out = os.path.join(R, "HARUPRESS_wedding_reel01_parents_1080x1920.mp4")
    log = os.path.join(QA, "ffpass")
    vargs = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-level", "4.2",
             "-pix_fmt", "yuv420p", "-b:v", "5M", "-minrate", "4M", "-maxrate", "6M", "-bufsize", "8M"]
    run(["ffmpeg", "-v", "error", "-y", "-i", master, *vargs, "-pass", "1", "-passlogfile", log, "-an", "-f", "null", "-"])
    run(["ffmpeg", "-v", "error", "-y", "-i", master, "-i", wav2, *vargs, "-pass", "2", "-passlogfile", log,
         "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", out])
    print("OUT", out)

    # QA frames
    for label, fi in sorted(qa_targets.items()):
        t = fi / FPS
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", out, "-frames:v", "1",
             os.path.join(QA, f"final_{label}.jpg")])
    print("QA", qa_targets)

if __name__ == "__main__":
    main()
