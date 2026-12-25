#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""뭐라도 사이트의 아이콘·공유 카드(og:image)·파비콘을 만든다. (다크·골드 MWORADO)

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

# 다크 에디토리얼 · 샴페인 골드 (static/style.css 와 같은 토큰)
BG_DEEP = (6, 8, 13)         # #06080d
BG = (9, 12, 18)             # #090c12
SURFACE = (16, 21, 32)       # #101520
SURFACE_2 = (22, 29, 43)     # #161d2b
INK = (243, 239, 230)        # #f3efe6
INK_SOFT = (221, 215, 203)   # #ddd7cb
BODY = (211, 206, 195)       # #d3cec3
MUTED = (167, 176, 190)      # #a7b0be
MUTED_2 = (125, 135, 152)    # #7d8798
GOLD = (216, 185, 121)       # #d8b979
GOLD_BRIGHT = (232, 208, 156)  # #e8d09c
GOLD_DIM = (156, 132, 85)    # #9c8455

TAGLINE_MAIN = "실시간 바다·물때·조류"
TAGLINE_SUB = "낚시·해루질 가이드 · 수온·파고·바람·기온"
TAGLINE_FOOT = "실시간 바다·물때·조류 · 낚시·해루질 가이드"
SITE_URL = "www.n2vana.com"

CARDS = [
    ("default", TAGLINE_MAIN, TAGLINE_SUB, None, True),
    ("trips", "조행기", "직접 다녀온 바다의 조과와 현장 이야기", (216, 185, 121), False),
    ("tackle", "채비·노하우", "드랙 세팅·채비·장비 관리·공략법", (203, 166, 104), False),
    ("gear", "장비 리뷰", "로드·릴·합사·에기, 직접 써본 이야기", (190, 146, 88), False),
    ("sea", "바다·날씨", "수온·물때·바람·태풍, 출조 전에 읽기", (232, 208, 156), False),
    ("species", "어종별 노트", "무늬오징어·피문어·갑오징어·주꾸미·돌문어", (205, 148, 110), False),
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


def find_serif_font(sans_fp: Path, explicit: str | None = None) -> Path:
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    env = os.environ.get("N2VANA_SERIF_FONT", "").strip()
    if env:
        cands.append(Path(env))
    cands += [
        sans_fp.parent / "NotoSerifCJKkr-Regular.ttf",
        sans_fp.parent / "NotoSerifCJKkr-Bold.otf",
        Path("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSerifCJKkr-Regular.ttf"),
        Path("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Bold.otf"),
    ]
    for p in cands:
        if p.exists():
            return p
    return sans_fp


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


def fit_font(d: ImageDraw.ImageDraw, txt: str, fp: Path, start: int, min_size: int, max_w: int) -> ImageFont.FreeTypeFont:
    size = start
    while size > min_size:
        f = font(fp, size)
        if text_w(d, txt, f) <= max_w:
            return f
        size -= 2
    return font(fp, min_size)


def tracked_text(d: ImageDraw.ImageDraw, x: float, y: float, txt: str, f: ImageFont.FreeTypeFont,
                 fill: tuple, tracking: float = 0.0, anchor_right: bool = False) -> float:
    """글자 사이를 띄운 텍스트. 전체 폭을 돌려준다."""
    widths = [d.textlength(ch, font=f) for ch in txt]
    total = sum(widths) + tracking * max(0, len(txt) - 1)
    if anchor_right:
        x -= total
    cx = x
    for ch, w in zip(txt, widths):
        d.text((cx, y), ch, font=f, fill=fill)
        cx += w + tracking
    return total


def draw_mark(img: Image.Image, x0: int, y0: int, size: int, serif_fp: Path) -> None:
    """다크 라운드 사각형 + 골드 테두리·궤도 + 아이보리 '뭐' + 물결."""
    d = ImageDraw.Draw(img)
    outline = 2 if size >= 60 else 1
    d.rounded_rectangle((x0, y0, x0 + size, y0 + size), radius=int(size * 0.145), fill=BG_DEEP,
                        outline=GOLD + (255,), width=outline)
    cx, cy = x0 + size / 2, y0 + size / 2
    r = size * 0.335
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=GOLD + (255,), width=max(2, int(size * 0.028)))
    f = font(serif_fp, int(size * 0.37))
    tb = d.textbbox((0, 0), "뭐", font=f)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    d.text((cx - tw / 2 - tb[0], cy - th / 2 - tb[1] - size * 0.085), "뭐", font=f, fill=INK)
    # 물결
    pts = []
    for i in range(41):
        t = i / 40
        x = cx - r * 0.72 + (r * 1.44) * t
        y = cy + r * 0.60 + math.sin(t * math.pi * 2) * size * 0.026
        pts.append((x, y))
    d.line(pts, fill=GOLD + (255,), width=max(2, int(size * 0.024)), joint="curve")


def gradient_card(accent: tuple[int, int, int]) -> Image.Image:
    """짙은 심해 다크 → 서피스 그라데이션에 골드 글로우·궤도 장식."""
    small = Image.new("RGB", (60, 30))
    px = small.load()
    for y in range(30):
        for x in range(60):
            t = (x / 59) * 0.55 + (y / 29) * 0.45
            px[x, y] = tuple(int(BG_DEEP[i] + (SURFACE_2[i] - BG_DEEP[i]) * (t ** 1.15)) for i in range(3))
    img = small.resize((W, H), Image.LANCZOS).convert("RGBA")

    # 오른쪽 위 샴페인 골드 글로우 (은은하게)
    glow = Image.new("L", (120, 120), 0)
    gd = ImageDraw.Draw(glow)
    for i in range(56, 0, -1):
        rr = 60 * i / 56
        gd.ellipse((60 - rr, 60 - rr, 60 + rr, 60 + rr), fill=int(46 * (1 - i / 56) ** 1.7))
    mask = glow.resize((W, H), Image.LANCZOS)
    layer = Image.new("RGBA", (W, H), accent + (0,))
    layer.putalpha(mask)
    img.alpha_composite(layer)

    d = ImageDraw.Draw(img)
    # 큰 궤도 아크
    d.ellipse((W - 470, -290, W + 190, 370), outline=GOLD + (70,), width=2)
    d.ellipse((W - 590, -190, W + 300, 700), outline=INK + (20,), width=2)
    cx, cy, r = W - 140, 40, 330
    a = math.radians(46)
    px2, py2 = cx + r * math.sin(a), cy + r * math.cos(a)
    d.ellipse((px2 - 6, py2 - 6, px2 + 6, py2 + 6), fill=GOLD + (235,))
    for i in range(7):
        for j in range(4):
            x = W - 330 + i * 22
            y = 372 + j * 22
            d.ellipse((x, y, x + 3, y + 3), fill=GOLD + (46,))
    return img


def draw_card(slug: str, label: str, sub: str, accent: tuple[int, int, int] | None,
              brand_only: bool, fp: Path, serif_fp: Path) -> Image.Image:
    acc = accent or GOLD
    img = gradient_card(acc)
    d = ImageDraw.Draw(img)

    # 좌상단 브랜드: 마크 + 뭐라도 + MWORADO
    draw_mark(img, 70, 52, 78, serif_fp)
    d = ImageDraw.Draw(img)
    d.text((166, 50), "뭐라도", font=font(serif_fp, 38), fill=INK)
    tracked_text(d, 169, 104, "MWORADO · FIELD NOTE", font(fp, 17), GOLD, tracking=3.2)

    # 우상단 분류 라벨 (기본 카드는 LIVE 표시)
    kicker = "LIVE" if brand_only else "FIELD NOTE"
    tracked_text(d, W - 70, 78, kicker, font(fp, 18), GOLD, tracking=4.0, anchor_right=True)
    d.line((W - 70 - 150, 112, W - 70, 112), fill=GOLD + (110,), width=1)

    # 메인 타이틀
    top = 250
    d.rounded_rectangle((80, top - 6, 88, top + 150), radius=4, fill=acc)
    title_f = fit_font(d, label, serif_fp, 92 if brand_only else 104, 56, W - 116 - 220)
    d.text((116, top - 22), label, font=title_f, fill=INK)

    # 서브타이틀
    sub_f = font(fp, 30)
    d.text((118, top + 138), fit(d, sub, sub_f, W - 118 - 80), font=sub_f, fill=INK_SOFT)

    # 하단 푸터
    d.line((80, H - 96, W - 80, H - 96), fill=GOLD + (70,), width=1)
    small = font(fp, 22)
    d.text((80, H - 74), TAGLINE_FOOT, font=small, fill=MUTED)
    d.text((W - 80 - text_w(d, SITE_URL, small), H - 74), SITE_URL, font=small, fill=GOLD)
    return img.convert("RGB")


def make_icon(serif_fp: Path) -> Image.Image:
    size = 512
    img = Image.new("RGB", (size, size), BG_DEEP)
    draw_mark(img, 0, 0, size, serif_fp)
    return img


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="74" fill="#06080d"/>
  <rect x="6" y="6" width="500" height="500" rx="68" fill="none" stroke="#d8b979" stroke-width="10"/>
  <circle cx="256" cy="256" r="170" fill="none" stroke="#d8b979" stroke-width="14"/>
  <path d="M112 356c24-18 48-18 72 0s48 18 72 0 48-18 72 0 48 18 72 0" fill="none" stroke="#d8b979" stroke-width="12" stroke-linecap="round"/>
  <text x="256" y="292" text-anchor="middle" font-family="'Noto Serif KR','Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',serif" font-size="200" font-weight="600" fill="#f3efe6">뭐</text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="뭐라도 아이콘·공유 카드 생성")
    parser.add_argument("--font", help="Noto Sans CJK KR Bold 파일 경로")
    parser.add_argument("--serif-font", help="Noto Serif CJK KR 파일 경로")
    args = parser.parse_args()

    fp = find_font(args.font)
    serif_fp = find_serif_font(fp, args.serif_font)
    STATIC.mkdir(parents=True, exist_ok=True)
    OG_DIR.mkdir(parents=True, exist_ok=True)

    icon = make_icon(serif_fp)
    icon.save(STATIC / "icon-512.png", optimize=True)
    icon.resize((180, 180), Image.LANCZOS).save(STATIC / "apple-touch-icon.png", optimize=True)
    icon.save(STATIC / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    (STATIC / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")

    for slug, label, sub, accent, brand_only in CARDS:
        draw_card(slug, label, sub, accent, brand_only, fp, serif_fp).save(OG_DIR / f"{slug}.png", optimize=True)

    print(f"폰트: {fp} / {serif_fp}")
    print(f"아이콘 4종 + 공유 카드 {len(CARDS)}장 → {STATIC}, {OG_DIR}")


if __name__ == "__main__":
    main()
