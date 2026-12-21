# -*- coding: utf-8 -*-
"""Search YouTube for viral wedding AI / parents / welcome board shorts and dump metadata."""
import json, subprocess, sys, re, os

OUT = os.path.dirname(os.path.abspath(__file__))

QUERIES = [
    "부모님 감사영상 shorts",
    "식전영상 shorts",
    "식중영상 shorts",
    "부모님 젊은 시절 AI shorts",
    "AI 결혼식 영상",
    "AI 웨딩 영상 shorts",
    "웨딩드레스 변신",
    "평상복 웨딩드레스 AI",
    "웰컴보드 결혼식",
    "결혼식 좌석배치도",
    "wedding welcome board",
    "wedding seating chart template",
    "AI wedding video shorts",
    "wedding dress transformation AI",
    "old photos come alive AI",
    "parents wedding photo AI",
    "AI bridal portrait transformation",
    "웨딩 스냅 AI",
    "결혼식 하객 반응",
    "신부가 만든 식전영상",
    "지금필름 부모님",
    "피치스데이즈 식중영상",
    "AI 웨딩 청첩장",
]

def run(args, timeout=180):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.stdout

cands = {}
for q in QUERIES:
    out = run(["python3", "-m", "yt_dlp", f"ytsearch20:{q}", "--flat-playlist",
               "--print", "%(id)s\t%(view_count)s\t%(duration)s\t%(channel)s\t%(title)s"])
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 5:
            continue
        vid, vc, dur, ch, title = parts[:5]
        try:
            vc = int(vc or 0)
        except ValueError:
            vc = 0
        try:
            dur = float(dur or 0)
        except ValueError:
            dur = 0
        if vid not in cands or vc > cands[vid]["views"]:
            cands[vid] = {"id": vid, "views": vc, "duration": dur, "channel": ch, "title": title, "queries": [q] if vid not in cands else cands[vid]["queries"] + [q]}
    print(q, len(cands), file=sys.stderr)

# filter short vertical-ish candidates
json.dump(list(cands.values()), open(os.path.join(OUT,"yt_candidates_all.json"),"w",encoding="utf-8"), ensure_ascii=False)
short = [c for c in cands.values() if 5 <= c["duration"] <= 190 and c["views"] >= 10000]
short.sort(key=lambda c: -c["views"])
print("total", len(cands), "short>=20k", len(short))
with open(os.path.join(OUT, "yt_candidates_short190.json"), "w", encoding="utf-8") as f:
    json.dump(short, f, ensure_ascii=False, indent=1)
for c in short[:60]:
    print(f'{c["views"]:>10} | {c["duration"]:>5.0f}s | {c["id"]} | {c["channel"]} | {c["title"][:80]}')
