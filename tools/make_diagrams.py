#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""뭐라도(n2vana) 사진 없는 글 18편 — 다크 에디토리얼 도표 PNG 생성기.

실행: python3 tools/make_diagrams.py
출력: static/images/diagrams/<slug>-diagram.png (1200x675)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from diagram_lib import (  # noqa: E402
    BG,
    BODY,
    CARD,
    CARD_2,
    CARD_3,
    GOLD,
    GOLD_BRIGHT,
    GOLD_DIM,
    INK,
    LINE_GOLD,
    LINE_GOLD_STRONG,
    LINE_SOFT,
    LINE_WHITE,
    MUTED,
    MUTED_2,
    Canvas,
    rgba,
)

BODY_BLUE = "#9dc1e0"


def bullets(
    c: Canvas,
    x: float,
    y: float,
    items: list[str],
    size: float = 15,
    max_w: float = 420,
    color: str = BODY,
    dot: str = GOLD,
    line_h: float = 1.42,
    gap: float = 9,
    indent: float = 18,
    dot_size: float = 5,
) -> float:
    cy = y
    for item in items:
        c.ellipse(x, cy + size * 0.5 - dot_size / 2, x + dot_size, cy + size * 0.5 + dot_size / 2, fill=dot)
        cy = c.text_block(x + indent, cy, item, size, color, max_w - indent, line_h)
        cy += gap
    return cy


# ---------------------------------------------------------------------------
# 01. 12합사 vs 4합사
# ---------------------------------------------------------------------------
def d_12braid_vs_4braid() -> Canvas:
    c = Canvas()
    c.frame(
        "GEAR · 합사 비교",
        "12합사 vs 4합사 — 같은 호수, 다른 사용감",
        "동해 피문어 낚시 · 문어·에깅 등 용도에 따라 선택이 달라진다",
    )
    y1 = c.table(
        60, 162, 1140, [230, 425, 425],
        ["구분", "4합사", "12합사"],
        [
            ["원사 개수", "4가닥", "12가닥"],
            ["표면", "거칠다", "매우 부드럽다"],
            ["캐스팅 거리", "보통", "더 멀리 나감"],
            ["소음", "큼", "매우 적음"],
            ["내마모성", "좋음", "약간 약한 편"],
            ["감도", "좋음", "매우 좋음"],
            ["가격", "저렴", "2~4배 비쌈"],
        ],
        row_h=40, head_h=42, size=16.5, head_size=15.5, highlight=(2,), first_bold=True,
    )
    # 하단 추천 2카드
    top = y1 + 16
    c.card(60, top, 594, 620, accent="top")
    c.text(84, top + 14, "4합사 추천", 13.5, GOLD, bold=True, anchor="la", tracking=0.6)
    c.text(84, top + 36, "문어 · 바닥을 긁는 낚시", 21, INK, bold=True, anchor="la", max_w=480)
    c.text_block(84, top + 68, "동해 피문어 선상에서 가장 많이 쓰는 3~5호. 가격 부담이 적고 마모에 강하다.", 14, BODY, 486)
    c.card(606, top, 1140, 620, accent="top")
    c.text(630, top + 14, "12합사 추천", 13.5, GOLD, bold=True, anchor="la", tracking=0.6)
    c.text(630, top + 36, "에깅 · 장거리 캐스팅", 21, INK, bold=True, anchor="la", max_w=480)
    c.text_block(630, top + 68, "가이드 마찰과 소음이 적고 감도·비거리가 좋다. 바닥 마찰이 많으면 관리가 중요.", 14, BODY, 486)
    return c


# ---------------------------------------------------------------------------
# 02. 에크만 수송
# ---------------------------------------------------------------------------
def d_ekman_transport() -> Canvas:
    c = Canvas()
    c.frame(
        "SEA · 바다·날씨",
        "에크만 수송 — 바람이 바다를 90° 옆으로 민다",
        "북반구에서는 바람 방향 기준으로 표층 해수가 오른쪽 90°로 이동한다",
    )
    # 왼쪽: 원리 그림 카드
    c.card(60, 162, 470, 396)
    c.text(82, 178, "표층 해수의 이동", 16.5, INK, bold=True, anchor="la")
    c.text_len("표층 해수의 이동", 16.5, True)
    c.text(448, 180, "북반구 기준", 12.5, GOLD, anchor="ra")
    # 바람 화살표 (동쪽 →)
    c.line(96, 240, 292, 240, GOLD, 2)
    c.poly([(304, 240), (290, 232), (290, 248)], fill=GOLD)
    c.text(96, 210, "바람", 14, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(304, 212, "예: 동풍", 12.5, MUTED, anchor="ra")
    # 표층 해수 화살표 (남쪽 ↓ = 오른쪽 90°)
    c.line(330, 252, 330, 356, BODY_BLUE, 2)
    c.poly([(330, 368), (322, 354), (338, 354)], fill=BODY_BLUE)
    c.text(348, 276, "표층 해수", 14, BODY_BLUE, bold=True, anchor="la")
    c.text(348, 300, "오른쪽 90°", 14, GOLD_BRIGHT, bold=True, anchor="la")
    # 직각 표시
    c.line(316, 240, 316, 252, GOLD_DIM, 1.5)
    c.line(316, 252, 330, 252, GOLD_DIM, 1.5)
    c.text(96, 366, "동풍이 불면 → 바닷물은 남쪽으로", 13, MUTED, anchor="la")
    # 오른쪽: 용승 / 침강
    c.card(486, 162, 805, 396, accent="left")
    c.text(510, 178, "용승", 18, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(556, 181, "Upwelling", 12, GOLD_DIM, anchor="la", tracking=0.8)
    c.text_block(510, 212, "표층수가 바다 밖으로 밀려나간다", 14, INK, 272, line_h=1.38)
    c.text_block(510, 244, "차갑고 영양염 풍부한 심층수 상승 → 베이트가 모이고 활성도 ↑", 14, BODY, 272, line_h=1.48)
    c.pill(510, 344, "먹잇감·산소 풍부", 12.5, GOLD_BRIGHT, (216, 185, 121, 28), outline=LINE_GOLD)
    c.card(821, 162, 1140, 396, accent="left")
    c.text(845, 178, "침강", 18, BODY_BLUE, bold=True, anchor="la")
    c.text(891, 181, "Downwelling", 12, MUTED_2, anchor="la", tracking=0.8)
    c.text_block(845, 212, "표층수가 연안으로 밀려온다", 14, INK, 272, line_h=1.38)
    c.text_block(845, 244, "따뜻한 표층수가 쌓이고 먹잇감이 분산 → 산소↓ · 입질↓", 14, BODY, 272, line_h=1.48)
    c.pill(845, 344, "입질이 뜸해질 수 있음", 12.5, MUTED, (255, 255, 255, 16), outline=LINE_WHITE)
    # 해역별 카드 3개
    c.section_label(60, 412, "해역별로 이렇게 본다", "REGION")
    regs = [
        ("서해 · 갑오징어", "북서풍이 며칠 지속 → 연안 용승으로 먹이 활동이 살아나는 경우", "남풍이 길게 불면 활성도↓ 사례"),
        ("동해 · 피문어", "여름철 남풍 지속 → 연안 용승(수온 4~6℃↓ 사례) → 조황 급상승", "북풍 지속 → 더 깊은 곳으로 이동"),
        ("남해 · 무늬오징어·돌문어", "무늬오징어는 적정 수온 유지가 핵심 · 돌문어는 비 온 뒤 깊은 암반", "북풍 계열 용승 시 수온 급락 가능"),
    ]
    xs = [(60, 412), (424, 776), (788, 1140)]
    for (x0, x1), (name, line1, line2) in zip(xs, regs):
        c.card(x0, 446, x1, 572, fill=CARD, outline=LINE_WHITE)
        c.text(x0 + 18, 458, name, 15.5, GOLD_BRIGHT, bold=True, anchor="la", max_w=x1 - x0 - 36)
        c.text_block(x0 + 18, 486, line1, 13.5, BODY, x1 - x0 - 36, line_h=1.42)
        c.text_block(x0 + 18, 538, line2, 13, MUTED, x1 - x0 - 36, line_h=1.35)
    # 하단 체크 바
    c.rect(60, 586, 1140, 622, fill=(216, 185, 121, 18), outline=LINE_GOLD, radius=8)
    c.text(78, 595, "출조 전 체크", 13.5, GOLD, bold=True, anchor="la")
    c.text(196, 595, "최근 2~3일 풍향 · 풍속 · 수온 변화를 물때보다 먼저 확인", 14, INK, anchor="la", max_w=920)
    return c


# ---------------------------------------------------------------------------
# 03. 세피아 CI4+ vs XR
# ---------------------------------------------------------------------------
def d_sephia_ci4_vs_xr() -> Canvas:
    c = Canvas()
    c.frame(
        "GEAR · 무늬 캐스팅 로드",
        "세피아 CI4+ S806M vs 세피아 XR 86ML",
        "17 세피아 CI4+ → 21 세피아 XR · 중고 15만 원 이하 CI4+는 지금도 가성비",
    )
    # 왼쪽 CI4+
    c.card(60, 162, 570, 452, accent="top")
    c.text(84, 180, "17 세피아 CI4+ S806M", 21, INK, bold=True, anchor="la")
    c.pill(84, 214, "100g 초반", 12.5)
    c.pill(174, 214, "명기", 12.5)
    bullets(c, 84, 258, [
        "상당히 가벼움 (100g 초반) · 허리 강함",
        "감도 좋음 · 지금도 명기로 평가",
        "최신 XR보다 진동 전달력은 조금 떨어짐",
        "블랭크·가이드·릴시트가 한 세대 전",
    ], 14.5, 464, line_h=1.42, gap=8)
    c.text(84, 416, "흰색 초리 = 후기형(터프텍 α) / 검은 초리 = 초기형", 12.5, MUTED, anchor="la", max_w=470)
    # 가운데 화살표
    c.arrow_right(580, 620, 300, GOLD_DIM, 1.6)
    # 오른쪽 XR
    c.card(630, 162, 1140, 452, accent="top")
    c.text(654, 180, "21 세피아 XR 86ML", 21, INK, bold=True, anchor="la")
    c.pill(654, 214, "스파이럴 X", 12.5)
    c.pill(754, 214, "하이파워 X", 12.5)
    bullets(c, 654, 258, [
        "카본 모노코크 그립 · 블랭크 복원력 향상",
        "감도·캐스팅 정확도 향상",
        "입질 전달·에기 액션·저킹 복원이 한 단계 ↑",
        "새 제품이라면 XR이 더 안정적",
    ], 14.5, 464, line_h=1.42, gap=8)
    c.text(654, 416, "구형 대비 블랭크·가이드·카본 구조 업그레이드", 12.5, MUTED, anchor="la", max_w=470)
    # 등급 흐름
    c.rect(60, 466, 1140, 514, fill=CARD, outline=LINE_WHITE, radius=8)
    c.text(80, 479, "등급", 13, GOLD, bold=True, anchor="la")
    c.text(128, 478, "구:  XTUNE > CI4+ > BB", 14.5, MUTED, anchor="la")
    c.arrow_right(418, 452, 488, GOLD_DIM, 1.4)
    c.text(468, 478, "현:  리미티드 > XTUNE > XR > BB", 14.5, INK, bold=True, anchor="la")
    c.text(1118, 479, "CI4+의 위치 ≈ 지금의 XR", 12.5, GOLD_BRIGHT, anchor="ra")
    # 별점 카드 3개
    cards = [
        ("CI4+ 흰색 초리 (후기형)", 5, "중고라면 추천 · 후기형"),
        ("CI4+ 검은 초리 (초기형)", 4, "중고라면 준추천"),
        ("세피아 XR 86ML", 5, "예산이 된다면 가장 추천"),
    ]
    for i, (name, score, note) in enumerate(cards):
        x0 = 60 + i * 366
        x1 = x0 + 348
        c.card(x0, 528, x1, 620, fill=CARD_2, outline=LINE_GOLD if i == 2 else LINE_WHITE)
        c.text(x0 + 18, 540, name, 14.5, INK, bold=True, anchor="la", max_w=312)
        c.stars(x0 + 18, 566, score, 19)
        c.text(x0 + 18, 594, note, 12.5, MUTED, anchor="la", max_w=312)
    return c


# ---------------------------------------------------------------------------
# 04. 두족류 수온과 물때
# ---------------------------------------------------------------------------
def d_water_temp_tide() -> Canvas:
    c = Canvas()
    c.frame(
        "SEA · 어종별 노트",
        "두족류 수온과 물때 — 어종별로 한눈에",
        "수온은 활동성을, 물때는 먹이활동 시간을 결정한다",
    )
    y1 = c.table(
        60, 162, 1140, [230, 270, 290, 290],
        ["어종", "활성 수온", "최적 수온", "좋은 물때"],
        [
            ["무늬오징어", "18~28℃", "22~25℃", "3~8물"],
            ["갑오징어", "10~24℃", "15~20℃", "2~7물"],
            ["주꾸미", "8~20℃", "11~16℃", "4~9물"],
            ["돌문어", "14~26℃", "18~22℃", "3~8물"],
            ["피문어", "4~16℃", "7~12℃", "4~10물"],
        ],
        row_h=56, head_h=44, size=18, head_size=15.5, highlight=(2,), first_bold=True,
    )
    top = y1 + 18
    c.card(60, top, 594, 620, accent="top")
    c.text(84, top + 14, "원칙", 13, GOLD, bold=True, anchor="la", tracking=0.6)
    c.text(84, top + 36, "수온 = 활동성 · 물때 = 먹이활동", 20, INK, bold=True, anchor="la", max_w=490)
    c.text_block(84, top + 68, "물때가 좋아도 적정 수온을 벗어나면 활성도가 낮아져 입질이 줄어든다.", 14, BODY, 486)
    c.card(606, top, 1140, 620, accent="top")
    c.text(630, top + 14, "지역 포인트", 13, GOLD, bold=True, anchor="la", tracking=0.6)
    bullets(c, 630, top + 38, [
        "동해 피문어: 물때보다 저층 수온·냉수대 형성이 조과를 좌우",
        "인천 산란갑오징어: 조류가 빠르면 봉돌로 바닥 유지가 핵심",
        "무늬오징어: 20℃ 이상 + 3~8물 + 맑은 물색",
    ], 13.5, 490, line_h=1.4, gap=7, indent=16, dot_size=4.5)
    return c


# ---------------------------------------------------------------------------
# 05. 갑오징어 연질대
# ---------------------------------------------------------------------------
def d_cuttlefish_soft_rod() -> Canvas:
    c = Canvas()
    c.frame(
        "GEAR · 갑오징어 로드",
        "갑오징어 연질대 — 액션별 추천도와 길이",
        "바닥을 끌며 입질을 잡는 갑오징어 낚시 · 대부분 L~ML 액션을 쓴다",
    )
    # 왼쪽: 액션별 추천도 (별점 직접 렌더)
    c.section_label(60, 162, "액션별 추천도", "ACTION")
    x0, x1 = 60, 664
    y0, head_h, row_h = 194, 42, 52
    rows = [
        ("UL", 2, "너무 부드러워 무거운 에기 사용 시 불리"),
        ("L", 5, "최고의 감도 · 얕은 수심 추천"),
        ("ML", 5, "가장 범용적 · 인천권 추천"),
        ("M", 4, "깊은 수심 · 조류 빠른 곳"),
        ("MH", 2, "문어 겸용 정도"),
    ]
    y1 = y0 + head_h + row_h * len(rows)
    c.rect(x0, y0, x1, y1, fill=CARD, outline=LINE_GOLD, radius=10)
    c.rect(x0 + 1, y0 + 1, x1 - 1, y0 + head_h, fill=CARD_2, outline=None, radius=9)
    c.d.rectangle([(x0 + 1) * 2, (y0 + head_h - 10) * 2, (x1 - 1) * 2, (y0 + head_h) * 2], fill=rgba(CARD_2))
    c.line(x0 + 1, y0 + head_h, x1 - 1, y0 + head_h, LINE_GOLD)
    c.text(x0 + 22, y0 + 11, "액션", 15, GOLD, bold=True, anchor="la")
    c.text(x0 + 110, y0 + 11, "추천도", 15, GOLD, bold=True, anchor="la")
    c.text(x0 + 290, y0 + 11, "특징", 15, GOLD, bold=True, anchor="la")
    for i, (act, score, feat) in enumerate(rows):
        ry = y0 + head_h + i * row_h
        if i:
            c.line(x0 + 14, ry, x1 - 14, ry, LINE_SOFT)
        c.text(x0 + 22, ry + (row_h - 24) / 2, act, 18, INK, bold=True, anchor="la")
        c.stars(x0 + 110, ry + (row_h - 24) / 2 - 1, score, 20)
        c.text(x0 + 290, ry + (row_h - 20) / 2, feat, 15.5, BODY, anchor="la", max_w=x1 - x0 - 310)
    # 오른쪽: 추천 사양 카드
    c.card(684, 162, 1140, 506, accent="top")
    c.text(708, 178, "인천 산란갑오징어 추천 사양", 18.5, INK, bold=True, anchor="la", max_w=410)
    specs = [
        ("길이", "8.0~8.3ft"),
        ("액션", "ML"),
        ("에기", "3~3.5호"),
        ("봉돌", "10~25호 대응"),
        ("합사", "PE 0.6~0.8호"),
        ("쇼크리더", "2~2.5호"),
    ]
    sy = 224
    for label, value in specs:
        c.line(708, sy - 6, 1116, sy - 6, LINE_SOFT)
        c.text(708, sy + 2, label, 14.5, MUTED, anchor="la")
        c.text(1116, sy + 1, value, 16, GOLD_BRIGHT, bold=True, anchor="ra")
        sy += 42
    c.text_block(708, 472, "초리는 부드럽고 허리는 탄탄하게 · 무게는 100g 전후가 유리", 12.5, MUTED, 410, line_h=1.35)
    # 하단: 길이 추천 3칸
    c.rect(60, 522, 1140, 620, fill=CARD, outline=LINE_WHITE, radius=10)
    c.text(78, 534, "길이 추천", 13, GOLD, bold=True, anchor="la")
    length_items = [
        ("7.6~7.9ft", "선상 캐스팅에 최적"),
        ("8.0~8.3ft", "가장 범용 · 인천권은 7.8~8.3ft"),
        ("8.6ft 이상", "방파제 캐스팅에 유리"),
    ]
    for i, (length, note) in enumerate(length_items):
        lx = 78 + i * 356
        if i:
            c.line(lx - 22, 534, lx - 22, 606, LINE_SOFT)
        c.text(lx, 554, length, 19, GOLD_BRIGHT, bold=True, anchor="la")
        c.text(lx, 584, note, 13, BODY, anchor="la", max_w=330)
    return c


# ---------------------------------------------------------------------------
# 06. 강릉 무늬오징어 짬낚시
# ---------------------------------------------------------------------------
def d_squid_short_trip() -> Canvas:
    c = Canvas()
    c.frame(
        "TRIP · 강릉 무늬오징어",
        "밤 9시 30분, 짧은 에깅 — 그리고 철수",
        "다음 날 문어배 예약 · 내만권 홈통을 노렸지만 잘피가 발목을 잡았다",
    )
    steps = [
        ("01", "21:30 포인트 도착", "시간이 늦어 오래 할 생각 없이 갯바위 자리를 잡았다."),
        ("02", "내만권 홈통 공략", "난바다보다 조용히 먹잇감이 모일 만한 홈통을 노렸다."),
        ("03", "바닥에 깔린 잘피", "에기를 조금만 내려도 계속 걸려 정상적인 액션·운용이 어려웠다."),
        ("04", "반응 없음 → 철수", "몇 번 더 탐색했지만 입질 없음. 다음 날 문어 출조를 위해 철수."),
    ]
    w = (1080 - 3 * 30) / 4
    for i, (no, title, body) in enumerate(steps):
        x0 = 60 + i * (w + 30)
        x1 = x0 + w
        c.card(x0, 170, x1, 382, accent="top" if i in (0, 3) else None)
        c.text(x0 + 20, 188, no, 24, GOLD, bold=True, anchor="la", tracking=0.6)
        c.text(x0 + 20, 232, title, 17, INK, bold=True, anchor="la", max_w=w - 36)
        c.text_block(x0 + 20, 268, body, 14, BODY, w - 38, line_h=1.5)
        if i < 3:
            c.arrow_right(x1 + 5, x1 + 24, 276, GOLD_DIM, 1.5)
    # 하단 두 카드
    c.card(60, 398, 594, 620)
    c.text(84, 414, "이번 짬낚에서 배운 것", 17.5, GOLD_BRIGHT, bold=True, anchor="la")
    bullets(c, 84, 454, [
        "짧은 시간일수록 조류 흐름이 좋은 곳을 먼저 찾는다",
        "홈통 하나만 믿고 오래 지키지 않는다",
        "잘피가 많은 날은 에기 운용 자체가 어렵다",
        "짧게 던져보고 포인트 상황을 확인하는 것도 경험",
    ], 14.5, 490, line_h=1.4, gap=9)
    c.card(606, 398, 1140, 620)
    c.text(630, 414, "다음에는 이렇게", 17.5, GOLD_BRIGHT, bold=True, anchor="la")
    bullets(c, 630, 454, [
        "조류가 살아있는 포인트에 집중 캐스팅",
        "시간이 없으면 포인트를 오래 보지 않는다",
        "다음 날 문어 출조라는 본게임에 집중",
    ], 14.5, 490, line_h=1.4, gap=10)
    c.pill(630, 566, "본게임은 다음 날 문어 출조", 13, GOLD_BRIGHT, (216, 185, 121, 26), outline=LINE_GOLD)
    return c


# ---------------------------------------------------------------------------
# 07. 인천 산란 갑오징어 드랙 세팅
# ---------------------------------------------------------------------------
def d_cuttlefish_drag_setting() -> Canvas:
    c = Canvas()
    c.frame(
        "TACKLE · 드랙 세팅",
        "인천 산란 갑오징어 드랙 — 무늬보다 20~40% 강하게",
        "산란 갑오징어는 바닥에 붙어 버티는 힘이 강해 훅셋이 가장 중요하다",
    )
    # 왼쪽: 산란 갑오징어
    c.card(60, 162, 594, 432, accent="top")
    c.text(84, 180, "산란 갑오징어", 21, INK, bold=True, anchor="la")
    c.pill(498, 180, "강하게", 12.5)
    rows = [("PE 0.8호 기준", "1.2~1.5kg"), ("PE 1.0호 기준", "1.5~2kg")]
    ry = 232
    for label, value in rows:
        c.line(84, ry - 10, 570, ry - 10, LINE_SOFT)
        c.text(84, ry + 2, label, 14.5, MUTED, anchor="la")
        c.text(570, ry - 6, value, 29, GOLD_BRIGHT, bold=True, anchor="ra")
        ry += 58
    c.line(84, ry - 10, 570, ry - 10, LINE_SOFT)
    c.text_block(84, ry + 4, "손으로 당겨 꽤 힘을 줘야 천천히 풀리는 정도 · 거의 잠근 상태에서 약간만 푼 1.5kg 전후", 13.5, BODY, 486, line_h=1.42)
    # 오른쪽: 무늬오징어
    c.card(606, 162, 1140, 432, accent="top")
    c.text(630, 180, "무늬오징어", 21, INK, bold=True, anchor="la")
    c.pill(1044, 180, "약하게", 12.5, MUTED, (255, 255, 255, 18), outline=LINE_WHITE)
    rows = [("PE 0.6~0.8호 기준", "0.8~1.2kg"), ("PE 1.0호 기준", "1.0~1.3kg")]
    ry = 232
    for label, value in rows:
        c.line(630, ry - 10, 1116, ry - 10, LINE_SOFT)
        c.text(630, ry + 2, label, 14.5, MUTED, anchor="la")
        c.text(1116, ry - 6, value, 29, GOLD_BRIGHT, bold=True, anchor="ra")
        ry += 58
    c.line(630, ry - 10, 1116, ry - 10, LINE_SOFT)
    c.text_block(630, ry + 4, "부드럽게 지직거리며 풀리는 정도 · 살이 연해 드랙이 강하면 촉수가 찢어질 수 있다", 13.5, BODY, 486, line_h=1.42)
    # 하단 비교표
    c.table(
        60, 448, 1140, [220, 430, 430],
        ["구분", "산란 갑오징어", "무늬오징어"],
        [
            ["드랙 강도", "강하게", "약하게"],
            ["훅셋", "매우 강하게", "중간~강하게"],
            ["파이팅", "끌어내기 위주", "드랙 활용"],
            ["랜딩", "빠르게", "천천히"],
        ],
        row_h=32, head_h=34, size=14.5, head_size=13.5, highlight=(1,), first_bold=True,
    )
    return c


# ---------------------------------------------------------------------------
# 08. 인천 산란 갑오징어 10가지 비밀
# ---------------------------------------------------------------------------
def d_spawning_cuttlefish_10_secrets() -> Canvas:
    c = Canvas()
    c.frame(
        "TACKLE · 인천 산란 갑오징어",
        "나만 잡는 인천 산란 갑오징어 — 현장 우선순위",
        "많은 사람이 에기 색에 집중하지만, 실제 조과는 바닥과 지형에서 갈린다",
    )
    # 왼쪽: 우선순위
    c.card(60, 162, 640, 502)
    c.text(84, 176, "인천 선상에서 조과를 좌우하는 순서", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    prio = [
        ("1", "바닥층 유지", "봉돌이 바닥에 닿는 느낌을 항상 확인", 1.0),
        ("2", "조류 속도와 방향", "빠른 본류보다 느려지는 경계·와류·수중 턱", 0.84),
        ("3", "구조물", "잘피·해초·패각·폐어구 주변을 노린다", 0.66),
        ("4", "스테이 시간", "저킹 2~3회 후 5~10초 정지, 다시 천천히", 0.48),
        ("5", "에기 색상", "물색에 맞추면 반응이 좋아질 수 있다", 0.3),
    ]
    py = 214
    for no, name, desc, ratio in prio:
        c.ellipse(84, py + 2, 112, py + 30, fill=(216, 185, 121, 26), outline=GOLD, width=1.2)
        c.text(98, py + 4, no, 15.5, GOLD_BRIGHT, bold=True, anchor="ma")
        c.text(126, py - 1, name, 16, INK, bold=True, anchor="la")
        c.text(126, py + 23, desc, 12.5, MUTED, anchor="la", max_w=490)
        c.rect(126, py + 44, 610, py + 48, fill=(255, 255, 255, 14), radius=2)
        c.rect(126, py + 44, 126 + 484 * ratio, py + 48, fill=rgba(GOLD), radius=2)
        py += 57
    # 오른쪽: 핵심 수치 4타일
    c.card(656, 162, 1140, 502)
    c.text(680, 176, "핵심 수치", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    tiles = [
        ("5~10초", "스테이 정지"),
        ("20~50cm", "액션 높이"),
        ("12~18℃", "인천 산란 수온"),
        ("30~60°", "좌우 탐색 각도"),
    ]
    tw, th = 216, 126
    for i, (value, label) in enumerate(tiles):
        r, col = divmod(i, 2)
        tx = 680 + col * (tw + 16)
        ty = 218 + r * (th + 16)
        c.rect(tx, ty, tx + tw, ty + th, fill=CARD_2, outline=LINE_WHITE, radius=10)
        size = c.fit_size(value, 27, tw - 24, 18, bold=True)
        c.text(tx + tw / 2, ty + 26, value, size, GOLD_BRIGHT, bold=True, anchor="ma")
        c.text(tx + tw / 2, ty + 74, label, 13.5, MUTED, anchor="ma")
    # 하단: 물색별 에기 색
    c.card(60, 518, 1140, 622, fill=CARD, outline=LINE_GOLD)
    c.text(84, 530, "물색에 따른 에기 색", 15.5, GOLD_BRIGHT, bold=True, anchor="la")
    colors = [("맑은 물", "내추럴 계열"), ("약간 탁함", "핑크 · 오렌지"), ("매우 탁함", "야광 · 글로우")]
    for i, (cond, pick) in enumerate(colors):
        cx = 84 + i * 250
        c.rect(cx, 558, cx + 232, 610, fill=CARD_2, outline=LINE_WHITE, radius=8)
        c.text(cx + 14, 566, cond, 12.5, MUTED, anchor="la")
        c.text(cx + 14, 584, pick, 15.5, INK, bold=True, anchor="la")
    c.text(96 + 3 * 250, 571, "색상보다", 13, MUTED, anchor="la")
    c.text(96 + 3 * 250, 590, "바닥층 유지가 먼저", 15, GOLD_BRIGHT, bold=True, anchor="la", max_w=210)
    return c


# ---------------------------------------------------------------------------
# 09. 스풀 염분 제거
# ---------------------------------------------------------------------------
def d_reel_spool_salt_removal() -> Canvas:
    c = Canvas()
    c.frame(
        "TACKLE · 장비 관리",
        "낚시 후 스풀 염분 제거 — 순서가 릴 수명을 가른다",
        "겉만 헹구면 스풀과 합사 사이 염분이 남는다 · 매 출조 후 담수 세척",
    )
    steps = [
        ("1", "드랙을 잠근다", "세척 전 드랙을 잠가 와셔 안으로 물이 덜 들어가게 한다"),
        ("2", "약한 수압 담수", "샤워기 정도로 30초~1분 헹구기 · 강한 물줄기는 역효과"),
        ("3", "스풀까지 적신다", "스풀 표면만이 아니라 합사까지 충분히 물에 적시기"),
        ("4", "라인 20~30m 풀기", "풀었다가 다시 감아 스풀 안쪽 염분을 빼낸다"),
        ("5", "그늘 자연건조", "통풍이 잘되는 그늘에서 말린 뒤 드랙을 풀어 보관"),
    ]
    w = (1080 - 4 * 14) / 5
    for i, (no, title, desc) in enumerate(steps):
        x0 = 60 + i * (w + 14)
        x1 = x0 + w
        c.card(x0, 166, x1, 372, accent="top" if i == 0 else None)
        c.ellipse(x0 + 18, 184, x0 + 50, 216, fill=(216, 185, 121, 28), outline=GOLD, width=1.2)
        c.text(x0 + 34, 190, no, 16, GOLD_BRIGHT, bold=True, anchor="ma")
        ty = c.text_block(x0 + 16, 230, title, 16, INK, w - 30, line_h=1.3, bold=True)
        c.text_block(x0 + 16, ty + 8, desc, 13, BODY, w - 30, line_h=1.5)
    # 왼쪽: 하지 말 것
    c.card(60, 390, 500, 622, accent="left")
    c.text(84, 404, "하지 말아야 할 관리법", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    bad = ["고압세척기 사용", "뜨거운 물 사용", "WD-40을 릴 내부에 분사", "젖은 상태로 릴 케이스 보관", "드랙을 꽉 조인 상태로 장기 보관"]
    by = 442
    for item in bad:
        c.text(86, by, "×", 15, "#d98f7a", bold=True, anchor="la")
        c.text(110, by, item, 14, BODY, anchor="la", max_w=360)
        by += 33
    # 오른쪽: 관리 주기
    c.card(516, 390, 1140, 622)
    c.text(540, 404, "릴 관리 주기", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    cycles = [
        ("담수 세척", "매 출조 후"),
        ("스풀 분리 세척", "5~10회 출조마다"),
        ("베어링 점검", "1년에 1~2회"),
        ("오일·그리스 관리", "6개월~1년"),
        ("합사 교체", "사용 빈도에 따라 1~2년"),
    ]
    cy = 440
    for label, period in cycles:
        c.line(540, cy - 5, 1116, cy - 5, LINE_SOFT)
        c.text(540, cy + 2, label, 14.5, INK, anchor="la")
        c.text(1116, cy + 2, period, 14.5, GOLD_BRIGHT, bold=True, anchor="ra")
        cy += 33
    return c


# ---------------------------------------------------------------------------
# 10. 알리산 문어대 리뷰
# ---------------------------------------------------------------------------
def d_ali_octopus_rod() -> Canvas:
    c = Canvas()
    c.frame(
        "GEAR · 알리산 문어대",
        "3만 원대 알리산 문어대 — 자꾸 손이 가는 이유",
        "주문진 출조에서 직접 써본 사용기 · 예민한데 파워도 있다",
    )
    stats = [
        ("구매가", "약 3만 원", "알리 행사 때 구매 · 큰 기대 없이 시작"),
        ("주문진 출조", "5마리", "모두 1kg 미만 · 이 로드로 올린 조과"),
        ("손끝에 전해진 느낌", "2kg급 묵직함", "1kg 미만 문어가 2kg처럼 묵직하게"),
    ]
    for i, (label, value, note) in enumerate(stats):
        x0 = 60 + i * 366
        x1 = x0 + 348
        c.card(x0, 162, x1, 372, accent="top" if i == 2 else None)
        c.text(x0 + 20, 178, label, 13, GOLD, bold=True, anchor="la", tracking=0.4)
        size = c.fit_size(value, 36, 308, 24, bold=True)
        c.text(x0 + 20, 216, value, size, GOLD_BRIGHT if i == 2 else INK, bold=True, anchor="la", max_w=308)
        c.text_block(x0 + 20, 280, note, 13.5, MUTED, 308, line_h=1.5)
    # 왼쪽: 마음에 든 점
    c.card(60, 390, 594, 622)
    c.text(84, 404, "마음에 든 점", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    bullets(c, 84, 442, [
        "1kg 미만 문어가 2kg처럼 묵직하게 전해진 손맛",
        "바닥 찍는 느낌·지형 변화·미세한 변화가 읽히는 예민함",
        "문어가 바닥에 붙어 버티는 느낌이 선명",
        "다른 대를 놔두고 자꾸 손이 가는 로드",
    ], 14, 490, line_h=1.4, gap=8)
    # 오른쪽: 다음 목표
    c.card(606, 390, 1140, 622, accent="left")
    c.text(630, 404, "다음 목표", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(630, 434, "같은 계열 XH 파워로드", 19, INK, bold=True, anchor="la")
    c.text_block(630, 468, "지난 출조에서는 H 파워대로 아쉬웠던 제압력 — 한 단계 더 강한 모델을 찾는 중", 13.5, BODY, 486, line_h=1.45)
    c.text_block(630, 526, "알리 행사 할인 코드가 제대로 적용되지 않아 내일 다시 확인 · 지금 쓰는 로드가 있으니 서두르지 않는다", 13, MUTED, 486, line_h=1.45)
    c.pill(630, 586, "직접 써보고 판단", 12.5, GOLD_BRIGHT, (216, 185, 121, 26), outline=LINE_GOLD)
    return c


# ---------------------------------------------------------------------------
# 11. 강릉 피문어 조행기 번외편
# ---------------------------------------------------------------------------
def d_octopus_trip_extra() -> Canvas:
    c = Canvas()
    c.frame(
        "TRIP · 강릉 피문어 번외편",
        "배 위에서 만난 인연 — 그날의 기록",
        "피문어 조행기 번외편 · 옆자리 조사님과 나눈 이야기",
    )
    stats = [
        ("내가 잡은 대문어", "3.5kg", "휴가 버킷리스트 '피문어 잡기' 달성"),
        ("옆 조사님 피문어", "3kg대 × 3마리", "연달아 두 마리 포함, 총 3마리"),
        ("조사님이 보여준 무늬오징어", "3.5kg · 1.7kg", "한두 달 전 기록 · 3.5kg은 3.5kg"),
    ]
    for i, (label, value, note) in enumerate(stats):
        x0 = 60 + i * 366
        x1 = x0 + 348
        c.card(x0, 162, x1, 350, accent="top" if i == 0 else None)
        c.text(x0 + 20, 178, label, 13, GOLD, bold=True, anchor="la", max_w=308)
        size = c.fit_size(value, 34, 308, 22, bold=True)
        c.text(x0 + 20, 220, value, size, INK if i else GOLD_BRIGHT, bold=True, anchor="la", max_w=308)
        c.text_block(x0 + 20, 276, note, 13.5, MUTED, 308, line_h=1.5)
    # 왼쪽: 버킷리스트
    c.card(60, 368, 594, 622)
    c.text(84, 382, "이번 휴가 버킷리스트", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    bucket = [("피문어 잡기", True), ("무늬오징어 잡기", False), ("스노클링하며 성게 잡아 애들과 먹기", False)]
    by = 426
    for text_, done in bucket:
        if done:
            c.ellipse(84, by, 108, by + 24, fill=rgba(GOLD))
            c.text(96, by + 1, "✓", 14, "#0b0e15", bold=True, anchor="ma")
        else:
            c.ellipse(84, by, 108, by + 24, outline=GOLD_DIM, width=1.4)
        c.text(122, by + 1, text_, 15, INK if done else BODY, bold=done, anchor="la", max_w=440)
        if done:
            c.text(560, by + 2, "달성", 12.5, GOLD, anchor="ra")
        by += 46
    c.text_block(84, 566, "피문어를 잡고, 이제 무늬오징어만 잡으면 목표를 거의 다 채운다", 13, MUTED, 480, line_h=1.4)
    # 오른쪽: 배 위 이야기
    c.card(606, 368, 1140, 622)
    c.text(630, 382, "그날 배 위에서", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    bullets(c, 630, 422, [
        "주문진에서 오신 조사님 — “이제 무늬만 잡으면 되겠네요”",
        "울진까지 올라온 갑오징어 이야기",
        "연락처는 묻지 않았지만, 또 바다에서 만날 인연",
    ], 14, 490, line_h=1.4, gap=10)
    return c


# ---------------------------------------------------------------------------
# 12. 강릉 무늬오징어 태풍 후 조행기
# ---------------------------------------------------------------------------
def d_squid_after_typhoon() -> Canvas:
    c = Canvas()
    c.frame(
        "TRIP · 강릉 무늬오징어",
        "태풍 후 호조황을 기대했지만 — 조건은 계속 바뀌었다",
        "수온은 나쁘지 않았는데 입질이 없었다 · 물색과 조류, 시간대가 함께 움직였다",
    )
    conds = [
        ("수온", "나쁘지 않음", "크게 문제될 만한 수준은 아니었고, 며칠 전까지 조과 소식도 있었다"),
        ("물색", "흐림 → 맑음", "처음에는 상당히 흐렸지만, 이틀 동안 눈에 띄게 맑아졌다"),
        ("조류", "물이 많이 감", "마지막 짬낚 때 조류가 강해져 에기 컨트롤과 위치가 달라졌다"),
    ]
    for i, (label, value, note) in enumerate(conds):
        x0 = 60 + i * 366
        x1 = x0 + 348
        c.card(x0, 166, x1, 394)
        c.text(x0 + 20, 182, label, 13.5, GOLD, bold=True, anchor="la", tracking=0.6)
        size = c.fit_size(value, 29, 308, 20, bold=True)
        c.text(x0 + 20, 218, value, size, INK, bold=True, anchor="la", max_w=308)
        c.text_block(x0 + 20, 272, note, 14, BODY, 308, line_h=1.5)
    # 하단 왼쪽: 결과
    c.card(60, 410, 594, 622, accent="left")
    c.text(84, 424, "결과", 13.5, GOLD, bold=True, anchor="la", tracking=0.6)
    c.text(84, 452, "반응 없음", 27, INK, bold=True, anchor="la")
    c.text_block(84, 498, "수온·물색·조류가 계속 변해 원인 하나를 꼽기 어려웠고, 제대로 된 야간 피딩 시간을 갖지 못했다.", 13.5, BODY, 486, line_h=1.45)
    c.text_block(84, 566, "“태풍 후 = 호조황”이라는 단순한 판단이었다", 13.5, GOLD_BRIGHT, 486, line_h=1.4, bold=True)
    # 하단 오른쪽: 다음 출조 체크
    c.card(606, 410, 1140, 622, accent="left")
    c.text(630, 424, "다음 출조 체크리스트", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    c.chip_grid(630, 460, 1116, ["수온", "물색", "조류", "시간대", "바람", "파도"], cols=3, gap_x=10, gap_y=10, h=38, size=14.5, fill=CARD_2, outline=LINE_WHITE, color=INK, dot=GOLD)
    c.text_block(630, 562, "한 가지 조건이 아니라 여러 조건이 동시에 움직인다는 것을 다시 느낀 출조", 13, MUTED, 486, line_h=1.42)
    return c


# ---------------------------------------------------------------------------
# 13. 강릉 피문어 출조 준비
# ---------------------------------------------------------------------------
def d_octopus_trip_prep() -> Canvas:
    c = Canvas()
    c.frame(
        "TACKLE · 출조 준비",
        "강릉 피문어 출조 준비 — 이번엔 이렇게 챙긴다",
        "오전 피문어 · 오후 무늬오징어 캐스팅 · 직접 써보고 필요한 것만",
    )
    # 카드 1: 낚싯대
    c.card(60, 162, 592, 326, accent="top")
    c.text(84, 176, "낚싯대 · 2대", 13, GOLD, bold=True, anchor="la", tracking=0.4)
    c.text(84, 200, "시마노 타코마스터 BB + 알리 XH 파워로드", 19, INK, bold=True, anchor="la", max_w=488)
    bullets(c, 84, 242, [
        "지난 주문진 출조 H 파워대 5마리 → 파워 부족으로 이번엔 제외",
        "바닥에서 문어를 확실히 떼어내는 힘을 위해 XH 준비",
    ], 13.5, 490, line_h=1.4, gap=6, indent=16, dot_size=4.5)
    # 카드 2: 베이트릴·합사
    c.card(608, 162, 1140, 326, accent="top")
    c.text(632, 176, "베이트릴 · 합사", 13, GOLD, bold=True, anchor="la", tracking=0.4)
    c.text(632, 200, "베이트릴 2대 · 합사 3호 새로 감기", 19, INK, bold=True, anchor="la", max_w=488)
    bullets(c, 632, 242, [
        "문어 낚시는 채비 손실이 있어 저렴한 합사로 새로 감는다",
        "특별히 비싼 합사를 쓸 이유가 없다고 판단",
    ], 13.5, 490, line_h=1.4, gap=6, indent=16, dot_size=4.5)
    # 카드 3: 봉돌
    c.card(60, 340, 592, 502)
    c.text(84, 354, "봉돌 — 50호 기본 + 상황별 교체", 13, GOLD, bold=True, anchor="la", tracking=0.4)
    for i, (weight, count) in enumerate([("40호", "약 10개"), ("50호", "약 15개"), ("60호", "약 10개")]):
        bx = 84 + i * 164
        c.rect(bx, 382, bx + 152, 448, fill=CARD_2, outline=LINE_GOLD if weight == "50호" else LINE_WHITE, radius=8)
        c.text(bx + 76, 390, weight, 24, GOLD_BRIGHT if weight == "50호" else INK, bold=True, anchor="ma")
        c.text(bx + 76, 424, count, 13.5, BODY, anchor="ma")
    c.text(84, 462, "물이 가는 정도·배의 흐름에 따라 40~60호 중에서 고른다", 13, MUTED, anchor="la", max_w=490)
    # 카드 4: 채비
    c.card(608, 340, 1140, 502)
    c.text(632, 354, "채비 — 기성품으로", 13, GOLD, bold=True, anchor="la", tracking=0.4)
    c.text(632, 380, "거꾸로 무당채비", 19, INK, bold=True, anchor="la")
    c.text(948, 374, "약 15개", 28, GOLD_BRIGHT, bold=True, anchor="ra")
    c.text_block(632, 420, "자작 채비·스커트 대신 주변 조과로 검증된 기성품을 골랐다", 13.5, MUTED, 488, line_h=1.4)
    # 하단: 하루 계획
    c.rect(60, 518, 1140, 622, fill=CARD, outline=LINE_GOLD, radius=10)
    c.text(84, 530, "하루 계획", 13, GOLD, bold=True, anchor="la")
    c.text(84, 560, "오전", 13, MUTED, anchor="la")
    c.text(124, 552, "강릉 피문어 (문어배)", 18, INK, bold=True, anchor="la")
    c.arrow_right(452, 512, 578, GOLD, 1.8)
    c.text(548, 560, "오후", 13, MUTED, anchor="la")
    c.text(588, 552, "무늬오징어 캐스팅", 18, INK, bold=True, anchor="la")
    c.pill(930, 556, "원래 약속은 무늬오징어", 12.5, GOLD_BRIGHT, (216, 185, 121, 26), outline=LINE_GOLD)
    return c


# ---------------------------------------------------------------------------
# 14. 강릉 피문어 태풍 뒤 봉돌
# ---------------------------------------------------------------------------
def d_octopus_after_typhoon() -> Canvas:
    c = Canvas()
    c.frame(
        "TACKLE · 태풍 뒤 봉돌",
        "태풍 뒤 강릉 피문어 — 40·50·60·80호를 준비한 이유",
        "봉돌을 하나의 장비가 아니라 상황에 대응하는 카드로 생각한다",
    )
    c.text(60, 160, "물이 약할 때", 13, MUTED, anchor="la")
    c.arrow_right(150, 470, 170, GOLD_DIM, 1.4)
    c.text(480, 160, "물이 강할 때", 13, MUTED, anchor="la")
    c.pill(1024, 150, "70호는 제외", 12.5, GOLD_BRIGHT, (216, 185, 121, 24), outline=LINE_GOLD)
    ladder = [
        ("40호", "가벼움", "물이 약할 때 바닥을 세밀하게 탐색", 150),
        ("50호", "기본", "무난하게 바닥을 잡는 기본 무게", 176),
        ("60호", "조금 무겁게", "물이 흐르기 시작하면 단계적으로", 202),
        ("80호", "강한 조류", "강한 흐름에서 바닥을 놓치지 않게", 228),
    ]
    w = (1080 - 3 * 16) / 4
    bottom = 394
    for i, (weight, tag, note, height) in enumerate(ladder):
        x0 = 60 + i * (w + 16)
        x1 = x0 + w
        y0 = bottom - height
        c.card(x0, y0, x1, bottom, accent="top" if i == 3 else None,
               outline=LINE_GOLD_STRONG if i == 3 else LINE_GOLD)
        c.text(x0 + 20, y0 + 18, weight, 31, GOLD_BRIGHT if i == 3 else INK, bold=True, anchor="la")
        c.text(x0 + w - 18, y0 + 26, tag, 12.5, GOLD, anchor="ra")
        c.text_block(x0 + 20, y0 + 66, note, 13.5, BODY, w - 36, line_h=1.42)
    # 주의 카드 2개
    c.card(60, 410, 592, 494, fill=CARD, outline=LINE_WHITE)
    c.text(84, 422, "물은 안 가는데 80호라면", 14.5, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(84, 450, "바닥 찍기는 쉬워도 채비 움직임이 둔해질 수 있다", 14, BODY, anchor="la", max_w=490)
    c.card(608, 410, 1140, 494, fill=CARD, outline=LINE_WHITE)
    c.text(632, 422, "물은 강한데 40호라면", 14.5, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(632, 450, "바닥을 유지하지 못하고 채비가 떠버릴 수 있다", 14, BODY, anchor="la", max_w=490)
    # 하단 출조 정보
    c.rect(60, 510, 1140, 622, fill=CARD, outline=LINE_GOLD, radius=10)
    c.text(84, 522, "이번 출조", 13, GOLD, bold=True, anchor="la")
    items = [("배", "강릉 도로시호"), ("인원", "인천 영종구 멤버 5명"), ("목표", "현장에서 봉돌 전략 검증")]
    for i, (label, value) in enumerate(items):
        bx = 84 + i * 356
        c.text(bx, 552, label, 12.5, MUTED, anchor="la")
        c.text(bx, 574, value, 17, INK, bold=True, anchor="la", max_w=330)
    return c


# ---------------------------------------------------------------------------
# 15. 강릉 도로시호 피문어 조행기
# ---------------------------------------------------------------------------
def d_dorothy_octopus_trip() -> Canvas:
    c = Canvas()
    c.frame(
        "TRIP · 강릉 도로시호",
        "도로시호 피문어 — 4.5kg, 선내 2등",
        "조류가 약한 날 40·50호 봉돌과 60m권 라인 세팅",
    )
    stats = [
        ("총 중량", "4.5kg", "5kg급을 기대했지만 만족스러운 결과"),
        ("선내 순위", "선내 2등", "배 전체적으로 꽝 없이 조과"),
        ("대략 마릿수", "약 10마리", "정확한 카운팅이 아닌 기억 기준"),
    ]
    for i, (label, value, note) in enumerate(stats):
        x0 = 60 + i * 366
        x1 = x0 + 348
        c.card(x0, 162, x1, 352, accent="top" if i == 0 else None)
        c.text(x0 + 20, 178, label, 13, GOLD, bold=True, anchor="la", tracking=0.4)
        size = c.fit_size(value, 38, 308, 24, bold=True)
        c.text(x0 + 20, 220, value, size, GOLD_BRIGHT if i == 0 else INK, bold=True, anchor="la", max_w=308)
        c.text_block(x0 + 20, 280, note, 13.5, MUTED, 308, line_h=1.5)
    # 왼쪽: 현장 대응
    c.card(60, 368, 594, 622)
    c.text(84, 382, "현장 대응", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    bullets(c, 84, 422, [
        "조류가 거의 가지 않아 40호·50호를 상황에 맞춰 교체",
        "60m권에서 3호 합사는 라인이 많이 나가 4호로 교체",
        "금콩릴 3호 → 딥스풀 4호로 바닥 공략",
        "스쿨링된 문어가 모인 지역을 찾아내 분위기 반전",
    ], 14, 490, line_h=1.4, gap=9)
    # 오른쪽: 다음 출조
    c.card(606, 368, 1140, 622, accent="left")
    c.text(630, 382, "다음 출조 라인 세팅", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(630, 420, "금콩릴", 14.5, MUTED, anchor="la")
    c.text(1020, 412, "1.5~2호", 24, GOLD_BRIGHT, bold=True, anchor="ra")
    c.line(630, 456, 1116, 456, LINE_SOFT)
    c.text(630, 468, "딥스풀", 14.5, MUTED, anchor="la")
    c.text(1020, 460, "3호", 24, GOLD_BRIGHT, bold=True, anchor="ra")
    c.text_block(630, 506, "조류가 강한 날엔 굵은 라인이 더 밀릴 수 있어 현장에서 비교", 13, BODY, 486, line_h=1.4)
    c.pill(630, 570, "도로시호: 배 위치 유지·오토파일럿이 안정적", 12.5, GOLD_BRIGHT, (216, 185, 121, 26), outline=LINE_GOLD)
    return c


# ---------------------------------------------------------------------------
# 16. 윈디·일본해상날씨 위젯
# ---------------------------------------------------------------------------
def d_windy_jma_widget() -> Canvas:
    c = Canvas()
    c.frame(
        "SEA · 바다·날씨",
        "출조 전 날씨 — 윈디와 일본해상날씨를 같이 보는 이유",
        "두 예보를 교차 확인하고, 현장에서 눈으로 한 번 더 확인한다",
    )
    # 왼쪽: 윈디
    c.card(60, 162, 594, 410, accent="top")
    c.text(84, 178, "윈디", 21, INK, bold=True, anchor="la")
    c.text(140, 184, "WINDY", 12, GOLD_DIM, anchor="la", tracking=1.0)
    c.pill(84, 214, "바람 · 강수 중심", 12.5)
    c.pill(244, 214, "GFS · ECMWF 모델 비교", 12.5, BODY, (255, 255, 255, 16), outline=LINE_WHITE)
    c.text_block(84, 258, "바람·파고·강수·기압을 종합적으로 보여주는 날씨 지도. 여러 예보 모델을 골라 비교할 수 있다.", 13.5, BODY, 486, line_h=1.45)
    c.text(84, 336, "이럴 때 본다", 12.5, GOLD, bold=True, anchor="la")
    bullets(c, 84, 358, [
        "출조 며칠 전, 바람 방향과 강수 여부 큰 그림",
        "방파제·선상 낚시처럼 바람 영향을 많이 받는 포인트",
    ], 13.5, 490, line_h=1.35, gap=4, indent=15, dot_size=4.5)
    # 오른쪽: 일본해상날씨
    c.card(606, 162, 1140, 410, accent="top")
    c.text(630, 178, "일본해상날씨", 21, INK, bold=True, anchor="la")
    c.text(768, 184, "JMA", 12, GOLD_DIM, anchor="la", tracking=1.0)
    c.pill(630, 214, "너울 · 파고 특화", 12.5)
    c.pill(790, 214, "국내 예보 사각지대 보완", 12.5, BODY, (255, 255, 255, 16), outline=LINE_WHITE)
    c.text_block(630, 258, "일본 기상청 해상 예보. 남해·동해 갯바위는 국내 바람이 잔잔해도 일본 남쪽 먼바다 저기압·태풍의 너울이 시차를 두고 들어온다.", 13.5, BODY, 486, line_h=1.45)
    c.text(630, 336, "이럴 때 본다", 12.5, GOLD, bold=True, anchor="la")
    bullets(c, 630, 358, [
        "너울에 민감한 포인트, 특히 동해·남해 먼바다 쪽",
        "국내 예보상 파고가 낮은데 찜찜할 때 크로스체크",
    ], 13.5, 490, line_h=1.35, gap=4, indent=15, dot_size=4.5)
    # 하단 흐름 3단계
    steps = [
        ("①", "출조 며칠 전", "윈디로 바람 방향·강수 여부 큰 그림"),
        ("②", "전날 ~ 당일", "일본해상날씨로 너울·파고 정밀 체크"),
        ("③", "현장 도착", "실제 파도를 눈으로 확인 · 위험하면 철수"),
    ]
    w = (1080 - 2 * 30) / 3
    for i, (no, title, desc) in enumerate(steps):
        x0 = 60 + i * (w + 30)
        c.card(x0, 428, x0 + w, 566, fill=CARD, outline=LINE_WHITE)
        c.text(x0 + 18, 442, no, 22, GOLD, bold=True, anchor="la")
        c.text(x0 + 48, 446, title, 16.5, INK, bold=True, anchor="la")
        c.text_block(x0 + 18, 490, desc, 14, BODY, w - 36, line_h=1.45)
        if i < 2:
            c.arrow_right(x0 + w + 5, x0 + w + 25, 500, GOLD_DIM, 1.5)
    c.rect(60, 582, 1140, 622, fill=(216, 185, 121, 20), outline=LINE_GOLD, radius=8)
    c.text(78, 593, "예보는 참고일 뿐", 13.5, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(220, 593, "갯바위는 조금이라도 위험 신호가 보이면 미련 없이 자리를 옮기거나 철수", 14, INK, anchor="la", max_w=900)
    return c


# ---------------------------------------------------------------------------
# 17. 시마노 세피아 CI4+ S806ML 사용기
# ---------------------------------------------------------------------------
def d_sephia_ci4_review() -> Canvas:
    c = Canvas()
    c.frame(
        "GEAR · 무늬오징어 로드",
        "시마노 세피아 CI4+ S806ML — 10년째 손이 가는 이유",
        "8.6ft · ML 원투형 테크니컬 모델 · 삼척 갯바위 600g급 5마리",
    )
    # 왼쪽: 기본 스펙
    c.card(60, 162, 560, 622, accent="top")
    c.text(84, 178, "기본 스펙", 17, GOLD_BRIGHT, bold=True, anchor="la")
    specs = [
        ("길이", "8.6ft (2.59m)"),
        ("마디", "2절 · 접은 길이 132.9cm"),
        ("무게", "91g"),
        ("적합 에기", "1.8~3.8호"),
        ("적합 PE", "0.4~1호"),
        ("성격", "원투형 테크니컬 모델"),
    ]
    sy = 224
    for label, value in specs:
        c.line(84, sy - 8, 536, sy - 8, LINE_SOFT)
        c.text(84, sy + 4, label, 14.5, MUTED, anchor="la")
        size = 17.5 if label != "무게" else 21
        c.text(536, sy + 1, value, size, GOLD_BRIGHT if label == "무게" else INK, bold=True, anchor="ra", max_w=340)
        sy += 54
    c.text_block(84, 558, "출시된 지 오래된 단종 모델 — 구매 전 판매처의 모델명(S806ML)을 꼭 확인", 12.5, MUTED, 450, line_h=1.4)
    # 오른쪽 위: 91g
    c.card(580, 162, 1140, 318, accent="left")
    c.text(604, 176, "하루 종일 샤크리해도 손목이 버틴다", 13.5, GOLD, bold=True, anchor="la", max_w=510)
    c.text(604, 206, "91g", 44, GOLD_BRIGHT, bold=True, anchor="la")
    c.text(730, 226, "가벼운 블랭크 · 집중력", 15.5, INK, bold=True, anchor="la")
    c.text_block(604, 272, "삼척 갯바위에서 한 번 출조에 600g 이상급 무늬오징어 5마리를 연달아 걸어낸 로드", 13.5, BODY, 510, line_h=1.4)
    # 오른쪽 중간: 장점
    c.card(580, 334, 1140, 514, fill=CARD, outline=LINE_WHITE)
    c.text(604, 348, "이런 점이 좋았다", 16.5, GOLD_BRIGHT, bold=True, anchor="la")
    bullets(c, 604, 384, [
        "8.6ft ML 비거리 + 먼 바닥에서도 슬랙저크가 편함",
        "쭈꾸미 수백 마리로 감도를 익히면 무늬 캐스팅이 쉬워진다",
        "1.8호 에기부터 쭈꾸미·갑오징어 선상 캐스팅 겸용",
    ], 13.5, 510, line_h=1.4, gap=6, indent=16, dot_size=4.5)
    # 오른쪽 아래: 아쉬움
    c.card(580, 530, 1140, 622, fill=CARD, outline=LINE_GOLD)
    c.text(604, 541, "솔직한 아쉬움", 13, GOLD, bold=True, anchor="la")
    c.text_block(604, 564, "최신 XR보다 진동 전달력은 조금 아쉬움 · 단종 모델이라 신품 재고가 많지 않다", 13.5, BODY, 510, line_h=1.4)
    return c


DIAGRAMS = [
    # 실사 사진이 없거나 도표가 함께 필요한 글 9편
    ("2026-07-18-bigfin-octopus-12braid-vs-4braid", d_12braid_vs_4braid),
    ("2026-07-20-ekman-transport-guide", d_ekman_transport),
    ("2026-07-28-sephia-ci4-s806ml-vs-xr-comparison", d_sephia_ci4_vs_xr),
    ("2026-08-05-cephalopod-water-temp-and-tide", d_water_temp_tide),
    ("2026-08-05-gangneung-bigfin-squid-short-trip", d_squid_short_trip),
    ("2026-08-05-reel-spool-salt-removal", d_reel_spool_salt_removal),
    ("2026-08-19-gangneung-bigfin-squid-trip-after-typhoon", d_squid_after_typhoon),
    ("2026-09-04-windy-jma-sea-weather-widget", d_windy_jma_widget),
    ("2026-10-06-shimano-sephia-ci4-s806ml-review", d_sephia_ci4_review),
]
# 참고: 아래 글들은 사용자 실사 사진을 도표 대신(또는 우선) 배치하므로 도표 파일을 쓰지 않는다.
#   2026-08-05-cuttlefish-soft-rod-reason, 2026-08-05-incheon-cuttlefish-drag-setting,
#   2026-08-05-incheon-spawning-cuttlefish-10-secrets, 2026-08-10-ali-octopus-rod-review,
#   2026-08-10-gangneung-bigfin-octopus-trip-extra, 2026-08-20-gangneung-bigfin-octopus-trip-prep,
#   2026-08-22-gangneung-bigfin-octopus-after-typhoon, 2026-08-23-gangneung-dorothy-bigfin-octopus-trip,
#   2026-08-28-webfoot-octopus-season-preview-2026, 2026-10-05-spinning-reel-drag-washer-wet-fix
# (아래 함수들은 필요할 때 다시 쓸 수 있도록 남겨 둠)


def main() -> None:
    names = sys.argv[1:]
    for slug, fn in DIAGRAMS:
        if names and not any(n in slug for n in names):
            continue
        out = fn().save(f"{slug}-diagram.png")
        print("saved", out.relative_to(Path(__file__).resolve().parent.parent), out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
