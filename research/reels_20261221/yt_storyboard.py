# -*- coding: utf-8 -*-
"""Download YouTube storyboard sheets (from spec) and build time-labeled contact sheets."""
import os, sys, json, subprocess, io, math, urllib.parse
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "analysis", "yt")
os.makedirs(OUT, exist_ok=True)

SPECS = {
 "KL1YBtjyKIY": {"title":"하객들 난리난 결혼식 식전영상 (휘덕이)","spec":"https://i.ytimg.com/sb/KL1YBtjyKIY/storyboard3_L$L/$N.jpg?sqp=-oaymwENSDfyq4qpAwVwAcABBqLzl_8DBgj_iICrBg==|48#27#100#10#10#0#default#rs$AOn4CLB9F9Vmjg7mkCARUV2XgzdoAd5cJg|80#45#89#10#10#1000#M$M#rs$AOn4CLCA_IcXDqpYHAOclNbiTtkLJFARIw|160#90#89#5#5#1000#M$M#rs$AOn4CLAhCOX5L-U13jtfwzNp6PL6KeSl_g|320#180#89#3#3#1000#M$M#rs$AOn4CLBAFMYRGTLKDFQoJ4vIFQXCKwi1ig","dur":88,"interval":1.0},
 "nLmreg63ygs": {"title":"역대급 식전영상ㄷㄷ..(지금필름)","spec":"https://i.ytimg.com/sb/nLmreg63ygs/storyboard3_L$L/$N.jpg?sqp=-oaymwENSDfyq4qpAwVwAcABBqLzl_8DBgi01KPZBg==|48#27#100#10#10#0#default#rs$AOn4CLCdnRNA02F_SrtjdJeFibRrRX67XQ|25#45#51#10#10#1000#M$M#rs$AOn4CLDR9mFqO8QA4Vgbhg2QCIDPhIiEyw|50#90#51#5#5#1000#M$M#rs$AOn4CLBRrSnsw2pU3DeBeLDQqAa3I0UNCA|101#180#51#3#3#1000#M$M#rs$AOn4CLA3ZJ7Hcu3CNok3N2U2g6D9UvylSw","dur":49,"interval":1.0},
 "RpEXDVgC6AM": {"title":"하이틴 식전영상 (피치스데이즈)","spec":"https://i.ytimg.com/sb/RpEXDVgC6AM/storyboard3_L$L/$N.jpg?sqp=-oaymwENSDfyq4qpAwVwAcABBqLzl_8DBgjDmfqzBg==|48#27#100#10#10#0#default#rs$AOn4CLDgusNKoW1UBu7ZKk_ZR_6g50MnAQ|80#45#63#10#10#2000#M$M#rs$AOn4CLDKIOk8-901V4taqkU4Hbw8bM-xKg|160#90#63#5#5#2000#M$M#rs$AOn4CLAda8Ao0MEdeXnwfl72WVqw5JEZ_A|320#180#63#3#3#2000#M$M#rs$AOn4CLDvPBXYj8Cvm3SVdakEt4mJaJnumg","dur":124,"interval":2.0},
 "Y-Firhn0VMY": {"title":"직접 만든 부모님 감사영상 (여유 없는 여유부부)","spec":"https://i.ytimg.com/sb/Y-Firhn0VMY/storyboard3_L$L/$N.jpg?sqp=-oaymwENSDfyq4qpAwVwAcABBqLzl_8DBgjvlrmtBg==|48#27#100#10#10#0#default#rs$AOn4CLCxektblg7Czrus3XCO_rUlBItZig|80#45#144#10#10#2000#M$M#rs$AOn4CLAdIey--sAYsvOSu9mx06ICSsBvGw|160#90#144#5#5#2000#M$M#rs$AOn4CLA5V0Ass4Eefx9oaGabezKNRbgwcw|320#180#144#3#3#2000#M$M#rs$AOn4CLBjgmP7FJNFmURtBWwS-TwmlhRhsA","dur":285,"interval":2.0},
 "F69l76BBPmI": {"title":"AI 시네마틱 부모님편지 NEW (지금필름)","spec":"https://i.ytimg.com/sb/F69l76BBPmI/storyboard3_L$L/$N.jpg?sqp=-oaymwENSDfyq4qpAwVwAcABBqLzl_8DBgjC-frMBg==|48#27#100#10#10#0#default#rs$AOn4CLCn8EXTDzQsESQw8X1bim9Us8ANqg|80#45#77#10#10#2000#M$M#rs$AOn4CLAellSIqthhPP7rIQyCBtgSKyM31g|160#90#77#5#5#2000#M$M#rs$AOn4CLAakhdmDljdJoqOmvW5aoIXCJMezw|320#180#77#3#3#2000#M$M#rs$AOn4CLC92EGHd6W31CZRlwlxCl1DBas8qQ","dur":151,"interval":2.0},
}

def parse_spec(spec):
    parts = spec.split("|")
    base = parts[0]
    levels = []
    for p in parts[1:]:
        a = p.split("#")
        levels.append(dict(w=int(a[0]), h=int(a[1]), n=int(a[2]), cols=int(a[3]), rows=int(a[4]), interval=int(a[5]), name=a[6], sigh=a[7]))
    return base, levels

def fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return True
    r = subprocess.run(["curl","-s","-m","25","-o",path,"-w","%{http_code}",url], capture_output=True, text=True)
    return r.stdout.strip() == "200" and os.path.exists(path) and os.path.getsize(path) > 1000

def build(vid, info):
    base, levels = parse_spec(info["spec"])
    lv = levels[-1]  # highest res L3
    L = len(levels) - 1
    N = lv["name"]
    url = base.replace("$L", str(L)).replace("$N", N) + "&sigh=" + lv["sigh"]
    total = lv["n"]
    cols, rows = lv["cols"], lv["rows"]
    per_sheet = cols*rows
    n_sheets = math.ceil(total/per_sheet)
    frames = []
    for s in range(n_sheets):
        surl = url.replace("$M", str(s))
        # url template uses $M placeholders in name: M$M -> M0
        sp = os.path.join(OUT, f"{vid}_L{L}_s{s}.webp")
        ok = fetch(surl, sp)
        if not ok:
            print("fail", vid, s, surl[:120]); continue
        try:
            im = Image.open(sp).convert("RGB")
        except Exception as e:
            print("open err", sp, e); continue
        fw, fh = im.width//cols, im.height//rows
        for k in range(per_sheet):
            idx = s*per_sheet + k
            if idx >= total: break
            x = (k % cols)*fw; y = (k//cols)*fh
            frames.append((idx, im.crop((x,y,x+fw,y+fh))))
    # compose grids: 4x4 frames per image (or 6x6) -> label time
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    group = 16
    for gi in range(0, len(frames), group):
        chunk = frames[gi:gi+group]
        # 4 cols
        fw, fh = chunk[0][1].size
        gcols = 4; grows = math.ceil(len(chunk)/gcols)
        sheet = Image.new("RGB", (gcols*fw, grows*fh), (0,0,0))
        d = ImageDraw.Draw(sheet)
        for j,(idx,im) in enumerate(chunk):
            x=(j%gcols)*fw; y=(j//gcols)*fh
            sheet.paste(im,(x,y))
            t = idx * info["interval"]
            d.rectangle((x,y,x+78,y+22), fill=(0,0,0))
            d.text((x+3,y+1), f"{t:.0f}s", font=font, fill=(255,220,80))
        outp = os.path.join(OUT, f"{vid}_grid{gi//group:02d}.jpg")
        sheet.save(outp, quality=90)
    print(vid, info["title"], "frames", len(frames), "grids", math.ceil(len(frames)/group))

if __name__ == "__main__":
    todo = sys.argv[1:] or list(SPECS.keys())
    for vid in todo:
        build(vid, SPECS[vid])
