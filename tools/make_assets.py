#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""뭐라도 사이트의 아이콘·공유 카드(og:image)·파비콘을 만든다.

    python3 tools/make_assets.py
    python3 tools/make_assets.py --font /path/to/NotoSansCJKkr-Bold.otf

만드는 파일
    static/icon-512.png, static/apple-touch-icon.png, static/favicon.ico, static/favicon.svg
    static/og/default.png, static/og/{trips,tackle,gear,sea,species}.png  (1200×630)
"""
from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
OG_DIR = STATIC / "og"

W, H = 1200, 630
DARK = (11, 31, 42)        # #0B1F2A
DARK_SOFT = (16, 52, 66)
TEAL = (47, 181, 168)      # #2FB5A8
WHITE = (255, 255, 255)
MUTED = (166, 190, 197)

CARDS = [
    ("default", "두족류 낚시 실전 노트", "무늬오징어·문어·갑오징어·주꾸미 조행기와 장비 이야기", None, True),
    ("trips", "조행기", "직접 다녀온 바다의 조과와 현장 이야기", (63, 147, 196), False),
    ("tackle", "채비·노하우", "드랙 세팅·채비·장비 관리·공략법", (46, 159, 140), False),
    ("gear", "장비 리뷰", "로드·릴·합사·에기, 직접 써본 이야기", (207, 145, 71), False),
    ("sea", "바다·날씨", "수온·물때·바람·태풍, 출조 전에 읽기", (94, 127, 208), False),
    ("species", "어종별 노트", "무늬오징어·피문어·갑오징어·주꾸미·돌문어", (211, 112, 90), False),
]


def find_font(explicit: str | None) -> Path:
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    env = os.environ.get("N2VANA_FONT", "").strip()
    if env:
        cands.append(Path(env))
    cands += [
        ROOT.parent / "downloads" / "yeongjong-og-font" / "NotoSansCJKkr-Bold.otf",
        Path("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.otf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJKkr-Bold.otf"),
        Path("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"),
    ]
    for p in cands:
        if p.exists():
            return p
    raise SystemExit("한글 폰트를 찾지 못했습니다. --font 로 경로를 넘겨 주세요.")


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def text_w(d: ImageDraw.ImageDraw, txt: str, f: ImageFont.FreeTypeFont) -> int:
    box = d.textbbox((0, 0), txt, font=f)
    return box[2] - box[0]


def fit(d: ImageDraw.ImageDraw, txt: str, f: ImageFont.FreeTypeFont, max_w: int) -> str:
    if text_w(d, txt, f) <= max_w:
        return txt
    cut = txt
    while cut and text_w(d, cut + "…", f) > max_w:
        cut = cut[:-1]
    return cut.rstrip() + "…"


def draw_mark(img: Image.Image, x0: int, y0: int, size: int, fp: Path) -> None:
    """검은 둥근 사각형 + 민트 궤도 + 흰 '뭐' + 물결."""
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x0 + size, y0 + size), radius=int(size * 0.203), fill=DARK)
    cx, cy = x0 + size / 2, y0 + size / 2
    r = size * 0.368
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=TEAL, width=max(2, int(size * 0.031)))
    f = font(fp, int(size * 0.40))
    tb = d.textbbox((0, 0), "뭐", font=f)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    d.text((cx - tw / 2 - tb[0], cy - th / 2 - tb[1] - size * 0.065), "뭐", font=f, fill=WHITE)
    # 물결
    pts = []
    for i in range(41):
        t = i / 40
        x = cx - r * 0.72 + (r * 1.44) * t
        y = cy + r * 0.56 + math.sin(t * math.pi * 2) * size * 0.03
        pts.append((x, y))
    d.line(pts, fill=TEAL, width=max(2, int(size * 0.026)), joint="curve")


def gradient_card(accent: tuple[int, int, int]) -> Image.Image:
    small = Image.new("RGB", (60, 30))
    px = small.load()
    for y in range(30):
        for x in range(60):
            t = (x / 59) * 0.62 + (y / 29) * 0.38
            px[x, y] = tuple(int(DARK[i] + (DARK_SOFT[i] - DARK[i]) * t) for i in range(3))
    img = small.resize((W, H), Image.LANCZOS).convert("RGBA")

    # 오른쪽 위 은은한 강조색 발광
    glow = Image.new("L", (90, 90), 0)
    gd = ImageDraw.Draw(glow)
    for i in range(42, 0, -1):
        rr = 45 * i / 42
        gd.ellipse((45 - rr, 45 - rr, 45 + rr, 45 + rr), fill=int(60 * (1 - i / 42) ** 1.5))
    mask = glow.resize((W, H), Image.LANCZOS)
    layer = Image.new("RGBA", (W, H), accent + (0,))
    layer.putalpha(mask)
    # 왼쪽 위가 아니라 오른쪽에 두려고 그대로 쓰되 밝기는 은은하게
    img.alpha_composite(layer)

    d = ImageDraw.Draw(img)
    d.ellipse((W - 470, -250, W + 190, 410), outline=TEAL + (52,), width=2)
    d.ellipse((W - 570, -170, W + 300, 700), outline=(255, 255, 255, 22), width=2)
    cx, cy, r = W - 140, 80, 330
    a = math.radians(44)
    px2, py2 = cx + r * math.sin(a), cy - r * math.cos(a)
    d.ellipse((px2 - 7, py2 - 7, px2 + 7, py2 + 7), fill=TEAL + (255,))
    for i in range(6):
        for j in range(4):
            x = W - 320 + i * 24
            y = 330 + j * 24
            d.ellipse((x, y, x + 3, y + 3), fill=(255, 255, 255, 30))
    return img


def draw_card(slug: str, label: str, sub: str, accent: tuple[int, int, int] | None, brand_only: bool, fp: Path) -> Image.Image:
    acc = accent or TEAL
    img = gradient_card(acc)
    d = ImageDraw.Draw(img)

    draw_mark(img, 70, 56, 88, fp)
    d = ImageDraw.Draw(img)
    d.text((176, 70), "뭐라도", font=font(fp, 34), fill=WHITE)
    d.text((177, 114), "두족류 낚시 실전 노트", font=font(fp, 22), fill=MUTED)

    top = 262
    d.rounded_rectangle((80, top - 24, 90, top + 120), radius=5, fill=acc)
    big = font(fp, 86)
    d.text((116, top), fit(d, label, big, W - 250), font=big, fill=WHITE)
    mid = font(fp, 30)
    d.text((118, top + 138), fit(d, sub, mid, W - 230), font=mid, fill=(206, 222, 226))

    d.line((80, H - 96, W - 80, H - 96), fill=(255, 255, 255, 40), width=1)
    small = font(fp, 24)
    d.text((80, H - 76), "두족류 낚시 실전 노트 · 무늬오징어·문어·갑오징어·주꾸미", font=small, fill=MUTED)
    site = "n3vana-design.github.io/n2vana"
    d.text((W - 80 - text_w(d, site, small), H - 76), site, font=small, fill=MUTED)
    return img.convert("RGB")


def make_icon(fp: Path) -> Image.Image:
    size = 512
    img = Image.new("RGB", (size, size), DARK)
    draw_mark(img, 0, 0, size, fp)
    return img


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="104" fill="#0B1F2A"/>
  <circle cx="256" cy="256" r="188" fill="none" stroke="#2FB5A8" stroke-width="16"/>
  <path d="M96 356c26-20 52-20 78 0s52 20 78 0 52-20 78 0 52 20 78 0" fill="none" stroke="#2FB5A8" stroke-width="14" stroke-linecap="round"/>
  <text x="256" y="292" text-anchor="middle" font-family="'Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',sans-serif" font-size="200" font-weight="800" fill="#FFFFFF">뭐</text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="뭐라도 아이콘·공유 카드 생성")
    parser.add_argument("--font", help="Noto Sans CJK KR Bold 파일 경로")
    args = parser.parse_args()

    fp = find_font(args.font)
    STATIC.mkdir(parents=True, exist_ok=True)
    OG_DIR.mkdir(parents=True, exist_ok=True)

    icon = make_icon(fp)
    icon.save(STATIC / "icon-512.png", optimize=True)
    icon.resize((180, 180), Image.LANCZOS).save(STATIC / "apple-touch-icon.png", optimize=True)
    icon.save(STATIC / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    (STATIC / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")

    for slug, label, sub, accent, brand_only in CARDS:
        draw_card(slug, label, sub, accent, brand_only, fp).save(OG_DIR / f"{slug}.png", optimize=True)

    print(f"폰트: {fp}")
    print(f"아이콘 4종 + 공유 카드 {len(CARDS)}장 → {STATIC}, {OG_DIR}")


if __name__ == "__main__":
    main()
