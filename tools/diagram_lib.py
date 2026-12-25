#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""뭐라도(n2vana) 다크 에디토리얼 도표 이미지 공통 렌더러.

- 캔버스: 논리 좌표 1200x675 (16:9), 실제 렌더링은 2배(2400x1350) 후 LANCZOS 축소
- 팔레트: 배경 #090c12 · 카드 #111622 · 골드 #d8b979 · 본문 #f3f1ea
- 폰트: Noto Sans CJK KR (Regular만 있어 굵기는 stroke_width로 보정)
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "static" / "images" / "diagrams"

W, H = 1200, 675
S = 2  # 렌더 배율

FONT_SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

# 팔레트 ---------------------------------------------------------------
BG = "#090c12"
BG_DEEP = "#06080d"
CARD = "#111622"
CARD_2 = "#161d2b"
CARD_3 = "#1b2434"
INK = "#f3f1ea"
BODY = "#d3cec3"
MUTED = "#a7b0be"
MUTED_2 = "#7d8798"
GOLD = "#d8b979"
GOLD_BRIGHT = "#e8d09c"
GOLD_DIM = "#9c8455"
LINE_GOLD = (216, 185, 121, 66)
LINE_GOLD_STRONG = (216, 185, 121, 132)
LINE_WHITE = (255, 255, 255, 26)
LINE_SOFT = (255, 255, 255, 16)

_font_cache: dict[int, ImageFont.FreeTypeFont] = {}


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgba(value: str | tuple[int, int, int], alpha: int = 255) -> tuple[int, int, int, int]:
    if isinstance(value, str):
        r, g, b = hex_rgb(value)
    else:
        r, g, b = value
    return (r, g, b, alpha)


def font(size: float) -> ImageFont.FreeTypeFont:
    px = int(round(size * S))
    if px not in _font_cache:
        _font_cache[px] = ImageFont.truetype(FONT_SANS, px)
    return _font_cache[px]


class Canvas:
    """논리 좌표(1200x675)로 그리는 헬퍼."""

    def __init__(self) -> None:
        base = Image.new("RGB", (W * S, H * S), BG)
        glow = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        # 우상단 은은한 골드 글로우 + 좌하단 심해 블루
        gd.ellipse([760 * S, -300 * S, 1600 * S, 420 * S], fill=(216, 185, 121, 30))
        gd.ellipse([-320 * S, 430 * S, 560 * S, 1020 * S], fill=(28, 52, 86, 92))
        glow = glow.filter(ImageFilter.GaussianBlur(110 * S))
        base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")
        self.img = base.convert("RGBA")
        self.d = ImageDraw.Draw(self.img)

    # 기본 도형 ------------------------------------------------------
    def _blend(self, x: float, y: float, color: tuple[int, int, int, int]) -> tuple[int, int, int]:
        """알파가 있는 색을 현재 캔버스 픽셀과 직접 합성(반투명 효과)."""
        px, py = min(max(int(x * S), 0), W * S - 1), min(max(int(y * S), 0), H * S - 1)
        base = self.img.getpixel((px, py))[:3]
        a = color[3] / 255.0
        return tuple(int(round(color[i] * a + base[i] * (1 - a))) for i in range(3))  # type: ignore[return-value]

    def _layer(self) -> tuple[Image.Image, ImageDraw.ImageDraw]:
        layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        return layer, ImageDraw.Draw(layer)

    def _commit(self, layer: Image.Image) -> None:
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)

    def rect(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        fill: str | tuple | None = None,
        outline: tuple | str | None = None,
        width: float = 1.0,
        radius: float = 10.0,
    ) -> None:
        f = rgba(fill) if isinstance(fill, str) else fill
        o = rgba(outline) if isinstance(outline, str) else outline
        alpha_f = bool(f and len(f) == 4 and f[3] < 255)
        alpha_o = bool(o and len(o) == 4 and o[3] < 255)
        if alpha_f or alpha_o:
            layer, ld = self._layer()
            ld.rounded_rectangle(
                [x0 * S, y0 * S, x1 * S, y1 * S],
                radius=radius * S, fill=f, outline=o, width=max(1, int(round(width * S))),
            )
            self._commit(layer)
            return
        self.d.rounded_rectangle(
            [x0 * S, y0 * S, x1 * S, y1 * S],
            radius=radius * S,
            fill=f,
            outline=o,
            width=max(1, int(round(width * S))),
        )

    def ellipse(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        fill=None,
        outline=None,
        width: float = 1.0,
    ) -> None:
        f = rgba(fill) if isinstance(fill, str) else fill
        o = rgba(outline) if isinstance(outline, str) else outline
        alpha_f = bool(f and len(f) == 4 and f[3] < 255)
        alpha_o = bool(o and len(o) == 4 and o[3] < 255)
        if alpha_f or alpha_o:
            layer, ld = self._layer()
            ld.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=f, outline=o, width=max(1, int(round(width * S))))
            self._commit(layer)
            return
        self.d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=f, outline=o, width=max(1, int(round(width * S))))

    def line(self, x0: float, y0: float, x1: float, y1: float, color=LINE_GOLD, width: float = 1.0) -> None:
        c = rgba(color) if isinstance(color, str) else color
        if len(c) == 4 and c[3] < 255:
            c = self._blend((x0 + x1) / 2, (y0 + y1) / 2, c)
        self.d.line([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, width=max(1, int(round(width * S))))

    def poly(self, points: Sequence[tuple[float, float]], fill=None, outline=None) -> None:
        pts = [(x * S, y * S) for x, y in points]
        f = rgba(fill) if isinstance(fill, str) else fill
        o = rgba(outline) if isinstance(outline, str) else outline
        alpha_f = bool(f and len(f) == 4 and f[3] < 255)
        alpha_o = bool(o and len(o) == 4 and o[3] < 255)
        if alpha_f or alpha_o:
            layer, ld = self._layer()
            ld.polygon(pts, fill=f, outline=o)
            self._commit(layer)
            return
        self.d.polygon(pts, fill=f, outline=o)

    # 글자 ------------------------------------------------------------
    def text_len(self, s: str, size: float, bold: bool = False, tracking: float = 0.0) -> float:
        f = font(size)
        if tracking:
            return sum(f.getlength(ch) for ch in s) / S + tracking * max(0, len(s) - 1)
        return f.getlength(s) / S

    def text(
        self,
        x: float,
        y: float,
        s: str,
        size: float = 16,
        color: str | tuple = INK,
        bold: bool = False,
        anchor: str = "la",
        tracking: float = 0.0,
        max_w: float | None = None,
    ) -> float:
        """한 줄 텍스트. anchor는 Pillow 형식(la, ma, ra, ls ...). 그린 문자열의 논리 폭을 돌려준다."""
        f = font(size)
        c = rgba(color) if isinstance(color, str) else color
        sw = max(1, int(round(size * S * 0.024))) if bold else 0
        if tracking:
            total = self.text_len(s, size, bold, tracking)
            if max_w is not None and total > max_w:
                raise ValueError(f"text overflow ({total:.1f}>{max_w}): {s!r}")
            if anchor[0] == "m":
                x = x - total / 2
            elif anchor[0] == "r":
                x = x - total
            cx = x
            for ch in s:
                self.d.text(
                    (cx * S, y * S), ch, font=f, fill=c, anchor="l" + anchor[1], stroke_width=sw, stroke_fill=c
                )
                cx += f.getlength(ch) / S + tracking
            return total
        width = f.getlength(s) / S
        if max_w is not None and width > max_w:
            raise ValueError(f"text overflow ({width:.1f}>{max_w}): {s!r}")
        self.d.text((x * S, y * S), s, font=f, fill=c, anchor=anchor, stroke_width=sw, stroke_fill=c)
        return width

    def fit_size(self, s: str, size: float, max_w: float, min_size: float = 12.0, bold: bool = False) -> float:
        cur = size
        while cur > min_size and self.text_len(s, cur, bold) > max_w:
            cur -= 0.5
        return cur

    def wrap(self, s: str, size: float, max_w: float, bold: bool = False) -> list[str]:
        """공백 단위로 줄바꿈. 한 단어가 너무 길면 글자 단위로 자른다."""
        f = font(size)
        if bold:
            sw_pad = max(1, int(round(size * S * 0.024))) / S
        else:
            sw_pad = 0.0
        limit = max_w - sw_pad
        lines: list[str] = []
        for para in str(s).split("\n"):
            words = para.split(" ")
            cur = ""
            for word in words:
                trial = word if not cur else cur + " " + word
                if f.getlength(trial) / S <= limit:
                    cur = trial
                    continue
                if cur:
                    lines.append(cur)
                    cur = ""
                # 단어 하나가 한 줄을 넘는 경우 글자 단위로 분해
                if f.getlength(word) / S <= limit:
                    cur = word
                else:
                    chunk = ""
                    for ch in word:
                        if f.getlength(chunk + ch) / S <= limit:
                            chunk += ch
                        else:
                            if chunk:
                                lines.append(chunk)
                            chunk = ch
                    cur = chunk
            lines.append(cur)
        return lines

    def text_block(
        self,
        x: float,
        y: float,
        s: str,
        size: float = 15.5,
        color: str | tuple = BODY,
        max_w: float = 300,
        line_h: float = 1.42,
        bold: bool = False,
        align: str = "left",
    ) -> float:
        """줄바꿈 텍스트 블록. 다음 줄의 y(논리)를 돌려준다."""
        lines = self.wrap(s, size, max_w, bold)
        cy = y
        for ln in lines:
            if align == "center":
                self.text(x + max_w / 2, cy, ln, size, color, bold, anchor="ma")
            elif align == "right":
                self.text(x + max_w, cy, ln, size, color, bold, anchor="ra")
            else:
                self.text(x, cy, ln, size, color, bold, anchor="la")
            cy += size * line_h
        return cy

    # 조합 컴포넌트 ----------------------------------------------------
    def frame(self, kicker: str, title: str, sub: str = "", footer_note: str = "실시간 바다·물때·조류 · 낚시·해루질 가이드") -> None:
        """상단 브랜드·제목, 하단 푸터. 콘텐츠 영역은 y=164..622."""
        # 좌상단 브랜드
        self.ellipse(60, 32, 70, 42, fill=GOLD)
        self.text(79, 27, "뭐라도", 14.5, GOLD_BRIGHT, bold=True, anchor="la")
        self.text(130, 29, "MWORADO · FIELD NOTE", 11.5, MUTED, anchor="la", tracking=1.6)
        # 우상단 분류
        self.text(1140, 29, kicker, 12.5, GOLD, anchor="ra", tracking=1.2)
        self.line(60, 56, 1140, 56, (216, 185, 121, 56), 1)
        # 제목 (한 줄에 안 들어가면 자동 축소, 최소 24px)
        size = self.fit_size(title, 32, 1080, 24, bold=True)
        self.text(60, 71, title, size, INK, bold=True, anchor="la", max_w=1080)
        if sub:
            self.text(60, 118, sub, 15.5, MUTED, anchor="la", max_w=1080)
        # 하단 푸터
        self.line(60, 634, 1140, 634, (255, 255, 255, 22), 1)
        self.text(60, 642, "www.n2vana.com", 11.5, GOLD_DIM, anchor="la", tracking=0.6)
        self.text(1140, 642, footer_note, 11.5, MUTED_2, anchor="ra")

    def card(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        fill: str = CARD,
        outline: tuple = LINE_GOLD,
        radius: float = 10,
        accent: str | None = None,
        accent_w: float = 3,
    ) -> None:
        """기본 카드. accent='top'/'left'면 골드 액센트 바."""
        self.rect(x0, y0, x1, y1, fill=fill, outline=outline, radius=radius)
        if accent == "top":
            self.d.rounded_rectangle(
                [(x0 + 14) * S, y0 * S, (x0 + 14 + 44) * S, (y0 + accent_w) * S],
                radius=1.5 * S,
                fill=rgba(GOLD),
            )
        elif accent == "left":
            self.d.rounded_rectangle(
                [x0 * S, (y0 + 14) * S, (x0 + accent_w) * S, (y1 - 14) * S],
                radius=1.5 * S,
                fill=rgba(GOLD),
            )

    def pill(
        self,
        x: float,
        y: float,
        label: str,
        size: float = 13.5,
        fg: str = GOLD_BRIGHT,
        bg: tuple = (216, 185, 121, 30),
        pad_x: float = 12,
        h: float = 28,
        outline: tuple | None = None,
        bold: bool = False,
    ) -> float:
        w = self.text_len(label, size, bold) + pad_x * 2
        self.rect(x, y, x + w, y + h, fill=bg, outline=outline, radius=h / 2, width=1)
        self.text(x + w / 2, y + (h - size * 1.22) / 2, label, size, fg, bold=bold, anchor="ma")
        return w

    def section_label(self, x: float, y: float, ko: str, en: str = "", color: str = GOLD) -> None:
        if en:
            self.text(x, y + 3, en, 11.5, GOLD_DIM, anchor="la", tracking=1.4)
            w = self.text_len(en, 11.5, tracking=1.4)
            self.text(x + w + 10, y - 1, ko, 16.5, color, bold=True, anchor="la")
        else:
            self.text(x, y - 1, ko, 16.5, color, bold=True, anchor="la")

    def arrow_right(self, x0: float, x1: float, y: float, color: str = GOLD, width: float = 1.6) -> None:
        self.line(x0, y, x1 - 7, y, color, width)
        self.poly([(x1, y), (x1 - 10, y - 6), (x1 - 10, y + 6)], fill=color)

    def arrow_down(self, x0: float, y0: float, y1: float, color: str = GOLD, width: float = 1.6) -> None:
        self.line(x0, y0, x0, y1 - 7, color, width)
        self.poly([(x0, y1), (x0 - 6, y1 - 10), (x0 + 6, y1 - 10)], fill=color)

    def stars(self, x: float, y: float, score: int, size: float = 19, anchor_right: bool = False) -> float:
        """★ 점수(0~5)를 골드/딤으로 그린다."""
        full = "★" * score
        empty = "☆" * (5 - score)
        f = font(size)
        w = f.getlength(full) / S
        if anchor_right:
            x = x - (f.getlength("★" * 5) / S)
        if full:
            self.d.text((x * S, y * S), full, font=f, fill=rgba(GOLD_BRIGHT), anchor="la")
        if empty:
            self.d.text(((x + w) * S, y * S), empty, font=f, fill=rgba(GOLD_DIM), anchor="la")
        return f.getlength("★" * 5) / S

    def save(self, name: str) -> Path:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        out = OUT_DIR / name
        small = self.img.convert("RGB").resize((W, H), Image.LANCZOS)
        small.save(out, "PNG", optimize=True)
        return out

    # 테이블 ----------------------------------------------------------
    def table(
        self,
        x0: float,
        y0: float,
        x1: float,
        widths: Sequence[float],
        header: Sequence[str],
        rows: Iterable[Sequence[str]],
        row_h: float = 44,
        head_h: float = 46,
        size: float = 16.5,
        head_size: float = 15,
        highlight: Sequence[int] = (),
        aligns: Sequence[str] | None = None,
        first_bold: bool = False,
        cell_colors: dict[tuple[int, int], str] | None = None,
    ) -> float:
        """헤더 + 행 테이블 카드. 그린 아래쪽 y를 돌려준다."""
        total_w = x1 - x0
        scale = total_w / sum(widths)
        widths = [w * scale for w in widths]
        rows = [list(r) for r in rows]
        y1 = y0 + head_h + row_h * len(rows)
        self.rect(x0, y0, x1, y1, fill=CARD, outline=LINE_GOLD, radius=10)
        # 헤더 배경
        self.d.rounded_rectangle(
            [(x0 + 1) * S, (y0 + 1) * S, (x1 - 1) * S, (y0 + head_h) * S],
            radius=9 * S,
            fill=(22, 29, 43, 255),
        )
        self.d.rectangle([(x0 + 1) * S, (y0 + head_h - 10) * S, (x1 - 1) * S, (y0 + head_h) * S], fill=(22, 29, 43, 255))
        self.line(x0 + 1, y0 + head_h, x1 - 1, y0 + head_h, LINE_GOLD)
        # 열 x좌표
        xs = [x0]
        for w in widths:
            xs.append(xs[-1] + w)
        # 헤더 글자
        for ci, label in enumerate(header):
            if aligns and aligns[ci] == "center":
                cx = (xs[ci] + xs[ci + 1]) / 2
                self.text(cx, y0 + (head_h - head_size * 1.25) / 2, label, head_size, GOLD, bold=True, anchor="ma", max_w=widths[ci] - 16)
            else:
                self.text(xs[ci] + 20, y0 + (head_h - head_size * 1.25) / 2, label, head_size, GOLD, bold=True, anchor="la", max_w=widths[ci] - 30)
        # 행
        for ri, row in enumerate(rows):
            ry = y0 + head_h + ri * row_h
            if ri > 0:
                self.line(x0 + 14, ry, x1 - 14, ry, LINE_SOFT)
            for ci, cell in enumerate(row):
                color: str = BODY
                if ci == 0:
                    color = INK
                if ci in highlight:
                    color = GOLD_BRIGHT
                if cell_colors and (ri, ci) in cell_colors:
                    color = cell_colors[(ri, ci)]
                bold = (ci == 0 and first_bold) or (ci in highlight)
                if aligns and aligns[ci] == "center":
                    cx = (xs[ci] + xs[ci + 1]) / 2
                    self.text(cx, ry + (row_h - size * 1.25) / 2, cell, size, color, bold=bold, anchor="ma", max_w=widths[ci] - 16)
                else:
                    self.text(xs[ci] + 20, ry + (row_h - size * 1.25) / 2, cell, size, color, bold=bold, anchor="la", max_w=widths[ci] - 30)
        return y1

    def chip_grid(
        self,
        x0: float,
        y0: float,
        x1: float,
        items: Sequence[str],
        cols: int = 3,
        gap_x: float = 10,
        gap_y: float = 10,
        h: float = 38,
        size: float = 14.5,
        fill: str = CARD_2,
        outline: tuple = LINE_WHITE,
        color: str = BODY,
        bold: bool = False,
        dot: str | None = None,
    ) -> float:
        """동일 크기 칩 그리드. 아래 y를 돌려준다."""
        w = (x1 - x0 - gap_x * (cols - 1)) / cols
        rows = (len(items) + cols - 1) // cols
        for i, item in enumerate(items):
            r, c = divmod(i, cols)
            cx0 = x0 + c * (w + gap_x)
            cy0 = y0 + r * (h + gap_y)
            self.rect(cx0, cy0, cx0 + w, cy0 + h, fill=fill, outline=outline, radius=8, width=1)
            tx = cx0 + 14
            if dot:
                self.ellipse(cx0 + 12, cy0 + h / 2 - 3.5, cx0 + 19, cy0 + h / 2 + 3.5, fill=dot)
                tx = cx0 + 27
            self.text(tx, cy0 + (h - size * 1.22) / 2, item, size, color, bold=bold, anchor="la", max_w=cx0 + w - tx - 10)
        return y0 + rows * h + (rows - 1) * gap_y
