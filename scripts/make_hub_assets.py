# -*- coding: utf-8 -*-
"""Build hub images: snap before/after pair, parents preview, snap preview, OG image."""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

HUB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.abspath(os.path.join(HUB, "..", "wedding-video-kit-01"))
FONTS = os.path.join(KIT, "assets", "fonts")
IMG = os.path.join(HUB, "assets", "img")
CLIPS = os.path.join(HUB, "assets", "reel01", "clips")
QA = os.path.join(HUB, "assets", "reel01", "qa")
os.makedirs(IMG, exist_ok=True)

NAVY = (13, 27, 42)
NAVY2 = (18, 36, 55)
CREAM = (245, 240, 230)
CREAM2 = (224, 213, 195)
BRASS = (214, 186, 140)
BRASS_D = (196, 154, 44)
MUTED = (170, 158, 142)

def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

def cover(im, w, h):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * s + 1)), max(h, int(im.height * s + 1))), Image.LANCZOS)
    l = (im.width - w) // 2
    t = (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))

def navy_bg(w, h):
    b = Image.open(os.path.join(KIT, "assets", "source", "parents", "p10_bokeh_bg.png")).convert("RGB")
    b = cover(b, w, h)
    b = ImageEnhance.Brightness(b).enhance(0.45).filter(ImageFilter.GaussianBlur(3))
    return Image.blend(b, Image.new("RGB", (w, h), NAVY), 0.62)

def tw(d, s, font):
    b = d.textbbox((0, 0), s, font=font)
    return b[2] - b[0]

def ctext(d, W, y, s, font, fill):
    d.text(((W - tw(d, s, font)) // 2, y), s, font=font, fill=fill)

# ---------- 1. snap before/after pair (casual travel -> wedding snap) ----------
for src, out in [("couple_travel_kr.png", "ba_04snap_before.jpg"), ("banquet/b1_garden_walk_facefix.png", "ba_04snap_after.jpg")]:
    im = Image.open(os.path.join(KIT, "assets", "source", src)).convert("RGB")
    cover(im, 960, 540).save(os.path.join(IMG, out), quality=90)

# ---------- 2. parents preview (1600x900) ----------
def clip_frame(clip, t, out, w, h):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", os.path.join(CLIPS, clip),
                    "-frames:v", "1", "-vf", f"scale={w}:{h}:flags=lanczos", out], check=True)

W, H = 1600, 900
bg = navy_bg(W, H)
d = ImageDraw.Draw(bg)
ctext(d, W, 34, "HARU PRESS · WEDDING", F("LiberationSerif-Regular.ttf", 22), BRASS)
ctext(d, W, 72, "부모님 감사·성장 영상 미리보기", F("NanumMyeongjo-Bold.ttf", 48), CREAM)
ctext(d, W, 138, "사진 한 장이 살아 움직이는 AI 모션 · 가상 인물 예시", F("NanumGothic-Regular.ttf", 22), MUTED)

cards = [
    ("c1_mother.mp4", 1.4, "엄마의 스무 살"),
    ("c2_father.mp4", 1.4, "아빠의 스무 살"),
    ("c3_wedding.mp4", 2.6, "두 사람의 시작"),
    ("c4_recent.mp4", 1.8, "그리고 오늘"),
]
cw, ch, gap = 310, 551, 26
x0 = (W - (cw * 4 + gap * 3)) // 2
y0 = 196
for i, (clip, t, label) in enumerate(cards):
    tmp = os.path.join(QA, "pv_" + clip.replace(".mp4", ".png"))
    clip_frame(clip, t, tmp, cw, ch)
    x = x0 + i * (cw + gap)
    im = Image.open(tmp).convert("RGB")
    d.rectangle((x - 4, y0 - 4, x + cw + 3, y0 + ch + 3), fill=(240, 232, 216))
    bg.paste(im, (x, y0))
    lf = F("NanumMyeongjo-Bold.ttf", 26)
    d.text((x + (cw - tw(d, label, lf)) // 2, y0 + ch + 20), label, font=lf, fill=CREAM2)
ctext(d, W, 860, "AI 생성 영상 · 모든 인물은 가상 예시입니다", F("NanumGothic-Regular.ttf", 19), (128, 118, 104))
bg.save(os.path.join(IMG, "parents_preview.jpg"), quality=90)
print("parents_preview ok")

# ---------- 3. snap preview (1600x900) ----------
bg = navy_bg(W, H)
d = ImageDraw.Draw(bg)
ctext(d, W, 34, "HARU PRESS · WEDDING", F("LiberationSerif-Regular.ttf", 22), BRASS)
ctext(d, W, 72, "AI 웨딩 스냅 시안 예시", F("NanumMyeongjo-Bold.ttf", 48), CREAM)
ctext(d, W, 138, "평상복 사진이 영화 같은 웨딩 화보로 · 가상 인물 예시", F("NanumGothic-Regular.ttf", 22), MUTED)
snaps = [
    ("m2_studio_front.png", "STUDIO", "스튜디오"),
    ("m4_bouquet.png", "BOUQUET", "부케"),
    ("m6_sunset.png", "SUNSET", "노을"),
    ("m1_outdoor_veil.png", "VEIL", "야외 베일"),
]
cw, ch, gap = 310, 413, 26
x0 = (W - (cw * 4 + gap * 3)) // 2
y0 = 196
for i, (fn, en, ko) in enumerate(snaps):
    im = Image.open(os.path.join(KIT, "assets", "source", "mobile", fn)).convert("RGB")
    # 756x1344 -> crop 3:4 around upper-middle
    w0, h0 = im.size
    ch0 = int(w0 * 4 / 3)
    top = 60
    im = im.crop((0, top, w0, top + ch0)).resize((cw, ch), Image.LANCZOS)
    x = x0 + i * (cw + gap)
    d.rectangle((x - 4, y0 - 4, x + cw + 3, y0 + ch + 3), fill=(240, 232, 216))
    bg.paste(im, (x, y0))
    lf = F("LiberationSerif-Regular.ttf", 24)
    d.text((x + (cw - tw(d, en, lf)) // 2, y0 + ch + 18), en, font=lf, fill=BRASS)
    kf = F("NanumGothic-Regular.ttf", 20)
    d.text((x + (cw - tw(d, ko, kf)) // 2, y0 + ch + 50), ko, font=kf, fill=CREAM2)
ctext(d, W, 756, "시안 4~18장 중 선택 → 완성본만 받는 「시안 선택제」", F("NanumMyeongjo-Regular.ttf", 30), CREAM)
ctext(d, W, 814, "AI 생성 이미지 · 실존 인물과 무관한 가상 예시입니다", F("NanumGothic-Regular.ttf", 19), (128, 118, 104))
bg.save(os.path.join(IMG, "snap_preview.jpg"), quality=90)
print("snap_preview ok")

# ---------- 4. OG image 1200x630 ----------
OW, OH = 1200, 630
og = navy_bg(OW, OH)
d = ImageDraw.Draw(og)
d.text((64, 54), "HARU PRESS · WEDDING", font=F("LiberationSerif-Regular.ttf", 22), fill=BRASS)
d.text((64, 106), "부모님의 스무 살을,", font=F("NanumMyeongjo-Bold.ttf", 52), fill=CREAM)
d.text((64, 174), "결혼식 3분으로 초대합니다", font=F("NanumMyeongjo-Bold.ttf", 52), fill=CREAM)
d.rectangle((64, 258, 132, 261), fill=BRASS_D)
d.text((64, 284), "사진 3장만 보내주세요. 감사 문구는 저희가 씁니다.", font=F("NanumGothic-Regular.ttf", 24), fill=CREAM2)
d.text((64, 334), "부모님 감사·성장 영상 89,000원부터", font=F("NanumGothic-Bold.ttf", 23), fill=BRASS)
d.text((64, 372), "AI 웨딩 스냅 39,000원부터 · 웰컴보드 템플릿 14,900원", font=F("NanumGothic-Regular.ttf", 21), fill=MUTED)
# CTA pill
d.rounded_rectangle((64, 442, 484, 502), radius=30, fill=BRASS_D)
d.text((94, 458), "부모님 영상은 89,000원부터", font=F("NanumGothic-Bold.ttf", 24), fill=NAVY)
d.text((64, 548), "하루프레스 웨딩 스튜디오 · @harupress.wedding · AI 생성 · 가상 예시", font=F("NanumGothic-Regular.ttf", 19), fill=(128, 118, 104))
# right: two cards
for i, (clip, t) in enumerate([("c3_wedding.mp4", 2.6), ("c1_mother.mp4", 1.4)]):
    p = os.path.join(QA, "og_" + clip.replace(".mp4", ".png"))
    clip_frame(clip, t, p, 236, 419)
    im = Image.open(p).convert("RGB")
    x = 700 + i * 258
    y = 108
    d.rectangle((x - 5, y - 5, x + 236 + 4, y + 419 + 4), fill=(240, 232, 216))
    og.paste(im, (x, y))
og.save(os.path.join(IMG, "og-image.jpg"), quality=92)
print("og ok")

# ---------- 5. favicon svg ----------
fav = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="HARU PRESS Wedding">
  <rect width="64" height="64" rx="14" fill="#0D1B2A"/>
  <rect x="1" y="1" width="62" height="62" rx="13" fill="none" stroke="#C49A2C" stroke-width="2"/>
  <circle cx="32" cy="27" r="9" fill="none" stroke="#E7CE93" stroke-width="2.4"/>
  <circle cx="32" cy="27" r="3.2" fill="#C49A2C"/>
  <path d="M18 47c4-6 9-9 14-9s10 3 14 9" fill="none" stroke="#FAFAF7" stroke-width="2.4" stroke-linecap="round"/>
</svg>
'''
open(os.path.join(HUB, "favicon.svg"), "w", encoding="utf-8").write(fav)
print("favicon ok")
