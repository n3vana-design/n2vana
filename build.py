#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""뭐라도 — 바다낚시·해루질 실전 노트 정적 사이트 생성기 (표준 라이브러리만 사용).

사용법
    python3 build.py            # posts/*.md, pages/*.md 를 읽어 docs/ 를 새로 만듭니다.
    python3 build.py --serve    # 빌드 후 http://localhost:8000 에서 미리보기 (Ctrl+C 종료)

새 글 추가
    posts/ 폴더에 YYYY-MM-DD-슬러그.md 파일을 만들고 맨 위에 아래 형식의 머리말을 씁니다.
       ---
       title: "글 제목"
       date: 2026-10-16
       updated: 2026-10-16        (선택)
       summary: "목록과 검색 결과에 나갈 한두 문장 요약"
       categories: [조행기, 어종별 노트]   # 조행기 / 채비·노하우 / 장비 리뷰 / 바다·날씨 / 어종별 노트
       tags: [무늬오징어, 조행기]
       image: "/static/assets/images/....jpg"   # 선택 — og:image·목록 썸네일
       ---

이 사이트는 GitHub Pages 의 프로젝트 주소(https://n3vana-design.github.io/n2vana/) 처럼
하위 경로에 배포될 수 있으므로, 생성되는 모든 내부 링크는 상대 경로여야 합니다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import posixpath
import re
import shutil
import sys
import xml.etree.ElementTree
from pathlib import Path
from urllib.parse import urlencode, urlparse

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
PARTIALS = ROOT / "partials"
STATIC = ROOT / "static"
POSTS_DIR = ROOT / "posts"
PAGES_DIR = ROOT / "pages"
OUT = ROOT / "docs"

DEFAULT_ROBOTS = "index, follow, max-image-preview:large"
NOINDEX_ROBOTS = "noindex, follow"

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]

# ---------------------------------------------------------------------------
# 카테고리 (기존 블로그스팟 라벨 11개를 5개 메뉴로 묶은 것)
#   조행기 ← 조행기
#   채비·노하우 ← 채비·노하우, 장비 관리
#   장비 리뷰 ← 장비 리뷰
#   바다·날씨 ← 바다·날씨, 보트
#   어종별 노트 ← 무늬오징어, 피문어, 갑오징어, 주꾸미, 돌문어
# ---------------------------------------------------------------------------
CATEGORIES = [
    {
        "slug": "trips",
        "name": "조행기",
        "desc": "무늬오징어·피문어·갑오징어 조행기. 직접 다녀온 바다의 조과와 현장 이야기를 담습니다.",
    },
    {
        "slug": "tackle",
        "name": "채비·노하우",
        "desc": "드랙 세팅과 채비, 장비 관리, 현장에서 통한 공략법을 정리합니다.",
    },
    {
        "slug": "gear",
        "name": "장비 리뷰",
        "desc": "로드·릴·합사·에기. 직접 써보고 남기는 장비 이야기.",
    },
    {
        "slug": "sea",
        "name": "바다·날씨",
        "desc": "수온·물때·바람·태풍. 출조 전에 읽는 바다와 날씨.",
    },
    {
        "slug": "species",
        "name": "어종별 노트",
        "desc": "무늬오징어·피문어·갑오징어·주꾸미·돌문어를 어종별로 모아 봅니다.",
    },
]
CAT_BY_NAME = {c["name"]: c for c in CATEGORIES}
CAT_BY_SLUG = {c["slug"]: c for c in CATEGORIES}
CAT_BY_ANY: dict[str, dict] = {}
for _cat in CATEGORIES:
    for _key in (_cat["name"], _cat["slug"]):
        CAT_BY_ANY[_key] = _cat

# 카테고리별 색 (홈 카드 그리드의 고스트 카드·띠에 쓴다) — 다크 에디토리얼용 짙은 심해 톤
CAT_COLORS = {
    "trips": ("#0a1e30", "#143a57"),
    "tackle": ("#0a241f", "#133c33"),
    "gear": ("#251b0c", "#403015"),
    "sea": ("#0d1731", "#1a2b55"),
    "species": ("#29130f", "#45201a"),
}
PORTAL_ORDER = ["trips", "tackle", "gear", "sea", "species"]

# 카테고리 영문 표기 (대문자 라벨·메뉴 악센트)
CAT_EN = {
    "trips": "Trips",
    "tackle": "Tackle",
    "gear": "Gear",
    "sea": "Sea",
    "species": "Species",
}

# 홈 히어로 배경으로 쓰는 대표 조행기 사진 (posts 의 image 경로를 그대로 사용)
HOME_HERO_SLUG = "2026-07-26-gangneung-bigfin-octopus-5-plus-tips"

# 홈 '먼저 읽을 가이드' — 실제 발행된 글 슬러그와 (목록에 보일 이름, 한 줄 안내)
HOME_TOP_GUIDES = [
    ("2026-10-16-seo-hae-cuttlefish-season-316", "서해 갑오징어 시즌 결산", "조황 316건으로 본 피크 시기와 지역별 성적"),
    ("2026-10-15-donghae-bigfin-squid-water-temp-change-365", "동해 무늬오징어 수온 변화", "조황 365건 분석, 절대 수온보다 3일 변화"),
    ("2026-10-05-spinning-reel-drag-washer-wet-fix", "드랙이 밀리는 이유", "젖은 펠트 와셔, 5분 자가정비"),
    ("2026-07-28-sephia-ci4-s806ml-vs-xr-comparison", "세피아 CI4+ vs XR", "무늬 캐스팅 로드 직접 비교"),
    ("2026-07-21-bigfin-octopus-diy-rig", "피문어 자작채비", "채비 하나로 피문어 5마리"),
]

# 홈 '어종·주제별로 찾기' 타일 (href, 이름, 설명)
HOME_TILES = [
    ("search.html?q=무늬오징어", "무늬오징어", "조행기·로드·에깅"),
    ("search.html?q=피문어", "피문어", "문어대·채비·봉돌"),
    ("search.html?q=갑오징어", "갑오징어", "산란기 공략·드랙"),
    ("search.html?q=주꾸미", "주꾸미", "금어기·준비물"),
    ("search.html?q=돌문어", "돌문어", "손질·삶는 법"),
    ("category/tackle.html", "채비·노하우", "드랙·채비·관리"),
    ("category/gear.html", "장비 리뷰", "로드·릴·합사"),
    ("category/sea.html", "바다·날씨", "수온·물때·태풍"),
    ("search.html?q=금어기", "금어기", "주꾸미·피문어"),
    ("search.html?q=수온", "수온", "두족류 수온과 물때"),
]

TAB_ICONS = {
    "trips": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
        '<path d="M3 15.5h18l-2.2 4.2H5.2z"/><path d="M12 3v12.5"/><path d="M12 4l6.2 8.5H12z"/></svg>'
    ),
    "tackle": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
        '<path d="M12 3v9.5a4.5 4.5 0 0 0 9 0V10"/><path d="M12 3 9.8 6.4h4.4z"/></svg>'
    ),
    "gear": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" aria-hidden="true" focusable="false">'
        '<path d="M3.5 20.5 20 4"/><circle cx="15.2" cy="12.4" r="3.1"/><path d="M5.8 18.2l1.6 1.6"/></svg>'
    ),
    "sea": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" aria-hidden="true" focusable="false">'
        '<path d="M2.5 8.5c2.4-2 4.4-2 6.5 0s4.1 2 6.5 0 4.4-2 6 0"/>'
        '<path d="M2.5 13c2.4-2 4.4-2 6.5 0s4.1 2 6.5 0 4.4-2 6 0"/>'
        '<path d="M2.5 17.5c2.4-2 4.4-2 6.5 0s4.1 2 6.5 0 4.4-2 6 0"/></svg>'
    ),
    "species": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
        '<path d="M2.8 12c3.2-4.2 8.4-5.6 12.6-3.8L20 5.3v13.4l-4.6-2.9C11.2 17.6 6 16.2 2.8 12Z"/>'
        '<circle cx="8.2" cy="11.3" r="1" fill="currentColor" stroke="none"/></svg>'
    ),
}

# 생성형 AI 검색·답변 크롤러 (GEO: AI 검색에서 인용되도록 허용)
AI_CRAWLERS = [
    ("GPTBot", "OpenAI 학습·수집"),
    ("OAI-SearchBot", "ChatGPT 검색 색인"),
    ("ChatGPT-User", "ChatGPT 사용자 요청 열람"),
    ("PerplexityBot", "Perplexity 검색"),
    ("Perplexity-User", "Perplexity 사용자 요청 열람"),
    ("ClaudeBot", "Anthropic 수집"),
    ("Claude-SearchBot", "Claude 검색 색인"),
    ("Claude-User", "Claude 사용자 요청 열람"),
    ("Google-Extended", "Gemini 학습·생성"),
    ("Applebot-Extended", "Apple Intelligence 생성"),
    ("CCBot", "Common Crawl 공개 코퍼스"),
    ("Yeti", "네이버 검색"),
    ("Bingbot", "빙 검색·Copilot"),
]


# ---------------------------------------------------------------------------
# 기본 유틸
# ---------------------------------------------------------------------------
def load_config() -> dict:
    with open(ROOT / "site.json", encoding="utf-8") as f:
        return json.load(f)


CONFIG = load_config()
BASE_URL = CONFIG["base_url"].rstrip("/")
ASSET_BASE = str(CONFIG.get("asset_base_url", "")).strip().rstrip("/") or BASE_URL


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def meta_description(text: str, limit: int = 155) -> str:
    """검색 결과에 잘리지 않는 메타 설명(약 155자). 문장·절 경계에서 자른다."""
    flat = re.sub(r"\s+", " ", str(text)).strip()
    if len(flat) <= limit:
        return flat
    cut = flat[: limit + 1]
    for mark in (". ", "。", "? ", "! "):
        idx = cut.rfind(mark)
        if idx >= 70:
            return cut[: idx + 1].strip()
    for mark in (", ", "· ", " — ", ": "):
        idx = cut.rfind(mark)
        if idx >= 100:
            return cut[:idx].strip()
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,·…") + "…"


def serp_title(title: str, brand: str, limit: int = 68) -> str:
    """검색 결과 제목이 잘리지 않게 줄인다. H1·OG 제목은 원래 제목을 그대로 쓴다."""
    if len(f"{title} — {brand}") <= limit:
        return title
    room = limit - len(brand) - 3
    for sep in (": ", " — ", " | ", " · "):
        idx = title.find(sep)
        if 20 <= idx <= room:
            head = title[:idx].strip()
            if head:
                return head
    cut = title[:room]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,:·—-—") + "…"


def fmt_date(value: str) -> str:
    d = dt.date.fromisoformat(value)
    return f"{d.year}년 {d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]})"


def fmt_date_short(value: str) -> str:
    d = dt.date.fromisoformat(value)
    return f"{d.year}.{d.month:02d}.{d.day:02d}"


def iso_date(value: str) -> str:
    return dt.date.fromisoformat(value).isoformat()


def today_kst() -> dt.date:
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()


def url_for(path: str) -> str:
    clean = path.lstrip("/")
    if clean in ("index.html", ""):
        return BASE_URL + "/"
    return f"{BASE_URL}/{clean}"


def rel_prefix(path: str) -> str:
    """docs/ 기준 파일 경로에서 사이트 루트까지의 상대 경로."""
    depth = len(Path(path).parent.parts)
    return "../" * depth


def short_title(title: str, limit: int = 28) -> str:
    text = title.strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    half = limit // 2
    if " " in cut[half:]:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ·,-—") + "…"


def read_template(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def render_template(name: str, **ctx: object) -> str:
    tpl = read_template(name)
    for key, value in ctx.items():
        tpl = tpl.replace("{{" + key + "}}", str(value))
    leftovers = sorted(set(re.findall(r"\{\{[A-Z0-9_]+\}\}", tpl)))
    if leftovers:
        raise RuntimeError(f"{name}: 채워지지 않은 자리표시자 {leftovers}")
    return tpl


# ---------------------------------------------------------------------------
# 마크다운 (이 사이트에 필요한 문법만 지원하는 작은 변환기)
# ---------------------------------------------------------------------------
TOKEN_RE = re.compile("\x00(\\d+)\x00")


def md_inline(text: str) -> str:
    tokens: list[str] = []

    def stash(fragment: str) -> str:
        tokens.append(fragment)
        return f"\x00{len(tokens) - 1}\x00"

    text = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        lambda m: stash(f'<a href="{esc(m.group(2))}">{esc(m.group(1))}</a>'),
        text,
    )
    text = re.sub(
        r"<(https?://[^>\s]+)>",
        lambda m: stash(f'<a href="{esc(m.group(1))}">{esc(m.group(1))}</a>'),
        text,
    )
    text = esc(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)

    def restore(match: re.Match[str]) -> str:
        return tokens[int(match.group(1))]

    return TOKEN_RE.sub(restore, text)


# 본문에 손으로 쓴 HTML 조각(제휴 상품 박스 등)을 끼워 넣는 표식.
#   <!--include:coupang-sephia-ci4.html-->
INCLUDE_RE = re.compile(r"^<!--\s*include:([A-Za-z0-9._/-]+)\s*-->$")


def include_partial(name: str) -> str:
    path = (PARTIALS / name).resolve()
    if PARTIALS.resolve() not in path.parents or path.suffix != ".html":
        raise SystemExit(f"include: 잘못된 조각 이름입니다: {name!r}")
    if not path.is_file():
        raise SystemExit(f"include: partials/{name} 파일이 없습니다.")
    return path.read_text(encoding="utf-8").strip()


def image_size(src: str) -> tuple[int, int] | None:
    path = src.split("?")[0]
    if not path.startswith("/"):
        return None
    file = ROOT / path.lstrip("/")
    try:
        data = file.read_bytes()[:65536]
    except OSError:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                height = int.from_bytes(data[i + 5 : i + 7], "big")
                width = int.from_bytes(data[i + 7 : i + 9], "big")
                return width, height
            length = int.from_bytes(data[i + 2 : i + 4], "big")
            if length <= 0:
                break
            i += 2 + length
    return None


def split_table_row(line: str) -> list[str]:
    row = line.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [cell.strip() for cell in row.split("|")]


def render_markdown(md: str) -> tuple[str, list[tuple[int, str, str]]]:
    """마크다운 본문을 HTML 로 바꾸고 (수준, id, 제목) 목차를 함께 돌려준다."""
    lines = md.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    heading_no = 0
    i = 0
    total = len(lines)
    para: list[str] = []

    def flush_para() -> None:
        nonlocal para
        if para:
            out.append("<p>" + md_inline(" ".join(part.strip() for part in para)) + "</p>")
            para = []

    while i < total:
        raw = lines[i]
        line = raw.strip()

        if not line:
            flush_para()
            i += 1
            continue

        include = INCLUDE_RE.match(line)
        if include:
            flush_para()
            out.append(include_partial(include.group(1)))
            i += 1
            continue

        if line.startswith("```"):
            flush_para()
            i += 1
            code: list[str] = []
            while i < total and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + esc("\n".join(code)) + "</code></pre>")
            continue

        if line.startswith(":::"):
            flush_para()
            head = line[3:].strip().split(" ", 1)
            kind = head[0] or "note"
            title = head[1].strip() if len(head) > 1 else ""
            i += 1
            body: list[str] = []
            while i < total and lines[i].strip() != ":::":
                body.append(lines[i])
                i += 1
            i += 1
            inner_html, _ = render_markdown("\n".join(body))
            title_html = f'<p class="callout-title">{md_inline(title)}</p>' if title else ""
            out.append(f'<div class="callout callout-{esc(kind)}">{title_html}{inner_html}</div>')
            continue

        if re.fullmatch(r"-{3,}", line):
            flush_para()
            out.append("<hr>")
            i += 1
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", line)
        if heading:
            flush_para()
            level = len(heading.group(1))
            text = heading.group(2).strip()
            heading_no += 1
            hid = f"sec-{heading_no}"
            if level in (2, 3):
                toc.append((level, hid, text))
            out.append(f'<h{level} id="{hid}">{md_inline(text)}</h{level}>')
            i += 1
            continue

        if (
            line.startswith("|")
            and i + 1 < total
            and re.fullmatch(r"\|[\s:\-|]+\|", lines[i + 1].strip())
        ):
            flush_para()
            header = split_table_row(line)
            i += 2
            rows: list[list[str]] = []
            while i < total and lines[i].strip().startswith("|"):
                rows.append(split_table_row(lines[i]))
                i += 1
            thead = "".join(f"<th>{md_inline(c)}</th>" for c in header)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(
                '<div class="table-wrap"><table><thead><tr>'
                + thead
                + "</tr></thead><tbody>"
                + tbody
                + "</tbody></table></div>"
            )
            continue

        image = re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)\)", line)
        if image:
            flush_para()
            alt = image.group(1)
            src = image.group(2)
            caption = f"<figcaption>{md_inline(alt)}</figcaption>" if alt else ""
            size = image_size(src)
            dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
            out.append(
                f'<figure class="post-figure">\n'
                f'<img src="{esc(src)}" alt="{esc(alt)}"{dims} loading="lazy" decoding="async">\n'
                f"{caption}\n</figure>"
            )
            i += 1
            continue

        if line.startswith(">"):
            flush_para()
            quote: list[str] = []
            while i < total and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote><p>" + md_inline(" ".join(quote)) + "</p></blockquote>")
            continue

        list_match = re.match(r"^([-*]|\d+\.)\s+(.*)$", line)
        if list_match:
            flush_para()
            ordered = list_match.group(1)[0].isdigit()
            items: list[str] = []
            while i < total:
                item = lines[i].strip()
                m = re.match(r"^([-*]|\d+\.)\s+(.*)$", item)
                if m and m.group(1)[0].isdigit() == ordered:
                    items.append(m.group(2))
                    i += 1
                elif not item and i + 1 < total:
                    nxt = re.match(r"^([-*]|\d+\.)\s+", lines[i + 1].strip())
                    if nxt and nxt.group(1)[0].isdigit() == ordered:
                        i += 1
                    else:
                        break
                else:
                    break
            tag = "ol" if ordered else "ul"
            out.append(
                f"<{tag}>" + "".join(f"<li>{md_inline(x)}</li>" for x in items) + f"</{tag}>"
            )
            continue

        para.append(line)
        i += 1

    flush_para()
    return "\n".join(out), toc


def plain_text(md: str) -> str:
    text = re.sub(r"```.*?```", "", md, flags=re.S)
    text = re.sub(r"<!--\s*include:[^>]*-->", "", text)
    text = re.sub(r"^:::.*$", "", text, flags=re.M)
    text = re.sub(r"[#>*`|\-]", "", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text


def reading_minutes(md: str) -> int:
    chars = len(re.sub(r"\s", "", plain_text(md)))
    return max(1, round(chars / 480))


# ---------------------------------------------------------------------------
# 글 읽기
# ---------------------------------------------------------------------------
def parse_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    lines = text.replace("\r\n", "\n").split("\n")
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return {}, text
    meta: dict[str, object] = {}
    current = ""
    for raw in lines[1:end]:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        stripped = raw.strip()
        if stripped.startswith("- ") or stripped == "-":
            if not current:
                continue
            item = stripped[2:].strip() if stripped.startswith("- ") else ""
            if not isinstance(meta.get(current), list):
                meta[current] = [] if not meta.get(current) else [str(meta[current])]
            meta[current].append(unquote_value(item))  # type: ignore[union-attr]
            continue
        if raw[:1] in (" ", "\t"):
            if current and isinstance(meta.get(current), str):
                meta[current] = str(meta[current]) + " " + stripped
            continue
        key, _, value = raw.partition(":")
        current = key.strip()
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            meta[current] = [
                unquote_value(item.strip())
                for item in value[1:-1].split(",")
                if item.strip()
            ]
        elif not value:
            meta[current] = []
        else:
            meta[current] = unquote_value(value)
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return meta, body


def unquote_value(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def rebase_asset_urls(html: str, depth: int) -> str:
    """본문의 사이트 루트 절대 경로(/static/...)를 페이지 깊이에 맞는 상대 경로로 바꾼다."""
    prefix = "../" * depth
    return re.sub(r'src="/', f'src="{prefix}', html)


def load_posts() -> list[dict]:
    posts = []
    for path in sorted(POSTS_DIR.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        slug = path.stem
        for field in ("title", "date", "summary", "categories"):
            if field not in meta:
                raise SystemExit(f"{path.name}: 머리말에 '{field}' 가 없습니다.")
        raw_categories = meta["categories"]
        if isinstance(raw_categories, str):
            raw_categories = [raw_categories]
        categories = []
        for value in raw_categories:
            if value not in CAT_BY_ANY:
                raise SystemExit(f"{path.name}: 알 수 없는 카테고리 {value!r}")
            categories.append(CAT_BY_ANY[value]["name"])
        body_html, toc = render_markdown(body)
        body_html = rebase_asset_urls(body_html, 1)
        keyfacts = meta.get("keyfacts", [])
        if isinstance(keyfacts, str):
            keyfacts = [keyfacts]
        faqs = []
        raw_faq = meta.get("faq", [])
        if isinstance(raw_faq, str):
            raw_faq = [raw_faq]
        for row in raw_faq:
            question, sep, answer = str(row).partition("|")
            if sep and question.strip() and answer.strip():
                faqs.append((question.strip(), answer.strip()))
        stat = str(meta.get("stat", "")).strip()
        stat_label = str(meta.get("stat_label", "")).strip()
        posts.append(
            {
                "slug": slug,
                "path": f"posts/{slug}.html",
                "source": path,
                "title": meta["title"],
                "seo_title": str(meta.get("seo_title", "")).strip(),
                "date": meta["date"],
                "updated": meta.get("updated", meta["date"]),
                "summary": meta["summary"],
                "categories": categories,
                "tags": meta["tags"] if isinstance(meta.get("tags"), list) else [],
                "keyfacts": [str(x).strip() for x in keyfacts if str(x).strip()],
                "summary_title": str(meta.get("summary_title", "")).strip(),
                "faqs": faqs,
                "image": str(meta.get("image", "")).strip(),
                "stat": stat,
                "stat_label": stat_label,
                "body": body,
                "html": body_html,
                "toc": toc,
                "minutes": reading_minutes(body),
            }
        )
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    # 아카이브 번호: 가장 오래된 글이 01, 최신 글이 전체 편수 (카드 골드 넘버링용)
    total = len(posts)
    for i, post in enumerate(posts):
        post["no"] = total - i
    return posts


def load_pages() -> dict[str, dict]:
    pages = {}
    for path in sorted(PAGES_DIR.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        html_body, toc = render_markdown(body)
        html_body = rebase_asset_urls(html_body, 0)
        pages[path.stem] = {
            "slug": path.stem,
            "title": meta.get("title", path.stem),
            "description": meta.get("description", CONFIG["description"]),
            "updated": meta.get("updated", CONFIG.get("build_notice", "")),
            "html": html_body,
            "toc": toc,
        }
    return pages


# ---------------------------------------------------------------------------
# 공통 조각
# ---------------------------------------------------------------------------
def category_chip(name: str, rel: str, link: bool = True) -> str:
    cat = CAT_BY_NAME[name]
    cls = f"chip chip-{cat['slug']}"
    label = esc(cat["name"])
    if not link:
        return f'<span class="{cls}">{label}</span>'
    return f'<a class="{cls}" href="{rel}category/{cat["slug"]}.html">{label}</a>'


def post_categories(post: dict, rel: str, link: bool = True) -> str:
    return "".join(category_chip(c, rel, link) for c in post["categories"])


def category_og_path(cat: dict) -> str:
    rel = f"static/og/{cat['slug']}.png"
    if (ROOT / rel).is_file():
        return "/" + rel
    return default_og_path()


def default_og_path() -> str:
    return "/static/og/default.png"


def post_thumb_path(post: dict) -> str:
    image = str(post.get("image", "")).strip()
    if image:
        return "/" + image.lstrip("/")
    return category_og_path(CAT_BY_NAME[post["categories"][0]])


def absolute_asset(path: str) -> str:
    return ASSET_BASE + "/" + path.lstrip("/")


def post_og_image(post: dict) -> str:
    return absolute_asset(post_thumb_path(post))


def keyfacts_html(post: dict) -> str:
    facts = post.get("keyfacts") or []
    if not facts:
        return ""
    items = "".join(f"<li>{md_inline(str(x))}</li>" for x in facts)
    heading = str(post.get("summary_title", "")).strip() or "3줄 핵심 요약"
    return f"""        <section class="key-summary" aria-label="{esc(heading)}">
          <div class="key-summary-head">
            <p class="key-summary-title">요약</p>
            <button type="button" class="copy-btn" data-copy="key-summary">복사</button>
          </div>
          <h2 class="key-summary-h">{heading}</h2>
          <ul>{items}</ul>
        </section>"""


def fact_card_html(post: dict) -> str:
    cat = CAT_BY_NAME[post["categories"][0]]
    rows = [
        f"<div><dt>분야</dt><dd>{esc(cat['name'])}</dd></div>",
        f'<div><dt>발행</dt><dd><time datetime="{iso_date(post["date"])}">{fmt_date_short(post["date"])}</time></dd></div>',
        f'<div><dt>수정</dt><dd><time datetime="{iso_date(post["updated"])}">{fmt_date_short(post["updated"])}</time></dd></div>',
        f"<div><dt>분량</dt><dd>약 {post['minutes']}분</dd></div>",
    ]
    return f'        <dl class="fact-card">{"".join(rows)}</dl>'


def faq_html(post: dict) -> str:
    faqs = post.get("faqs") or []
    if not faqs:
        return ""
    items = "".join(
        f'<details class="faq-item"><summary>{md_inline(q)}</summary><p>{md_inline(a)}</p></details>'
        for q, a in faqs
    )
    return f"""      <section class="faq" aria-labelledby="faq-title">
        <h2 id="faq-title">자주 묻는 질문</h2>
        {items}
      </section>"""


def thumb_html(
    post: dict,
    root: str,
    extra: str = "",
    cat: dict | None = None,
    no: int | None = None,
    label: bool = True,
) -> str:
    """카드 썸네일. 대표 사진이 없으면 심해 다크+골드 넘버링의 럭셔리 에디션 카드로 대신한다."""
    image = str(post.get("image", "")).strip()
    cat = cat or CAT_BY_NAME[post["categories"][0]]
    number = no if no is not None else post.get("no")
    label_html = f'<span class="cat-label">{esc(cat["name"])}</span>' if label else ""
    no_html = f'<span class="card-no">NO. {int(number):02d}</span>' if number else ""
    if image:
        diagram = "-diagram" in image.rsplit("/", 1)[-1]
        thumb_cls = "thumb is-diagram" if diagram else "thumb"
        return (
            f'<div class="{thumb_cls}"><img src="{esc(root + image.lstrip("/"))}" alt="" '
            f'width="640" height="640" loading="lazy" decoding="async">{label_html}{no_html}{extra}</div>'
        )
    c1, c2 = CAT_COLORS[cat["slug"]]
    if post.get("stat"):
        value, note = post["stat"], post.get("stat_label", "")
    else:
        d = dt.date.fromisoformat(post["updated"])
        value = f"{d.month:02d}.{d.day:02d}"
        note = "수정일" if post["date"] != post["updated"] else "발행일"
    val_cls = "g-val is-long" if len(value) >= 6 else "g-val"
    return (
        f'<div class="thumb is-ghost" style="--c1:{c1};--c2:{c2}">'
        f'{label_html}{no_html}'
        f'<b class="{val_cls}">{esc(value)}</b>'
        f'<span class="g-note">{esc(note)}</span>'
        f'<span class="g-brand" aria-hidden="true">MWORADO · FIELD NOTE</span>{extra}</div>'
    )


def card_badge_html(post: dict) -> str:
    if (today_kst() - dt.date.fromisoformat(post["date"])).days == 0:
        return '<span class="badge">NEW</span>'
    return ""


def home_card_html(
    post: dict,
    rel: str,
    root: str,
    cat: dict | None = None,
    featured: bool = False,
) -> str:
    cat = cat or CAT_BY_NAME[post["categories"][0]]
    href = f"{rel}posts/{post['slug']}.html"
    d = dt.date.fromisoformat(post["updated"])
    checked = f"{d.month}월 {d.day}일 수정"
    read_text = f"{post['minutes']}분"
    cls = "hcard is-feature" if featured else "hcard"
    extra = card_badge_html(post)
    if featured:
        extra += '<span class="badge badge-feature">Featured</span>'
    return f"""        <a class="{cls}" href="{href}">
          {thumb_html(post, root, extra, cat)}
          <div class="hcard-body">
            <h3>{esc(post['title'])}</h3>
            <div class="meta"><span class="where">{esc(cat['name'])} · {checked}</span><span class="time">{read_text}</span></div>
          </div>
        </a>"""


def post_card(post: dict, rel: str, root: str | None = None) -> str:
    href = f"{rel}posts/{post['slug']}.html"
    thumb_root = root if root is not None else rel
    return f"""        <article class="hcard is-list">
          <a class="thumb-link" href="{href}" tabindex="-1" aria-hidden="true">{thumb_html(post, thumb_root, label=False)}</a>
          <div class="hcard-body">
            <div class="cats">{post_categories(post, rel, True)}</div>
            <h3><a href="{href}">{esc(post['title'])}</a></h3>
            <p class="sum">{esc(post['summary'])}</p>
            <div class="meta"><span>{fmt_date(post['date'])}</span><span class="sep">·</span><span>읽기 {post['minutes']}분</span></div>
          </div>
        </article>"""


def nav_html(rel: str, active: str) -> str:
    items = []
    live_item = (
        f'<a href="{rel}sea-live.html"'
        + (' aria-current="page"' if active == "sea-live" else "")
        + '><em>Live</em><span>바다 상황</span></a>'
    )
    for c in CATEGORIES:
        if c["slug"] == "species":
            items.append(live_item)
        href = f'category/{c["slug"]}.html'
        current = ' aria-current="page"' if c["slug"] == active else ""
        items.append(
            f'<a href="{rel}{href}"{current}><em>{esc(CAT_EN[c["slug"]])}</em>'
            f'<span>{esc(c["name"])}</span></a>'
        )
    return "\n          ".join(items)


def header_tools_html(rel: str) -> str:
    return (
        f'<a class="tool-btn" href="{rel}search.html">'
        '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.1" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.6"/>'
        '<path d="M16 16l4.6 4.6"/></svg><span>검색</span></a>'
    )


def footer_cols_html(rel: str) -> str:
    cats = "".join(
        f'<li><a href="{rel}category/{c["slug"]}.html">{esc(c["name"])}</a></li>'
        for c in CATEGORIES
    )
    quick = [
        ("search.html", "검색"),
        ("sea-live.html", "실시간 바다 상황"),
        ("index.html", "전체 글"),
        ("feed.xml", "RSS 피드"),
        ("rss.xml", "RSS 2.0"),
        ("sitemap.xml", "사이트맵"),
    ]
    site = [
        ("about.html", "소개"),
        ("contact.html", "문의"),
        ("privacy.html", "개인정보처리방침"),
    ]
    quick_items = "".join(f'<li><a href="{rel}{h}">{t}</a></li>' for h, t in quick)
    site_items = "".join(f'<li><a href="{rel}{h}">{t}</a></li>' for h, t in site)
    return f"""      <div class="footer-col">
        <h4>카테고리</h4>
        <ul>{cats}</ul>
      </div>
      <div class="footer-col">
        <h4>바로가기</h4>
        <ul>{quick_items}</ul>
      </div>
      <div class="footer-col">
        <h4>뭐라도</h4>
        <ul>{site_items}</ul>
      </div>"""


def toc_items_html(toc: list[tuple[int, str, str]]) -> str:
    items = []
    for level, hid, text in toc:
        cls = ' class="toc-sub"' if level == 3 else ""
        items.append(f'<li{cls}><a href="#{hid}">{md_inline(text)}</a></li>')
    return "".join(items)


def toc_html(toc: list[tuple[int, str, str]]) -> str:
    if len(toc) < 2:
        return ""
    return f"""        <nav class="toc" data-toc aria-label="글 목차">
          <p class="toc-h">이 글에서</p>
          <ol>{toc_items_html(toc)}</ol>
        </nav>"""


def toc_mobile_html(toc: list[tuple[int, str, str]]) -> str:
    if len(toc) < 2:
        return ""
    return f"""      <div class="toc-mobile">
        <button class="toc-toggle" type="button" data-toc-toggle aria-expanded="false" aria-controls="toc-box">
          <span>목차</span><b>{len(toc)}개</b>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>
        </button>
        <div class="toc-box" id="toc-box" hidden>
          <ol>{toc_items_html(toc)}</ol>
        </div>
      </div>"""


def web_page_jsonld(title: str, description: str, path: str, page_type: str = "WebPage") -> str:
    data = {
        "@context": "https://schema.org",
        "@type": page_type,
        "name": title,
        "url": url_for(path),
        "description": description,
        "inLanguage": "ko-KR",
        "isPartOf": {"@type": "WebSite", "name": CONFIG["name"], "url": BASE_URL + "/"},
    }
    return json.dumps(data, ensure_ascii=False)


def article_jsonld(post: dict) -> str:
    canonical = url_for(post["path"])
    cat = CAT_BY_NAME[post["categories"][0]]
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "@id": canonical,
                "url": canonical,
                "headline": post["title"],
                "description": post["summary"],
                "image": [post_og_image(post)],
                "datePublished": f"{iso_date(post['date'])}T09:00:00+09:00",
                "dateModified": f"{iso_date(post['updated'])}T09:00:00+09:00",
                "author": {"@type": "Organization", "name": CONFIG["author"]},
                "publisher": {
                    "@type": "Organization",
                    "name": CONFIG["name"],
                    "logo": {
                        "@type": "ImageObject",
                        "url": absolute_asset("/static/icon-512.png"),
                        "width": 512,
                        "height": 512,
                    },
                },
                "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
                "articleSection": [c for c in post["categories"]],
                "keywords": post["tags"],
                "inLanguage": "ko-KR",
                "isAccessibleForFree": True,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE_URL + "/"},
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": cat["name"],
                        "item": url_for(f"category/{cat['slug']}.html"),
                    },
                    {"@type": "ListItem", "position": 3, "name": post["title"], "item": canonical},
                ],
            },
        ],
    }
    if post.get("faqs"):
        data["@graph"].append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": question,
                        "acceptedAnswer": {"@type": "Answer", "text": answer},
                    }
                    for question, answer in post["faqs"]
                ],
            }
        )
    return json.dumps(data, ensure_ascii=False)


def site_jsonld() -> str:
    org_id = BASE_URL + "/#organization"
    organization = {
        "@type": "Organization",
        "@id": org_id,
        "name": CONFIG["author"],
        "alternateName": CONFIG["name"],
        "url": BASE_URL + "/",
        "logo": {
            "@type": "ImageObject",
            "url": absolute_asset("/static/icon-512.png"),
            "width": 512,
            "height": 512,
        },
        "sameAs": [ch["url"] for ch in CONFIG.get("contact_channels", []) if ch.get("url")],
    }
    email = str(CONFIG.get("contact_email", "")).strip()
    if email:
        organization["contactPoint"] = {
            "@type": "ContactPoint",
            "contactType": "editorial",
            "email": email,
            "availableLanguage": ["ko"],
        }
    website = {
        "@type": "WebSite",
        "@id": BASE_URL + "/#website",
        "name": CONFIG["name"],
        "alternateName": CONFIG["tagline"],
        "url": BASE_URL + "/",
        "description": CONFIG["description"],
        "inLanguage": "ko-KR",
        "publisher": {"@id": org_id},
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{BASE_URL}/search.html?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }
    return json.dumps({"@context": "https://schema.org", "@graph": [organization, website]}, ensure_ascii=False)


def collection_jsonld(cat: dict, posts: list[dict]) -> str:
    selected = [p for p in posts if cat["name"] in p["categories"]][:10]
    data = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": cat["name"],
        "description": cat["desc"],
        "url": url_for(f"category/{cat['slug']}.html"),
        "inLanguage": "ko-KR",
        "isPartOf": {"@type": "WebSite", "url": BASE_URL + "/"},
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": index + 1,
                    "name": post["title"],
                    "url": url_for(post["path"]),
                }
                for index, post in enumerate(selected)
            ],
        },
    }
    return json.dumps(data, ensure_ascii=False)


def page_shell(
    *,
    path: str,
    title: str,
    description: str,
    body: str,
    jsonld: str,
    active: str = "",
    og_type: str = "website",
    og_image: str = "",
    og_title: str = "",
    article_times: tuple[str, str] | None = None,
    head_extra: str = "",
    robots: str = "",
) -> str:
    rel = rel_prefix(path)
    og_image = og_image or absolute_asset(default_og_path())
    ext = posixpath.splitext(urlparse(og_image).path)[1].lower()
    og_image_type = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(ext, "image/png")
    head_extras: list[str] = []
    if og_type == "article" and article_times:
        published, modified = article_times
        head_extras.append(
            f'  <meta property="article:published_time" content="{esc(published)}">\n'
            f'  <meta property="article:modified_time" content="{esc(modified)}">'
        )
    if head_extra:
        head_extras.append(head_extra)
    head_extra = "\n".join(head_extras)
    footer_note = (
        "두족류 낚시와 해루질, 수산물 손질을 직접 다녀오며 남기는 실전 노트입니다. 물때·금어기·수온 같은 공개 자료와 "
        "현장 경험을 구분해 적고, 가격·규정은 바뀔 수 있으니 출조 전에 다시 확인하세요."
    )
    return render_template(
        "base.html",
        LANG="ko",
        ROBOTS=esc(robots or DEFAULT_ROBOTS),
        TITLE=esc(title),
        META_DESCRIPTION=esc(meta_description(description)),
        OG_DESCRIPTION=esc(description),
        CANONICAL=url_for(path),
        OG_TYPE=og_type,
        OG_LOCALE="ko_KR",
        OG_TITLE=esc(og_title or title),
        OG_IMAGE=esc(og_image),
        OG_IMAGE_TYPE=esc(og_image_type),
        OG_IMAGE_ALT=esc(og_title or title),
        SITE_NAME=esc(CONFIG["name"]),
        SITE_TAGLINE=esc(CONFIG["tagline"]),
        SITE_DESC=esc(CONFIG["description"]),
        REL=rel,
        ROOT_REL=rel,
        FEED_HREF=f"{rel}feed.xml",
        RSS_TITLE=esc(f"{CONFIG['name']} 새 글 피드"),
        SKIP="본문 바로가기",
        NAV_LABEL="주요 메뉴",
        NAV_TOGGLE_LABEL="메뉴 열기",
        BRAND_HOME=esc(f"{CONFIG['name']} 홈"),
        FOOTER_NOTE=footer_note,
        NAV=nav_html(rel, active),
        HEADER_TOOLS=header_tools_html(rel),
        FOOTER_COLS=footer_cols_html(rel),
        BODY=body,
        JSONLD=jsonld,
        HEAD_EXTRA=head_extra,
        YEAR=str(dt.date.today().year),
        BUILD_NOTICE=esc(CONFIG.get("build_notice", "")),
    )


# ---------------------------------------------------------------------------
# 홈
# ---------------------------------------------------------------------------
HOME_HERO_OVERLINE = "CEPHALOPOD FIELD ARCHIVE · EST. 2026"


def home_hero_html(posts: list[dict]) -> str:
    hero_post = next((p for p in posts if p["slug"] == HOME_HERO_SLUG and p.get("image")), None)
    media = ""
    if hero_post:
        img = hero_post["image"].lstrip("/")
        media = (
            '    <div class="hero-media" aria-hidden="true">\n'
            f'      <img src="{esc(img)}" alt="" width="966" height="688" fetchpriority="high" decoding="async">\n'
            '    </div>\n'
        )
    return f"""  <section class="home-hero">
{media}    <div class="hero-veil" aria-hidden="true"></div>
    <div class="wrap hero-inner">
      <p class="hero-eyebrow">{HOME_HERO_OVERLINE}</p>
      <h1 class="hero-title">{esc(CONFIG['name'])}</h1>
      <p class="hero-sub">{esc(CONFIG['subtitle'])}</p>
      <div class="hero-actions">
        <a class="btn-gold" href="#latest">최신 조행기 보기</a>
        <a class="btn-gold is-line" href="category/gear.html">장비 아카이브</a>
      </div>
    </div>
    <p class="hero-side" aria-hidden="true">Vol. 01 — 2026</p>
  </section>"""


def archive_bar_html(posts: list[dict], rel: str) -> str:
    return f"""  <div class="issue-bar">
    <div class="wrap issue-inner">
      <p class="issue-line">
        <span class="issue-vol">Vol. 01</span>
        <span class="issue-sep" aria-hidden="true"></span>
        <span class="issue-txt">2026 바다낚시·해루질 필드 아카이브 — 전체 {len(posts)}편</span>
      </p>
      <form class="line-search" action="{rel}search.html" method="get" role="search">
        <label class="sr-only" for="q-home">검색</label>
        <input type="search" id="q-home" name="q" placeholder="검색 — 무늬오징어, 피문어, 드랙…" autocomplete="off">
        <button type="submit">찾기</button>
      </form>
    </div>
  </div>"""


def promo_card_html(posts: list[dict]) -> str:
    return f"""        <a class="promo-card" href="#archive">
          <span class="promo-overline">The Archive</span>
          <strong class="promo-title">카테고리별<br>아카이브</strong>
          <span class="promo-desc">조행기 · 채비·노하우 · 장비 리뷰 · 바다·날씨 · 어종별 노트</span>
          <span class="promo-go">전체 {len(posts)}편 살펴보기 →</span>
        </a>"""


def tab_nav_html(rel: str, active: str = "") -> str:
    items = []
    for slug in PORTAL_ORDER:
        cat = CAT_BY_SLUG[slug]
        is_on = slug == active
        cls = "tab on" if is_on else "tab"
        cur = ' aria-current="page"' if is_on else ""
        items.append(
            f'<a class="{cls}" href="{rel}category/{slug}.html"{cur}>'
            f"<em>{esc(CAT_EN[slug])}</em><span>{esc(cat['name'])}</span></a>"
        )
    return '    <nav class="tabs" aria-label="카테고리">\n      ' + "\n      ".join(items) + "\n    </nav>"


def home_top_guides_html(posts: list[dict], rel: str) -> str:
    by_slug = {p["slug"]: p for p in posts}
    rows = []
    for slug, name, note in HOME_TOP_GUIDES:
        if slug not in by_slug:
            continue
        no = f"{len(rows) + 1:02d}"
        rows.append(
            f'        <li><a href="{rel}posts/{slug}.html">'
            f'<span class="g-no" aria-hidden="true">{no}</span>'
            f'<span class="g-txt"><b>{esc(name)}</b>'
            f'<span>{esc(note)}</span></span>'
            f'<span class="g-go" aria-hidden="true">→</span></a></li>'
        )
    if not rows:
        return ""
    items = "\n".join(rows)
    return f"""    <section class="sec sec-guides">
      <div class="sec-head">
        <div class="sec-title">
          <p class="sec-overline">Editor's Picks</p>
          <h2>먼저 읽을 가이드<span class="sub">조황 분석·장비·채비, 처음이라면 이 다섯 편부터</span></h2>
        </div>
      </div>
      <ol class="guide-list">
{items}
      </ol>
    </section>"""


def catband_html(cat: dict, chosen: list[dict], total: int, rel: str, root: str) -> str:
    cards = "".join(home_card_html(p, rel, root, cat) for p in chosen)
    if not cards:
        cards = '<p class="empty">아직 이 카테고리에 글이 없습니다.</p>'
    return f"""    <section class="catband" id="cat-{cat['slug']}">
      <div class="sec-head">
        <div class="sec-title">
          <p class="sec-overline">Category · {esc(CAT_EN[cat['slug']])}</p>
          <h2>{esc(cat['name'])}<span class="sub">{total}편</span></h2>
        </div>
        <a class="more" href="{rel}category/{cat['slug']}.html">더보기 →</a>
      </div>
      <div class="grid grid-3">
{cards}
      </div>
    </section>"""


def tiles_html(rel: str) -> str:
    tiles = "".join(
        f'<a class="tile" href="{rel}{href}"><span class="n">{esc(name)}</span>'
        f'<span class="s">{esc(note)}</span></a>'
        for href, name, note in HOME_TILES
    )
    return f"""    <section class="sec sec-browse">
      <div class="sec-head">
        <div class="sec-title">
          <p class="sec-overline">Browse · Species &amp; Topic</p>
          <h2>어종·주제별로 찾기<span class="sub">어종 이름이나 주제로 바로 찾아보세요</span></h2>
        </div>
      </div>
      <div class="tiles">
        {tiles}
      </div>
    </section>"""


def portal_home_body(posts: list[dict]) -> str:
    latest = posts[:8]
    cards = "\n".join(
        home_card_html(p, "", "", featured=(i == 0)) for i, p in enumerate(latest)
    )
    used = {p["slug"] for p in latest}
    band_blocks = []
    for slug in PORTAL_ORDER:
        cat = CAT_BY_SLUG[slug]
        in_cat = [p for p in posts if cat["name"] in p["categories"]]
        fresh = [p for p in in_cat if p["slug"] not in used][:3]
        if not fresh:
            continue
        used.update(p["slug"] for p in fresh)
        band_blocks.append(catband_html(cat, fresh, len(in_cat), "", ""))
    bands = "\n".join(band_blocks)
    return f"""{home_hero_html(posts)}
{archive_bar_html(posts, "")}
  <div class="wrap">
    <section class="sec sec-latest" id="latest">
      <div class="sec-head">
        <div class="sec-title">
          <p class="sec-overline">Featured · Latest Issue</p>
          <h2>최신 매거진<span class="sub">전체 {len(posts)}편 · 최근 {len(latest)}편</span></h2>
        </div>
      </div>
      <div class="mag-grid">
{cards}
{promo_card_html(posts)}
      </div>
    </section>
{home_top_guides_html(posts, "")}
    <div class="archive-head" id="archive">
      <p class="sec-overline">The Archive</p>
      <h2 class="archive-title">카테고리별 아카이브</h2>
      <p class="archive-desc">조행기·채비·장비·바다·어종, 다섯 갈래로 나눠 기록합니다. 관심 있는 갈래부터 골라 읽어보세요.</p>
    </div>
{bands}
{tiles_html("")}
  </div>"""


def build_index(posts: list[dict]) -> str:
    body = portal_home_body(posts)
    return page_shell(
        path="index.html",
        title=f"{CONFIG['name']} | {CONFIG['tagline']}",
        description=CONFIG["description"],
        body=body,
        jsonld=site_jsonld(),
        active="home",
    )


def category_hub_html(selected: list[dict], rel: str) -> str:
    if len(selected) < 2:
        return ""
    picks = selected[:3]
    items = "".join(
        f'<li><a href="{rel}posts/{p["slug"]}.html">{esc(p["title"])}</a>'
        f'<span>{esc(p["summary"])}</span></li>'
        for p in picks
    )
    return f"""      <section class="hub-picks">
        <h2 class="side-title">먼저 읽을 3편</h2>
        <ol>{items}</ol>
      </section>"""


def build_category(cat: dict, posts: list[dict]) -> str:
    rel = "../"
    selected = [p for p in posts if cat["name"] in p["categories"]]
    cards = "\n".join(post_card(p, rel) for p in selected)
    if not cards:
        cards = '<p class="empty">아직 이 카테고리에 글이 없습니다.</p>'
    body = f"""  <div class="wrap">
{tab_nav_html(rel, cat['slug'])}
    <header class="page-head">
      <p class="eyebrow">Category · {esc(CAT_EN[cat['slug']])}</p>
      <h1>{esc(cat['name'])}</h1>
      <p>{esc(cat['desc'])}</p>
      <p class="page-head-meta">글 {len(selected)}편</p>
    </header>
{category_hub_html(selected, rel)}
    <div class="card-list">
{cards}
    </div>
  </div>"""
    return page_shell(
        path=f"category/{cat['slug']}.html",
        title=f"{cat['name']} — {CONFIG['name']}",
        description=cat["desc"],
        body=body,
        jsonld=collection_jsonld(cat, posts),
        active=cat["slug"],
        og_image=absolute_asset(category_og_path(cat)),
        robots=NOINDEX_ROBOTS if not selected else "",
    )


def related_posts(post: dict, posts: list[dict], limit: int = 4) -> list[dict]:
    scored: list[tuple[int, str, dict]] = []
    for other in posts:
        if other["slug"] == post["slug"]:
            continue
        tag_hits = len(set(other["tags"]) & set(post["tags"]))
        cat_hits = len(set(other["categories"]) & set(post["categories"]))
        score = 3 * tag_hits + 2 * cat_hits
        scored.append((score, other["date"], other))
    scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
    picked = [row[2] for row in scored if row[0] > 0][:limit]
    if len(picked) < limit:
        rest = [row[2] for row in scored if row[2] not in picked]
        picked += rest[: limit - len(picked)]
    return picked


def post_hero_html(post: dict, rel: str) -> str:
    cat = CAT_BY_NAME[post["categories"][0]]
    check_svg = (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M4 12.5 9.2 18 20 6.5"/></svg>'
    )
    clock_svg = (
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.2" stroke-linecap="round" aria-hidden="true">'
        '<path d="M12 7v5l3.2 2"/><circle cx="12" cy="12" r="9"/></svg>'
    )
    badges = [
        f"<span>{check_svg}{fmt_date(post['date'])} 발행</span>",
        f"<span>{clock_svg}{post['minutes']}분 읽기</span>",
    ]
    if post["date"] != post["updated"]:
        badges.append(f"<span>{clock_svg}{fmt_date(post['updated'])} 수정</span>")
    byline = (
        f'<span class="av" aria-hidden="true">뭐</span><b>{esc(CONFIG["author"])}</b>'
        f'<span class="dot" aria-hidden="true"></span>'
        f"<span>{fmt_date(post['updated'])} 기준 정리</span>"
    )
    return f"""  <section class="post-hero">
    <div class="wrap">
      <nav class="crumb" aria-label="위치">
        <a href="{rel}index.html">홈</a>
        <span class="sep" aria-hidden="true">›</span>
        <a href="{rel}category/{cat['slug']}.html">{esc(cat['name'])}</a>
        <span class="sep" aria-hidden="true">›</span>
        <span class="cur">{esc(short_title(post['title'], 20))}</span>
      </nav>
      <p class="post-kicker"><em>{esc(CAT_EN[cat['slug']])}</em><span>{esc(cat['name'])}</span></p>
      <h1>{esc(post['title'])}</h1>
      <p class="lead">{esc(post['summary'])}</p>
      <div class="badges">{''.join(badges)}</div>
      <div class="byline">{byline}</div>
    </div>
  </section>"""


def rail_cta_html(rel: str) -> str:
    return f"""        <div class="rail-cta">
          <h4>어종별로 찾아보세요</h4>
          <p>무늬오징어·피문어·갑오징어·주꾸미·돌문어 노트를 한곳에 모았습니다.</p>
          <a class="btn-pri" href="{rel}category/species.html">어종별 노트 보기</a>
          <a class="rail-link" href="{rel}index.html#latest">전체 글 보기 →</a>
        </div>"""


def add_table_labels(html_text: str) -> str:
    """표의 머리글을 각 칸 data-label 로 붙여, 좁은 화면에서 카드처럼 접히게 한다."""

    def fix_table(match: re.Match[str]) -> str:
        inner = match.group(1)
        head_m = re.search(r"<thead>.*?</thead>", inner, flags=re.S)
        body_m = re.search(r"<tbody>.*?</tbody>", inner, flags=re.S)
        if not head_m or not body_m:
            return match.group(0)
        heads = [
            re.sub(r"<[^>]+>", "", cell).strip()
            for cell in re.findall(r"<th[^>]*>(.*?)</th>", head_m.group(0), flags=re.S)
        ]
        if not heads:
            return match.group(0)

        def fix_row(row_m: re.Match[str]) -> str:
            counter = [0]

            def fix_cell(cell_m: re.Match[str]) -> str:
                idx = counter[0]
                counter[0] += 1
                label = heads[idx] if idx < len(heads) else ""
                if not label:
                    return cell_m.group(0)
                return f'<td data-label="{esc(label)}">'

            return re.sub(r"<td[^>]*>", fix_cell, row_m.group(0))

        new_body = re.sub(r"<tr>.*?</tr>", fix_row, body_m.group(0), flags=re.S)
        table_open = '<table class="is-wide">' if len(heads) >= 5 else "<table>"
        return table_open + head_m.group(0) + new_body + "</table>"

    return re.sub(r"<table>(.*?)</table>", fix_table, html_text, flags=re.S)


def insert_before_sources(body_html: str, block: str) -> str:
    match = re.search(r'<h2 id="sec-\d+">(?=[^<]*(?:출처|Sources|참고))', body_html)
    if match:
        return body_html[: match.start()] + block + "\n" + body_html[match.start() :]
    return body_html + "\n" + block


def build_post(post: dict, posts: list[dict]) -> str:
    rel = "../"
    related = related_posts(post, posts, 4)
    related_html = "".join(
        f'<li><a href="{rel}posts/{p["slug"]}.html">{esc(p["title"])}</a>'
        f'<span>{fmt_date(p["date"])} · {esc(CAT_BY_NAME[p["categories"][0]]["name"])}</span></li>'
        for p in related
    )
    index = posts.index(post)
    newer = posts[index - 1] if index > 0 else None
    older = posts[index + 1] if index + 1 < len(posts) else None
    prev_next = []
    if newer:
        prev_next.append(
            f'<a class="pn-prev" href="{rel}posts/{newer["slug"]}.html"><span>최신 글</span>{esc(newer["title"])}</a>'
        )
    if older:
        prev_next.append(
            f'<a class="pn-next" href="{rel}posts/{older["slug"]}.html"><span>이전 글</span>{esc(older["title"])}</a>'
        )
    body_html = post["html"]
    if post.get("faqs"):
        body_html = insert_before_sources(body_html, faq_html(post))
    body_html = add_table_labels(body_html)
    published = f"{iso_date(post['date'])}T09:00:00+09:00"
    modified = f"{iso_date(post['updated'])}T09:00:00+09:00"
    body = f"""{post_hero_html(post, rel)}
  <div class="wrap">
    <div class="post-layout">
      <article class="post">
{keyfacts_html(post)}
{fact_card_html(post)}
{toc_mobile_html(post["toc"])}
        <div class="post-body">
{body_html}
        </div>
        <div class="post-foot">
          <p class="post-foot-note">이 글은 {fmt_date(post['updated'])} 기준으로 정리했습니다. 물때·금어기·가격은 바뀔 수 있으니 출조 전에 다시 확인하세요.</p>
          <div class="post-tags">{''.join(f'<span class="tag">#{esc(t)}</span>' for t in post['tags'])}</div>
        </div>
        <aside class="related">
          <h2 class="side-title">함께 읽으면 좋은 글</h2>
          <ul>{related_html}</ul>
        </aside>
        <nav class="prev-next" aria-label="이전·다음 글">{''.join(prev_next)}</nav>
      </article>
      <aside class="post-rail">
{toc_html(post["toc"])}
{rail_cta_html(rel)}
      </aside>
    </div>
  </div>"""
    return page_shell(
        path=f"posts/{post['slug']}.html",
        title=f"{post.get('seo_title') or serp_title(post['title'], CONFIG['name'])} — {CONFIG['name']}",
        description=post["summary"],
        body=body,
        jsonld=article_jsonld(post),
        active=CAT_BY_NAME[post["categories"][0]]["slug"],
        og_type="article",
        og_image=post_og_image(post),
        article_times=(published, modified),
    )


def contact_channel_blocks(html_body: str) -> str:
    email = str(CONFIG.get("contact_email", "")).strip()
    if email:
        email_html = f'<p><a class="button" href="mailto:{esc(email)}">{esc(email)}</a></p>'
    else:
        email_html = '<p class="contact-note">공개용 이메일 주소를 준비하고 있습니다.</p>'
    cards = "".join(
        f'<a class="contact-card" href="{esc(ch["url"])}" rel="noopener">'
        f'<strong>{esc(ch["label"])}</strong><span>{esc(ch["url"])}</span></a>'
        for ch in CONFIG["contact_channels"]
    )
    channels_html = f'<div class="contact-grid">{cards}</div>'
    html_body = html_body.replace("<p>[[CONTACT_EMAIL]]</p>", email_html)
    html_body = html_body.replace("<p>[[CONTACT_CHANNELS]]</p>", channels_html)
    return html_body


def build_page(page: dict, path: str, description: str | None = None) -> str:
    page_html = contact_channel_blocks(page["html"])
    updated = str(page["updated"])
    page_updated = (
        "최종 수정 " + fmt_date(updated)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", updated)
        else esc(updated)
    )
    body = f"""  <div class="wrap page-wrap">
    <header class="page-head">
      <p class="eyebrow">{esc(CONFIG['name'])}</p>
      <h1>{esc(page['title'])}</h1>
      <p class="page-head-meta">{page_updated}</p>
    </header>
    <div class="prose">
{page_html}
    </div>
  </div>"""
    return page_shell(
        path=path,
        title=f"{page['title']} — {CONFIG['name']}",
        description=description or page["description"],
        body=body,
        jsonld=web_page_jsonld(page["title"], description or page["description"], path),
        active="about" if page["slug"] == "about" else "",
    )


SEA_LIVE_OVERLAYS = [
    ("wind", "바람"),
    ("waves", "파고"),
    ("swell", "너울"),
    ("sst", "수온"),
]
SEA_LIVE_REGIONS = [
    ("all", "전국", 36.30, 127.80, 6),
    ("west", "서해·영종", 37.45, 126.45, 7),
    ("east", "동해·강릉", 37.78, 129.00, 7),
    ("south", "남해·거제", 34.75, 128.35, 7),
    ("jeju", "제주", 33.50, 126.53, 7),
]
SEA_LIVE_SPECIES = [
    ("무늬오징어", "18~28℃", "22~25℃", "3~8물", "고수온성 · 절대 수온보다 3일 사이 수온 변화가 중요"),
    ("갑오징어", "10~24℃", "15~20℃", "2~7물", "봄 산란기 14~18℃, 가을 16~20℃"),
    ("주꾸미", "8~20℃", "11~16℃", "4~9물", "20℃를 넘으면 깊은 곳으로 이동"),
    ("돌문어", "14~26℃", "18~22℃", "3~8물", "여름 고수온기에도 활발"),
    ("피문어", "4~16℃", "7~12℃", "4~10물", "저수온성 · 16℃를 넘으면 깊은 수심으로"),
]
SEA_LIVE_LINKS = {
    "nifs": "https://www.nifs.go.kr/risa/main.do",
    "khoa": "https://www.khoa.go.kr/oceandata/main.do",
    "jma": "https://www.data.jma.go.jp/waveinf/tile/jp/",
    "windy": "https://www.windy.com/",
}
SEA_LIVE_WINDY_PRODUCT = {
    "wind": "ecmwf",
    "waves": "ecmwfWaves",
    "swell": "ecmwfWaves",
    "sst": "ecmwf",
}
SEA_LIVE_OVERLAY_ID = {"wind": "wind", "waves": "waves", "swell": "swell1", "sst": "sst"}
SEA_LIVE_DEFAULT_REGIONS = [
    {"id": "west", "name": "서해·인천/영종", "short": "서해·영종", "label_en": "WEST", "lat": 37.45, "lon": 126.45},
    {"id": "east", "name": "동해·강릉", "short": "동해·강릉", "label_en": "EAST", "lat": 37.78, "lon": 129.00},
    {"id": "south", "name": "남해·거제/여수", "short": "남해·거제", "label_en": "SOUTH", "lat": 34.75, "lon": 128.35},
    {"id": "jeju", "name": "제주", "short": "제주", "label_en": "JEJU", "lat": 33.50, "lon": 126.53},
]


def load_sea_now() -> dict:
    path = STATIC / "data" / "sea-now.json"
    if not path.is_file():
        return {"updated_at": "", "source": {}, "regions": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"updated_at": "", "source": {}, "regions": []}


def sea_iso_label(iso: str, with_time: bool = True) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", str(iso or ""))
    if not m:
        return ""
    y, mo, d, hh, mm = m.groups()
    return f"{y}.{mo}.{d} {hh}:{mm}" if with_time else f"{y}.{mo}.{d}"


def sea_windy_url(overlay_key: str, region_id: str) -> str:
    overlay_id = SEA_LIVE_OVERLAY_ID.get(overlay_key, "wind")
    product = SEA_LIVE_WINDY_PRODUCT.get(overlay_key, "ecmwf")
    row = next((r for r in SEA_LIVE_REGIONS if r[0] == region_id), SEA_LIVE_REGIONS[0])
    _, _, lat, lon, zoom = row
    lat_s, lon_s = f"{lat:.2f}", f"{lon:.2f}"
    params = {
        "lat": lat_s,
        "lon": lon_s,
        "detailLat": lat_s,
        "detailLon": lon_s,
        "width": "1200",
        "height": "560",
        "zoom": str(zoom),
        "level": "surface",
        "overlay": overlay_id,
        "product": product,
        "menu": "true",
        "message": "true",
        "marker": "true",
        "calendar": "now",
        "pressure": "true",
        "type": "map",
        "location": "coordinates",
        "detail": "",
        "metricWind": "m/s",
        "metricTemp": "°C",
        "radarRange": "-1",
    }
    return "https://embed.windy.com/embed2.html?" + urlencode(params)


def sea_temp_card_html(region: dict) -> str:
    sst = region.get("sst_c")
    if sst is None:
        value_html = '<strong class="is-empty">—</strong>'
        sub = "실시간 수온 값은 아래 공식 사이트에서 확인하세요"
    else:
        value_html = f'<strong>{float(sst):.1f}</strong><span>℃</span>'
        parts = []
        if region.get("wave_m") is not None:
            parts.append(f'파고 {float(region["wave_m"]):g}m')
        if region.get("wind_ms") is not None:
            wind = f'바람 {float(region["wind_ms"]):.1f}m/s'
            if region.get("wind_dir"):
                wind += f' {region["wind_dir"]}'
            parts.append(wind)
        sub = " · ".join(parts) if parts else "파고·바람 정보 없음"
    time_label = sea_iso_label(region.get("time", ""))
    time_html = f'<p class="sea-temp-time">{esc(time_label)} 기준</p>' if time_label else ""
    return f"""        <article class="sea-temp-card" data-sea-region="{esc(region.get('id', ''))}">
          <p class="sea-temp-en">{esc(region.get('label_en', ''))}</p>
          <h3 class="sea-temp-name">{esc(region.get('name', ''))}</h3>
          <p class="sea-temp-value">{value_html}</p>
          <p class="sea-temp-sub">{esc(sub)}</p>
          {time_html}
          <div class="sea-temp-links">
            <a class="sea-temp-link" href="{SEA_LIVE_LINKS['nifs']}" target="_blank" rel="noopener">NIFS 실시간 수온 ↗</a>
            <a class="sea-temp-link" href="{SEA_LIVE_LINKS['khoa']}" target="_blank" rel="noopener">바다누리 해양정보 ↗</a>
          </div>
        </article>"""


SEA_LIVE_JS = r"""
(function () {
  var OVERLAYS = __OVERLAYS__;
  var REGIONS = __REGIONS__;
  var PRODUCTS = __PRODUCTS__;
  var state = { overlay: 'wind', region: 'all' };
  var frame = document.getElementById('windy-frame');
  var windyOpen = document.getElementById('windy-open');
  var windyCardOpen = document.getElementById('windy-card-open');
  var overlayLabel = document.getElementById('sea-windy-label');
  var regionLabel = document.getElementById('sea-windy-region-label');

  function embedUrl() {
    var o = OVERLAYS[state.overlay] || OVERLAYS.wind;
    var r = REGIONS[state.region] || REGIONS.all;
    var params = new URLSearchParams({
      lat: r.lat, lon: r.lon, detailLat: r.lat, detailLon: r.lon,
      width: '1200', height: '560', zoom: String(r.zoom), level: 'surface',
      overlay: o.id, product: PRODUCTS[state.overlay] || 'ecmwf',
      menu: 'true', message: 'true', marker: 'true', calendar: 'now',
      pressure: 'true', type: 'map', location: 'coordinates', detail: '',
      metricWind: 'm/s', metricTemp: '\u00b0C', radarRange: '-1'
    });
    return 'https://embed.windy.com/embed2.html?' + params.toString();
  }

  function webUrl() {
    var o = OVERLAYS[state.overlay] || OVERLAYS.wind;
    var r = REGIONS[state.region] || REGIONS.all;
    return 'https://www.windy.com/?' + o.id + ',' + r.lat + ',' + r.lon + ',' + r.zoom;
  }

  function syncWindy() {
    if (frame) { frame.src = embedUrl(); }
    if (windyOpen) { windyOpen.href = webUrl(); }
    if (windyCardOpen) { windyCardOpen.href = webUrl(); }
    if (overlayLabel) { overlayLabel.textContent = (OVERLAYS[state.overlay] || OVERLAYS.wind).label; }
    if (regionLabel) { regionLabel.textContent = (REGIONS[state.region] || REGIONS.all).label; }
    document.querySelectorAll('.sea-tab').forEach(function (btn) {
      var on = btn.getAttribute('data-overlay') === state.overlay;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    document.querySelectorAll('.sea-region').forEach(function (btn) {
      var on = btn.getAttribute('data-region') === state.region;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  document.querySelectorAll('.sea-tab').forEach(function (btn) {
    btn.addEventListener('click', function () {
      state.overlay = btn.getAttribute('data-overlay') || 'wind';
      syncWindy();
    });
  });
  document.querySelectorAll('.sea-region').forEach(function (btn) {
    btn.addEventListener('click', function () {
      state.region = btn.getAttribute('data-region') || 'all';
      syncWindy();
    });
  });
  syncWindy();

  function fmtKst(iso) {
    if (!iso) { return ''; }
    var d = new Date(iso);
    if (isNaN(d.getTime())) { return String(iso); }
    var k = new Date(d.getTime() + 9 * 3600 * 1000);
    function p(n) { return (n < 10 ? '0' : '') + n; }
    return k.getUTCFullYear() + '.' + p(k.getUTCMonth() + 1) + '.' + p(k.getUTCDate())
      + ' ' + p(k.getUTCHours()) + ':' + p(k.getUTCMinutes());
  }
  function fmtStamp(iso) {
    var s = fmtKst(iso);
    return s ? s + ' KST' : '';
  }
  function waveText(v) {
    var n = Number(v);
    if (!isFinite(n)) { return ''; }
    return (Math.abs(n) < 1 ? n.toFixed(2).replace(/0$/, '') : n.toFixed(1)) + 'm';
  }
  function applySeaNow(data) {
    if (!data || !Array.isArray(data.regions)) { return; }
    data.regions.forEach(function (r) {
      var card = document.querySelector('[data-sea-region="' + r.id + '"]');
      if (!card) { return; }
      var valEl = card.querySelector('.sea-temp-value');
      var subEl = card.querySelector('.sea-temp-sub');
      var timeEl = card.querySelector('.sea-temp-time');
      if (valEl) {
        if (r.sst_c === null || r.sst_c === undefined || isNaN(Number(r.sst_c))) {
          valEl.innerHTML = '<strong class="is-empty">—</strong>';
        } else {
          valEl.innerHTML = '<strong>' + Number(r.sst_c).toFixed(1) + '</strong><span>℃</span>';
        }
      }
      if (subEl) {
        var parts = [];
        if (r.wave_m !== null && r.wave_m !== undefined) { parts.push('파고 ' + waveText(r.wave_m)); }
        if (r.wind_ms !== null && r.wind_ms !== undefined) {
          parts.push('바람 ' + Number(r.wind_ms).toFixed(1) + 'm/s' + (r.wind_dir ? ' ' + r.wind_dir : ''));
        }
        subEl.textContent = parts.length ? parts.join(' · ') : '파고·바람 정보 없음';
      }
      if (timeEl) {
        var tl = fmtKst(r.time);
        timeEl.textContent = tl ? tl + ' 기준' : '';
      }
    });
    var stamp = document.getElementById('sea-live-stamp');
    if (stamp && data.updated_at) {
      var st = fmtStamp(data.updated_at);
      if (st) { stamp.textContent = '실시간 수온 · 바람 모델 기준 ' + st + ' 갱신 (Open-Meteo 해양·기상 모델, 관측소 실측 아님)'; }
    }
  }
  if (window.fetch) {
    fetch('static/data/sea-now.json', { cache: 'no-store' })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) { if (data) { applySeaNow(data); } })
      .catch(function () {});
  }
})();
"""


def build_sea_live() -> str:
    sea_now = load_sea_now()
    regions = sea_now.get("regions") or SEA_LIVE_DEFAULT_REGIONS
    by_id = {r.get("id"): r for r in regions if isinstance(r, dict)}
    ordered_regions = []
    for fallback in SEA_LIVE_DEFAULT_REGIONS:
        merged = dict(fallback)
        merged.update({k: v for k, v in (by_id.get(fallback["id"]) or {}).items() if v is not None})
        ordered_regions.append(merged)
    cards = "\n".join(sea_temp_card_html(r) for r in ordered_regions)
    updated_label = sea_iso_label(sea_now.get("updated_at", ""))
    stamp = (
        f"실시간 수온 · 바람 모델 기준 {updated_label} KST 갱신 (Open-Meteo 해양·기상 모델, 관측소 실측 아님)"
        if updated_label
        else "실시간 수온 · 바람 모델 기준 — 아래 공식 사이트에서 최신 값을 확인하세요"
    )
    overlay_tabs = "\n".join(
        f'            <button type="button" class="sea-tab{" is-active" if key == "wind" else ""}" data-overlay="{key}" aria-pressed="{"true" if key == "wind" else "false"}">{label}</button>'
        for key, label in SEA_LIVE_OVERLAYS
    )
    region_btns = "\n".join(
        f'            <button type="button" class="sea-region{" is-active" if rid == "all" else ""}" data-region="{rid}" aria-pressed="{"true" if rid == "all" else "false"}">{label}</button>'
        for rid, label, *_ in SEA_LIVE_REGIONS
    )
    species_rows = "\n".join(
        f"""          <div class="sea-guide-row">
            <strong class="sea-guide-name">{name}</strong>
            <span class="sea-guide-range"><b>최적</b> {opt}</span>
            <span class="sea-guide-range"><b>활성</b> {act}</span>
            <span class="sea-guide-range"><b>물때</b> {tide}</span>
            <span class="sea-guide-desc">{desc}</span>
          </div>"""
        for name, act, opt, tide, desc in SEA_LIVE_SPECIES
    )
    initial_windy = sea_windy_url("wind", "all")
    overlays_js = json.dumps(
        {key: {"id": SEA_LIVE_OVERLAY_ID[key], "label": label} for key, label in SEA_LIVE_OVERLAYS},
        ensure_ascii=False,
    )
    regions_js = json.dumps(
        {rid: {"label": label, "lat": lat, "lon": lon, "zoom": zoom} for rid, label, lat, lon, zoom in SEA_LIVE_REGIONS},
        ensure_ascii=False,
    )
    products_js = json.dumps(SEA_LIVE_WINDY_PRODUCT, ensure_ascii=False)
    js = SEA_LIVE_JS.replace("__OVERLAYS__", overlays_js).replace("__REGIONS__", regions_js).replace("__PRODUCTS__", products_js)
    body = f"""  <div class="wrap sea-live-wrap">
    <header class="page-head sea-live-head">
      <p class="eyebrow">SEA LIVE · 실시간 바다 상황</p>
      <h1>바람 · 파도 · 수온,<br class="sea-live-br"> 출조 전 한 화면에</h1>
      <p>윈디(Windy) 바다 지도와 4권역 표층수온을 한곳에 모았습니다. 출조 전날 큰 흐름은 지도로 잡고, 수온과 교차검증 링크로 한 번 더 확인하세요.</p>
      <p class="page-head-meta" id="sea-live-stamp">{esc(stamp)}</p>
    </header>

    <noscript>
      <div class="callout callout-note sea-live-noscript"><p class="callout-title">자바스크립트 안내</p><p>자바스크립트를 켜면 실시간 수온 갱신과 윈디 지도 탭 전환을 바로 쓸 수 있습니다. 지금 보이는 카드와 아래 공식 링크도 그대로 열립니다.</p></div>
    </noscript>

    <section class="sea-live-section" aria-labelledby="sea-temp-title">
      <div class="sea-live-sec-head">
        <h2 id="sea-temp-title">대한민국 수온 4권역</h2>
        <p>표층수온과 파고·바람을 4권역 대표 좌표 기준으로 불러옵니다. 수온은 Open-Meteo 해양모델 예측값이라 관측소 실측과 다를 수 있으니, 카드 아래 NIFS·바다누리 링크로 실시간 관측값을 함께 확인하세요.</p>
      </div>
      <div class="sea-temp-grid">
{cards}
      </div>
      <p class="sea-live-note">수온·파고는 {esc(updated_label or '—')} 기준 Open-Meteo Marine API, 바람은 Open-Meteo Forecast API(10m 풍속)입니다. 해안 바로 앞은 수심·조류에 따라 값이 달라질 수 있습니다.</p>
    </section>

    <section class="sea-live-section" aria-labelledby="sea-windy-title">
      <div class="sea-live-sec-head">
        <h2 id="sea-windy-title">윈디(Windy) 바다 지도</h2>
        <p>위 레이어 버튼으로 바람 · 파고 · 너울 · 수온을 바꾸고, 지역 버튼으로 권역을 바로 넘깁니다. 지도 안에서 확대·이동할 수 있고, 상세 예보는 윈디에서 크게 보기로 이어집니다.</p>
      </div>
      <div class="sea-windy-card">
        <div class="sea-windy-toolbar">
          <div class="sea-btn-group" role="group" aria-label="윈디 레이어 선택">
            <span class="sea-btn-group-label">레이어</span>
            <div class="sea-tabs">
{overlay_tabs}
            </div>
          </div>
          <div class="sea-btn-group" role="group" aria-label="지역 선택">
            <span class="sea-btn-group-label">지역</span>
            <div class="sea-regions">
{region_btns}
            </div>
          </div>
        </div>
        <div class="sea-windy-frame">
          <iframe id="windy-frame" title="윈디 실시간 바다 지도 — 바람·파도·너울·수온" src="{esc(initial_windy)}" width="1200" height="560" loading="eager" allow="fullscreen" allowfullscreen referrerpolicy="no-referrer-when-downgrade"></iframe>
        </div>
        <div class="sea-windy-foot">
          <span>지금 보는 중: <b id="sea-windy-label">바람</b> · <b id="sea-windy-region-label">전국</b></span>
          <a id="windy-open" href="{esc(SEA_LIVE_LINKS['windy'])}" target="_blank" rel="noopener">윈디에서 크게 보기 ↗</a>
        </div>
      </div>
    </section>

    <section class="sea-live-section" aria-labelledby="sea-check-title">
      <div class="sea-live-sec-head">
        <h2 id="sea-check-title">원터치 교차검증</h2>
        <p>예보는 사이트마다 다를 수 있습니다. 윈디 지도에서 큰 흐름을 본 뒤 아래 공식 사이트에서 너울·실시간 관측값을 한 번 더 확인하세요.</p>
      </div>
      <div class="sea-check-grid">
        <a class="sea-check-card" href="{SEA_LIVE_LINKS['jma']}" target="_blank" rel="noopener">
          <span class="sea-check-kicker">JMA · 일본기상청</span>
          <strong>일본기상청 연안 파고 예보</strong>
          <span>일본 주변 53해역의 파고·주기, 72시간 전후를 3시간 간격으로 확인 ↗</span>
        </a>
        <a class="sea-check-card" href="{SEA_LIVE_LINKS['nifs']}" target="_blank" rel="noopener">
          <span class="sea-check-kicker">NIFS · 국립수산과학원</span>
          <strong>실시간 수온정보 (RISA)</strong>
          <span>연안 관측소의 실시간 표층수온과 이상수온 특보 확인 ↗</span>
        </a>
        <a class="sea-check-card" href="{SEA_LIVE_LINKS['khoa']}" target="_blank" rel="noopener">
          <span class="sea-check-kicker">KHOA · 국립해양조사원</span>
          <strong>바다누리 해양정보</strong>
          <span>조위·파고·수온·풍향풍속 실시간 해양관측 및 예측 확인 ↗</span>
        </a>
        <a class="sea-check-card" id="windy-card-open" href="{SEA_LIVE_LINKS['windy']}" target="_blank" rel="noopener">
          <span class="sea-check-kicker">WINDY</span>
          <strong>윈디 전체화면 / 앱</strong>
          <span>지금 보고 있는 레이어·지역을 윈디 전체 화면으로 열기 ↗</span>
        </a>
      </div>
    </section>

    <section class="sea-live-section" aria-labelledby="sea-guide-title">
      <div class="sea-live-sec-head">
        <h2 id="sea-guide-title">두족류 적정 수온 기준</h2>
        <p>위 4권역 수온 카드와 아래 기준을 나란히 놓고 보세요. 수온은 활동성을, 물때는 먹이활동 시간을 결정합니다.</p>
      </div>
      <div class="sea-guide">
{species_rows}
      </div>
      <p class="sea-live-note">기준은 사이트의 <a href="posts/2026-08-05-cephalopod-water-temp-and-tide.html">두족류 수온과 물때 총정리</a> 글 표를 그대로 옮겼습니다. 표층수온 하나로 조과를 단정하지 말고 바람·파고·조류를 함께 보세요.</p>
    </section>

    <details class="sea-live-details">
      <summary>데이터 출처 · sea-now.json 자동 갱신 안내</summary>
      <p>수온 카드는 <code>static/data/sea-now.json</code>(schema_version 1)을 읽어 표시합니다. 지금 값은 Open-Meteo Marine API(표층수온·파고)와 Open-Meteo Forecast API(바람)에서 키 없이 받은 모델 값이며 관측소 실측이 아닙니다.</p>
      <pre><code>{{
  "schema_version": 1,
  "updated_at": "2026-12-22T23:28:44+09:00",
  "source": {{ "name": "Open-Meteo 해양·기상 모델", "sst_note": "…", "wind_note": "…", "docs": "…" }},
  "regions": [
    {{ "id": "west", "name": "서해·인천/영종", "short": "서해·영종", "label_en": "WEST",
      "lat": 37.458, "lon": 126.458, "sst_c": 6.7, "wave_m": 0.2,
      "wind_ms": 5.6, "wind_deg": 194, "wind_dir": "남풍", "time": "2026-12-22T23:00:00+09:00" }}
  ]
}}</code></pre>
      <p>갱신은 <code>python3 tools/fetch_sea_now.py</code> → <code>python3 build.py</code> 순서로 합니다. GitHub Actions 로 돌릴 때는 이 두 명령 뒤 <code>docs/</code> 변경분을 커밋·푸시하면 됩니다(값을 못 받으면 <code>null</code> 로 두고, 페이지는 숫자 대신 공식 링크만 보여 줍니다). 자세한 스키마 설명은 <code>tools/fetch_sea_now.py</code> 머리말에 있습니다.</p>
    </details>
  </div>
  <script>{js}</script>"""
    title = "실시간 바다 상황 — 바람·파도·수온"
    description = (
        "윈디(Windy) 바람·파고·너울·수온 지도와 대한민국 4권역 표층수온 카드, "
        "일본기상청 연안 파고·국립수산과학원 실시간 수온·바다누리 교차검증 링크를 한 화면에 모았습니다."
    )
    return page_shell(
        path="sea-live.html",
        title=f"{title} — {CONFIG['name']}",
        description=description,
        body=body,
        jsonld=web_page_jsonld(title, description, "sea-live.html", "WebPage"),
        active="sea-live",
    )


def build_404() -> str:
    cat_links = "\n".join(
        f'        <li><a href="category/{c["slug"]}.html">{esc(c["name"])}</a></li>'
        for c in CATEGORIES
    )
    body = f"""  <div class="wrap page-wrap">
    <header class="page-head">
      <p class="eyebrow">404</p>
      <h1>찾는 쪽이 없습니다</h1>
      <p>주소가 바뀌었거나 글이 내려갔을 수 있습니다. 아래에서 다시 찾아보세요.</p>
    </header>
    <div class="prose">
      <p><a class="button" href="index.html">홈으로</a></p>
      <ul>
{cat_links}
      </ul>
    </div>
  </div>"""
    return page_shell(
        path="404.html",
        title=f"찾는 쪽이 없습니다 — {CONFIG['name']}",
        description="요청한 페이지를 찾을 수 없습니다.",
        body=body,
        jsonld=web_page_jsonld("404", "요청한 페이지를 찾을 수 없습니다.", "404.html"),
        robots=NOINDEX_ROBOTS,
    )


# ---------------------------------------------------------------------------
# 검색
# ---------------------------------------------------------------------------
def build_search_index(posts: list[dict]) -> str:
    rows = [
        {
            "t": post["title"],
            "s": post["summary"],
            "p": post["path"],
            "g": post["tags"],
            "c": post["categories"],
            "d": post["date"],
        }
        for post in posts
    ]
    return json.dumps(rows, ensure_ascii=False)


def build_search() -> str:
    title = "뭐라도 통합검색"
    desc = "두족류 낚시와 해루질 글을 제목·요약·태그로 한 번에 찾습니다."
    body = f"""  <div class="wrap page-wrap">
    <header class="page-head">
      <p class="eyebrow">검색</p>
      <h1>{esc(title)}</h1>
      <p>{esc(desc)}</p>
    </header>
    <form class="search-box search-box-lg" id="search-form" action="search.html" method="get" role="search" data-root="">
      <label class="sr-only" for="q">{esc(title)}</label>
      <input type="search" id="q" name="q" placeholder="무늬오징어, 피문어, 드랙…" autocomplete="off">
      <button type="submit">검색</button>
    </form>
    <p class="search-hint" id="search-status" data-empty="검색어를 입력해 주세요." data-none="찾는 글이 없습니다. 다른 낱말로 찾아보세요." data-count="건">검색어를 입력하면 제목·요약·태그에서 찾습니다.</p>
    <ol class="search-results" id="search-results"></ol>
    <p class="search-hint">
      <a href="index.html">홈</a> · <a href="category/species.html">어종별 노트</a> · <a href="category/tackle.html">채비·노하우</a>
    </p>
    <script>
    (function () {{
      var form = document.getElementById('search-form');
      var input = document.getElementById('q');
      var list = document.getElementById('search-results');
      var status = document.getElementById('search-status');
      var index = null;
      var pending = null;

      function load() {{
        if (!index) {{
          index = fetch('search-index.json').then(function (r) {{ return r.json(); }});
        }}
        return index;
      }}

      function render(items, query) {{
        list.innerHTML = '';
        if (!query) {{
          status.textContent = status.dataset.empty;
          return;
        }}
        status.textContent = items.length
          ? query + ' · ' + items.length + ' ' + status.dataset.count
          : status.dataset.none;
        items.slice(0, 40).forEach(function (item) {{
          var li = document.createElement('li');
          var a = document.createElement('a');
          a.href = item.p;
          a.textContent = item.t;
          var meta = document.createElement('span');
          meta.className = 'search-meta';
          meta.textContent = (item.c || []).join(' · ') + ' · ' + item.d;
          var p = document.createElement('p');
          p.textContent = item.s;
          li.appendChild(a);
          li.appendChild(meta);
          li.appendChild(p);
          list.appendChild(li);
        }});
      }}

      function search() {{
        var query = (input.value || '').trim();
        history.replaceState(null, '', '?q=' + encodeURIComponent(query));
        if (!query) {{ render([], ''); return; }}
        load().then(function (rows) {{
          var terms = query.toLowerCase().split(' ').filter(Boolean);
          var hits = rows.map(function (row) {{
            var hay = (row.t + ' ' + row.s + ' ' + (row.g || []).join(' ') + ' ' + (row.c || []).join(' ')).toLowerCase();
            var score = 0, matched = true;
            terms.forEach(function (term) {{
              if (hay.indexOf(term) === -1) {{ matched = false; return; }}
              if (row.t.toLowerCase().indexOf(term) !== -1) {{ score += 5; }}
              if ((row.g || []).join(' ').toLowerCase().indexOf(term) !== -1) {{ score += 2; }}
              score += 1;
            }});
            return {{ row: row, score: matched ? score : -1 }};
          }}).filter(function (hit) {{ return hit.score >= 0; }});
          hits.sort(function (a, b) {{ return b.score - a.score || (a.row.d < b.row.d ? 1 : -1); }});
          render(hits.map(function (hit) {{ return hit.row; }}), query);
        }});
      }}

      form.addEventListener('submit', function (event) {{
        event.preventDefault();
        search();
      }});
      input.addEventListener('input', function () {{
        clearTimeout(pending);
        pending = setTimeout(search, 180);
      }});
      var initial = new URLSearchParams(location.search).get('q');
      if (initial) {{ input.value = initial; search(); }}
    }})();
    </script>
  </div>"""
    return page_shell(
        path="search.html",
        title=f"{title} — {CONFIG['name']}",
        description=desc,
        body=body,
        jsonld=web_page_jsonld(title, desc, "search.html", "WebPage"),
        active="search",
        robots=NOINDEX_ROBOTS,
    )


# ---------------------------------------------------------------------------
# SEO 파일
# ---------------------------------------------------------------------------
def build_robots() -> str:
    blocks = ["User-agent: *\nAllow: /\n"]
    blocks.append(
        "# 생성형 AI 검색 크롤러 (GEO: AI 검색에서 인용되도록 허용)\n"
        + "\n".join(f"# {note}\nUser-agent: {agent}\nAllow: /" for agent, note in AI_CRAWLERS)
    )
    blocks.append(f"# 검색엔진에 알려 줄 사이트맵\nSitemap: {BASE_URL}/sitemap.xml")
    blocks.append(f"# AI 검색용 사이트 요약\n# llms.txt: {BASE_URL}/llms.txt")
    return "\n".join(blocks) + "\n"


def build_ads_txt() -> str:
    client = str(CONFIG.get("adsense_client", "")).strip()
    pub = client.replace("ca-", "", 1) if client else ""
    if pub.startswith("pub-"):
        return (
            "# ads.txt — Google AdSense 게시자 인증\n"
            f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n"
        )
    return "# ads.txt — Google AdSense 게시자 ID가 설정되지 않았습니다.\n"


def llms_note(text: str, limit: int = 140) -> str:
    flat = re.sub(r"\s+", " ", str(text)).strip()
    if len(flat) <= limit:
        return flat
    cut = flat[:limit]
    for mark in (". ", "。"):
        idx = cut.rfind(mark)
        if idx > limit // 3:
            return cut[: idx + 1].strip()
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,·…") + "…"


def llms_txt(posts: list[dict]) -> str:
    lines: list[str] = [
        f"# {CONFIG['name']} — {CONFIG['tagline']}",
        "",
        f"> {CONFIG['subtitle']}. 직접 다녀온 조행기, 채비·노하우, 장비 리뷰, 바다·날씨, 어종별 노트를 정리합니다.",
        "",
        "뭐라도는 무늬오징어·문어(피문어·돌문어)·갑오징어·주꾸미 같은 두족류 낚시와 해루질, 수산물 손질을 다루는 한국어 낚시 전문 사이트입니다. "
        "조행기와 채비·장비 이야기, 직접 겪은 경험과 공개 자료를 바탕으로 정리합니다.",
        "",
        f"- 운영: {CONFIG['author']}",
        f"- 기본 언어: 한국어 ({BASE_URL}/)",
        "- 글마다 발행일·수정일·분량 표기",
        f"- 문의: {CONFIG.get('contact_email', '')}",
        "- 인용 시 출처로 사이트 이름(뭐라도)과 해당 글 URL을 함께 적어 주세요.",
        "",
        "## 주요 섹션",
    ]
    lines.append(f"- [실시간 바다 상황]({BASE_URL}/sea-live.html): 윈디 바람·파고·너울·수온 지도와 4권역 표층수온, 공식 교차검증 링크")
    for cat in CATEGORIES:
        count = sum(1 for p in posts if cat["name"] in p["categories"])
        lines.append(
            f"- [{cat['name']}]({BASE_URL}/category/{cat['slug']}.html): {cat['desc']} (글 {count}편)"
        )
    lines += ["", f"## 전체 글 ({len(posts)}편, 최신순)"]
    for post in posts:
        cat = CAT_BY_NAME[post["categories"][0]]
        lines.append(
            f"- [{post['title']}]({url_for(post['path'])}): "
            f"{iso_date(post['date'])} · {cat['name']} · {llms_note(post['summary'])}"
        )
    lines += [
        "",
        "## 참고",
        f"- [사이트맵]({BASE_URL}/sitemap.xml)",
        f"- [RSS]({BASE_URL}/rss.xml) · [Atom]({BASE_URL}/feed.xml)",
        f"- [개인정보처리방침]({BASE_URL}/privacy.html) · [문의]({BASE_URL}/contact.html)",
        "",
    ]
    return "\n".join(lines)


def build_sitemap(posts: list[dict], pages: dict[str, dict]) -> str:
    today = dt.date.today().isoformat()
    entries: list[tuple[str, str, str, str]] = []
    latest = max((iso_date(p["updated"]) for p in posts), default=today)
    entries.append(("index.html", latest, "daily", "1.0"))
    entries.append(("sea-live.html", today, "weekly", "0.7"))
    for post in posts:
        entries.append((post["path"], iso_date(post["updated"]), "monthly", "0.8"))
    for cat in CATEGORIES:
        mod = max(
            (iso_date(p["updated"]) for p in posts if cat["name"] in p["categories"]),
            default=latest,
        )
        entries.append((f"category/{cat['slug']}.html", mod, "weekly", "0.6"))
    for slug, page in pages.items():
        mod = (
            iso_date(page["updated"])
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(page["updated"]))
            else today
        )
        entries.append((f"{slug}.html", mod, "yearly", "0.3"))
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod, changefreq, priority in entries:
        lines.append(
            "  <url>\n"
            f"    <loc>{esc(url_for(path))}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>{changefreq}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            "  </url>"
        )
    lines.append("</urlset>\n")
    return "\n".join(lines)


def build_feed(posts: list[dict]) -> str:
    updated = (
        f"{iso_date(posts[0]['updated'])}T09:00:00+09:00" if posts else dt.datetime.now().isoformat()
    )
    entries = []
    for post in posts:
        link = url_for(post["path"])
        entries.append(
            "  <entry>\n"
            f"    <title>{esc(post['title'])}</title>\n"
            f'    <link href="{link}"/>\n'
            f"    <id>{link}</id>\n"
            f"    <updated>{iso_date(post['updated'])}T09:00:00+09:00</updated>\n"
            f"    <summary>{esc(post['summary'])}</summary>\n"
            "  </entry>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">\n'
        f"  <title>{esc(CONFIG['name'])} — {esc(CONFIG['tagline'])}</title>\n"
        f"  <subtitle>{esc(CONFIG['description'])}</subtitle>\n"
        f'  <link href="{BASE_URL}/"/>\n'
        f'  <link rel="self" href="{BASE_URL}/feed.xml"/>\n'
        f"  <id>{BASE_URL}/</id>\n"
        f"  <updated>{updated}</updated>\n"
        f"  <author><name>{esc(CONFIG['author'])}</name></author>\n"
        + "\n".join(entries)
        + "\n</feed>\n"
    )


_RSS_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_RSS_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def rss_pubdate(value: str) -> str:
    day = dt.date.fromisoformat(iso_date(value))
    return (
        f"{_RSS_WEEKDAYS[day.weekday()]}, {day.day:02d} {_RSS_MONTHS[day.month - 1]} "
        f"{day.year:04d} 09:00:00 +0900"
    )


def build_rss(posts: list[dict]) -> str:
    items: list[str] = []
    for post in posts:
        link = url_for(post["path"])
        items.append(
            "    <item>\n"
            f"      <title>{esc(post['title'])}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <description>{esc(post['summary'])}</description>\n"
            f"      <pubDate>{rss_pubdate(post['date'])}</pubDate>\n"
            f'      <guid isPermaLink="true">{link}</guid>\n'
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{esc(CONFIG['name'])} — {esc(CONFIG['tagline'])}</title>\n"
        f"    <link>{BASE_URL}/</link>\n"
        f"    <description>{esc(CONFIG['description'])}</description>\n"
        "    <language>ko</language>\n"
        f'    <atom:link href="{BASE_URL}/rss.xml" rel="self" type="application/rss+xml"/>\n'
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


# ---------------------------------------------------------------------------
# 옛 블로그스팟 주소 리다이렉트
#   backup/conversion-report.json 의 old_url(옛 Blogger 경로) → 새 글(/posts/{slug}.html).
#   옛 경로(/2026/10/2026-316.html 등)에 정적 HTML 을 두어 새 글로 즉시 이동시킨다.
# ---------------------------------------------------------------------------
LEGACY_REPORT = ROOT / "backup" / "conversion-report.json"


def load_legacy_redirects() -> list[tuple[str, str]]:
    """(옛 경로, 새 사이트 기준 글 경로) 목록. 예: ("2026/10/2026-316.html", "posts/....html")."""
    if not LEGACY_REPORT.exists():
        return []
    with open(LEGACY_REPORT, encoding="utf-8") as f:
        report = json.load(f)
    redirects: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in report.get("posts", []):
        old_path = urlparse(item.get("old_url", "")).path.lstrip("/")
        slug = str(item.get("slug", "")).strip()
        if not old_path.endswith(".html") or not slug:
            continue
        if old_path in seen:
            continue
        seen.add(old_path)
        redirects.append((old_path, f"posts/{slug}.html"))
    return redirects


def build_redirect(old_path: str, target: str) -> str:
    """옛 주소에서 새 글 주소로 이동하는 정적 HTML 리다이렉트 페이지."""
    target_url = url_for(target)
    target_attr = esc(target_url)
    target_js = json.dumps(target_url, ensure_ascii=False).replace("</", "<\\/")
    return (
        "<!DOCTYPE html>\n"
        '<html lang="ko">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="robots" content="max-image-preview:large">\n'
        f"<title>주소가 바뀌었습니다 | {esc(CONFIG['name'])}</title>\n"
        f'<link rel="canonical" href="{target_attr}">\n'
        f'<meta http-equiv="refresh" content="0; url={target_attr}">\n'
        f"<script>window.location.replace({target_js});</script>\n"
        "</head>\n"
        "<body>\n"
        f'<p>이 글은 새 주소로 옮겼습니다. <a href="{target_attr}">여기를 누르면 바로 이동합니다.</a></p>\n'
        "</body>\n"
        "</html>\n"
    )


# ---------------------------------------------------------------------------
# 검사
# ---------------------------------------------------------------------------
def verify_output() -> tuple[int, list[str]]:
    problems: list[str] = []
    checked = 0
    href_re = re.compile(r'(?:href|src)="([^"]+)"')
    for path in sorted(OUT.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        if "{{" in text:
            problems.append(f"{path.relative_to(OUT)}: 채워지지 않은 자리표시자")
        rel = path.relative_to(OUT).as_posix()
        # 하위 경로(/n2vana/) 배포에서 깨지는 루트 절대 경로가 없는지
        for abs_target in re.findall(r'(?:href|src)="(/[^/][^"]*)"', text):
            if abs_target.startswith(("//",)):
                continue
            problems.append(f"{rel}: 루트 절대 경로(하위 경로 배포에서 깨짐): {abs_target}")
        for target in href_re.findall(text):
            if target.startswith(("http://", "https://", "#", "mailto:", "//", "data:")):
                continue
            clean = target.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            if clean.startswith("/"):
                resolved = (OUT / clean.lstrip("/")).resolve()
            else:
                resolved = (path.parent / clean).resolve()
            checked += 1
            if not resolved.exists():
                problems.append(f"{path.relative_to(OUT)} → 없는 링크: {target}")
    for required in (
        "index.html", "about.html", "privacy.html", "contact.html", "404.html",
        "sea-live.html", "static/data/sea-now.json",
        "robots.txt", "ads.txt", "llms.txt", "sitemap.xml", "feed.xml", "rss.xml",
        "search.html", "search-index.json",
        "static/style.css",
        "static/og/default.png", "static/icon-512.png",
        "favicon.ico", "favicon.svg", "apple-touch-icon.png",
        "category/trips.html", "category/tackle.html", "category/gear.html",
        "category/sea.html", "category/species.html",
    ):
        if not (OUT / required).exists():
            problems.append(f"필수 파일 누락: {required}")
    for cat in CATEGORIES:
        if not (OUT / "static" / "og" / f"{cat['slug']}.png").exists():
            problems.append(f"카테고리 공유 카드 누락: static/og/{cat['slug']}.png")
    for xml_name in ("sitemap.xml", "feed.xml", "rss.xml"):
        target = OUT / xml_name
        if not target.exists():
            continue
        try:
            xml.etree.ElementTree.parse(target)
        except xml.etree.ElementTree.ParseError as exc:
            problems.append(f"{xml_name}: XML 형식 오류 ({exc})")
    robots_path = OUT / "robots.txt"
    if robots_path.exists():
        robots_text = robots_path.read_text(encoding="utf-8")
        if f"Sitemap: {BASE_URL}/sitemap.xml" not in robots_text:
            problems.append("robots.txt: Sitemap 줄 누락")
    for old_path, target in load_legacy_redirects():
        redirect_path = OUT / old_path
        if not redirect_path.exists():
            problems.append(f"옛 주소 리다이렉트 누락: {old_path}")
            continue
        redirect_text = redirect_path.read_text(encoding="utf-8")
        target_url = url_for(target)
        target_js = json.dumps(target_url, ensure_ascii=False).replace("</", "<\\/")
        if (
            f'<meta http-equiv="refresh" content="0; url={target_url}">' not in redirect_text
            or f'<link rel="canonical" href="{target_url}">' not in redirect_text
            or f"window.location.replace({target_js})" not in redirect_text
        ):
            problems.append(f"옛 주소 리다이렉트 내용 오류: {old_path} → {target_url}")
        if not (OUT / target).exists():
            problems.append(f"옛 주소 리다이렉트 대상 글 없음: {old_path} → {target}")
    return checked, problems


# ---------------------------------------------------------------------------
# 실행
# ---------------------------------------------------------------------------
def build() -> tuple[int, int, int, int]:
    posts = load_posts()
    pages = load_pages()
    for name in ("about", "privacy", "contact"):
        if name not in pages:
            raise SystemExit(f"pages/{name}.md 가 없습니다.")
    if not posts:
        raise SystemExit("posts/*.md 가 없습니다.")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "posts").mkdir()
    (OUT / "category").mkdir()
    shutil.copytree(STATIC, OUT / "static")

    for icon_name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "icon-512.png"):
        icon_src = STATIC / icon_name
        if icon_src.exists():
            shutil.copyfile(icon_src, OUT / icon_name)

    (OUT / "index.html").write_text(build_index(posts), encoding="utf-8")
    for cat in CATEGORIES:
        (OUT / "category" / f"{cat['slug']}.html").write_text(
            build_category(cat, posts), encoding="utf-8"
        )
    for post in posts:
        (OUT / "posts" / f"{post['slug']}.html").write_text(build_post(post, posts), encoding="utf-8")
    redirects = load_legacy_redirects()
    for old_path, target in redirects:
        dest = OUT / old_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(build_redirect(old_path, target), encoding="utf-8")
    for slug, page in pages.items():
        (OUT / f"{slug}.html").write_text(build_page(page, f"{slug}.html"), encoding="utf-8")
    (OUT / "404.html").write_text(build_404(), encoding="utf-8")
    (OUT / "sea-live.html").write_text(build_sea_live(), encoding="utf-8")
    (OUT / "search.html").write_text(build_search(), encoding="utf-8")
    (OUT / "search-index.json").write_text(build_search_index(posts), encoding="utf-8")

    (OUT / "robots.txt").write_text(build_robots(), encoding="utf-8")
    (OUT / "ads.txt").write_text(build_ads_txt(), encoding="utf-8")
    (OUT / "llms.txt").write_text(llms_txt(posts), encoding="utf-8")
    (OUT / "sitemap.xml").write_text(build_sitemap(posts, pages), encoding="utf-8")
    (OUT / "feed.xml").write_text(build_feed(posts), encoding="utf-8")
    (OUT / "rss.xml").write_text(build_rss(posts), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    cname = str(CONFIG.get("cname", "")).strip()
    if cname:
        (OUT / "CNAME").write_text(cname + "\n", encoding="utf-8")
    return len(posts), len(pages), len(CATEGORIES), len(redirects)


def main() -> None:
    parser = argparse.ArgumentParser(description="뭐라도 정적 사이트 빌더")
    parser.add_argument("--serve", action="store_true", help="빌드 후 로컬 미리보기 서버 실행")
    args = parser.parse_args()

    post_count, page_count, cat_count, redirect_count = build()
    checked, problems = verify_output()
    print(
        f"빌드 완료: 글 {post_count}편, 페이지 {page_count}개, 카테고리 {cat_count}개, "
        f"옛 주소 리다이렉트 {redirect_count}개 → {OUT}"
    )
    print(f"내부 링크 {checked}개 검사")
    if problems:
        print("문제 발견:")
        for problem in problems:
            print(" -", problem)
        sys.exit(1)
    print("내부 링크·필수 파일 검사 통과")

    if args.serve:
        import http.server
        import socketserver

        handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=str(OUT), **kw)
        with socketserver.TCPServer(("127.0.0.1", 8000), handler) as httpd:
            print("미리보기: http://localhost:8000 (Ctrl+C 로 종료)")
            httpd.serve_forever()


if __name__ == "__main__":
    main()
