#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
에이더 원격 (Ader Remote) 로고·아이콘 생성기  v0.1.0
- 파란 라운드 사각형(#2563EB→#1D4ED8) + 흰 방패 + 번개 심볼
- 생성물: patches/ader-customer-ui/assets/ 아래
    icon.svg, icon.png(256), logo_light.png, logo_dark.png, logo.png,
    app_icon.ico, tray-icon.ico, res-icon.ico,
    res-32x32.png, res-64x64.png, res-128x128.png, res-128x128@2x.png
사용법: python3 patches/ader-customer-ui/gen_logo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "assets"
KOREAN_FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

TOP = (37, 99, 235)     # #2563EB
BOTTOM = (29, 78, 216)  # #1D4ED8
INK = (15, 23, 42)      # #0F172A
SUB = (100, 116, 139)   # #64748B

S = 1024  # 작업 해상도

SHIELD = [
    (0.500, 0.190), (0.755, 0.295), (0.725, 0.575),
    (0.500, 0.825), (0.275, 0.575), (0.245, 0.295),
]
BOLT = [
    (0.545, 0.330), (0.405, 0.545), (0.495, 0.545),
    (0.455, 0.715), (0.605, 0.485), (0.510, 0.485),
]

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="aderBlue" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2563EB"/>
      <stop offset="1" stop-color="#1D4ED8"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="256" height="256" rx="72" fill="url(#aderBlue)"/>
  <polygon points="128,49 193,76 186,147 128,211 70,147 63,76" fill="#FFFFFF"/>
  <polygon points="140,84 104,140 127,140 116,183 155,124 131,124" fill="#2563EB"/>
</svg>
"""


def mark_big() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        c = tuple(int(TOP[i] + (BOTTOM[i] - TOP[i]) * t) for i in range(3))
        gd.line([(0, y), (S, y)], fill=c + (255,))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.28), fill=255)
    img.paste(grad, (0, 0), mask)

    d = ImageDraw.Draw(img)
    d.polygon([(x * S, y * S) for x, y in SHIELD], fill=(255, 255, 255, 255))
    d.polygon([(x * S, y * S) for x, y in BOLT], fill=TOP + (255,))
    return img


def mark(size: int) -> Image.Image:
    return mark_big().resize((size, size), Image.LANCZOS)


def wordmark(dark: bool) -> Image.Image:
    w, h = 1120, 192
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    m = mark(132)
    img.paste(m, (10, 30), m)
    d = ImageDraw.Draw(img)
    try:
        f_big = ImageFont.truetype(KOREAN_FONT, 86)
        f_small = ImageFont.truetype(KOREAN_FONT, 28)
    except Exception as e:  # noqa: BLE001
        print(f"[warn] 한글 폰트를 열지 못했습니다: {e}", file=sys.stderr)
        f_big = ImageFont.load_default()
        f_small = ImageFont.load_default()
    title_color = (255, 255, 255, 255) if dark else INK + (255,)
    d.text((168, 6), "에이더 원격", font=f_big, fill=title_color,
           stroke_width=3, stroke_fill=title_color)
    d.text((172, 126), "ADER AI LAB  ·  ADER REMOTE", font=f_small,
           fill=SUB + (255,))
    return img


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "icon.svg").write_text(ICON_SVG, encoding="utf-8")

    icon = mark(256)
    icon.save(OUT / "icon.png")

    wordmark(False).save(OUT / "logo_light.png")
    wordmark(True).save(OUT / "logo_dark.png")
    wordmark(False).save(OUT / "logo.png")

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    mark(256).save(OUT / "app_icon.ico", format="ICO", sizes=ico_sizes)
    mark(256).save(OUT / "res-icon.ico", format="ICO", sizes=ico_sizes)
    mark(64).save(OUT / "tray-icon.ico", format="ICO",
                  sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (48, 48), (64, 64)])

    for name, px in (
        ("res-32x32.png", 32),
        ("res-64x64.png", 64),
        ("res-128x128.png", 128),
        ("res-128x128@2x.png", 256),
    ):
        mark(px).save(OUT / name)

    for f in sorted(OUT.iterdir()):
        print(f"[asset] {f.name} ({f.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
