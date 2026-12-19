#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""n2vana.com Blogger 피드(backup/blogger-feed.json)를 정적 사이트 posts/*.md 로 변환한다.

- 글 34편의 제목·발행일·라벨·본문 HTML·대표 이미지·기존 URL 을 읽는다.
- 본문 이미지(blogger.googleusercontent.com)는 static/assets/images/migrated/{slug}/ 로
  내려받아(1600px 급) 로컬 경로로 바꾼다.
- Blogger HTML 의 인라인 스타일·스크립트·위젯 잔여물은 걷어내고, 이 사이트의
  build.py 마크다운 변환기가 읽는 문법(제목·목록·표·인용·이미지·:: callout)으로 옮긴다.
- 쿠팡 파트너스 링크·고지 문구(글 3·4)는 partials/ 조각과 안내 문구로 보존한다.

    python3 tools/convert_blogger.py            # 34편 변환 + 이미지 다운로드
    python3 tools/convert_blogger.py --no-images # 이미지만 건너뛰기(이미 받은 파일 사용)

결과: posts/*.md, static/assets/images/migrated/*/*, backup/conversion-report.json
"""

from __future__ import annotations

import argparse
import difflib
import html as html_mod
import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from lxml import html as LH

ROOT = Path(__file__).resolve().parent.parent
FEED_PATH = ROOT / "backup" / "blogger-feed.json"
POSTS_DIR = ROOT / "posts"
IMG_DIR = ROOT / "static" / "assets" / "images" / "migrated"
REPORT_PATH = ROOT / "backup" / "conversion-report.json"

# ---------------------------------------------------------------------------
# 글 34편: 기존 URL 경로 → 새 슬러그 (2026-10-16 이 가장 최근 글이 되도록 날짜순)
# ---------------------------------------------------------------------------
SLUG_BY_PATH = {
    "/2026/10/2026-316.html": "2026-10-16-seo-hae-cuttlefish-season-316",
    "/2026/10/2026-365.html": "2026-10-15-donghae-bigfin-squid-water-temp-change-365",
    "/2026/10/10-ci4-s806ml.html": "2026-10-06-shimano-sephia-ci4-s806ml-review",
    "/2026/10/new-partnerscoupang.html": "2026-10-05-spinning-reel-drag-washer-wet-fix",
    "/2026/09/blog-post.html": "2026-09-04-windy-jma-sea-weather-widget",
    "/2026/08/2026.html": "2026-08-28-webfoot-octopus-season-preview-2026",
    "/2026/08/blog-post_23.html": "2026-08-23-gangneung-dorothy-bigfin-octopus-trip",
    "/2026/08/40-80.html": "2026-08-22-gangneung-bigfin-octopus-after-typhoon",
    "/2026/08/blog-post_20.html": "2026-08-20-gangneung-bigfin-octopus-trip-prep",
    "/2026/08/blog-post_19.html": "2026-08-19-gangneung-bigfin-squid-trip-after-typhoon",
    "/2026/08/blog-post_115.html": "2026-08-10-ali-octopus-rod-review",
    "/2026/08/blog-post_10.html": "2026-08-10-gangneung-bigfin-octopus-trip-extra",
    "/2026/08/2-3.html": "2026-08-10-gangneung-bigfin-squid-trip-2",
    "/2026/08/3-2.html": "2026-08-07-gangneung-bigfin-squid-trip-3-casts",
    "/2026/08/35kg.html": "2026-08-07-gangneung-3-5kg-bigfin-octopus",
    "/2026/08/blog-post_77.html": "2026-08-05-gangneung-bigfin-squid-short-trip",
    "/2026/08/10.html": "2026-08-05-incheon-spawning-cuttlefish-10-secrets",
    "/2026/08/blog-post_720.html": "2026-08-05-incheon-cuttlefish-drag-setting",
    "/2026/08/2.html": "2026-08-05-reel-spool-salt-removal",
    "/2026/08/blog-post_867.html": "2026-08-05-cephalopod-water-temp-and-tide",
    "/2026/08/blog-post_05.html": "2026-08-05-cuttlefish-soft-rod-reason",
    "/2026/08/blog-post.html": "2026-08-03-donghae-bigfin-squid-season-guide",
    "/2026/07/ci4-s806ml-xr.html": "2026-07-28-sephia-ci4-s806ml-vs-xr-comparison",
    "/2026/07/blog-post_28.html": "2026-07-28-stone-octopus-tenderize-vs-boil-blind-test",
    "/2026/07/blog-post_26.html": "2026-07-26-single-edge-knife-sharpening",
    "/2026/07/5-5.html": "2026-07-26-gangneung-bigfin-octopus-5-plus-tips",
    "/2026/07/5.html": "2026-07-21-bigfin-octopus-diy-rig",
    "/2026/07/blog-post_20.html": "2026-07-20-ekman-transport-guide",
    "/2026/07/blog-post_19.html": "2026-07-19-incheon-spawning-cuttlefish-casting-strategy",
    "/2026/07/blog-post_759.html": "2026-07-18-donghae-bigfin-octopus-weather",
    "/2026/07/blog-post_299.html": "2026-07-18-outboard-engine-reverse-guide",
    "/2026/07/blog-post_18.html": "2026-07-18-shimano-sephia-grade-guide",
    "/2026/07/blog-post.html": "2026-07-18-bigfin-octopus-closed-season-mating",
    "/2026/07/12-4.html": "2026-07-18-bigfin-octopus-12braid-vs-4braid",
}

# 슬러그 → 카드·검색·메타 설명에 쓰는 한두 문장 요약 (본문 사실만으로 작성)
SUMMARIES = {
    "2026-10-16-seo-hae-cuttlefish-season-316": "8월 1일부터 10월 14일까지 서해 갑오징어 조황 316건을 모아 시즌 곡선과 지역별 성적을 정리했습니다. 9월 셋째 주에 불이 붙어 10월 첫째 주가 정점이었고, 거잠포 쭈갑 배에서 올린 33마리 조과도 함께 담았습니다.",
    "2026-10-15-donghae-bigfin-squid-water-temp-change-365": "2026년 무늬오징어 선상 조황 365건을 수온과 함께 분석했습니다. 절대 수온보다 3일 사이의 수온 변화가 호황과 저조를 갈랐다는 결과를 동해·남해 지역별로 풀어냈습니다.",
    "2026-10-06-shimano-sephia-ci4-s806ml-review": "10년째 쓰고 있는 무늬오징어 캐스팅 로드, 시마노 세피아 CI4+ S806ML을 정리했습니다. 91g 무게와 8.6ft ML 액션의 장단점, 단종 모델 구매 시 확인할 점까지 직접 써본 기준으로 담았습니다.",
    "2026-10-05-spinning-reel-drag-washer-wet-fix": "챔질할 때 드랙이 밀리면 스풀 안 펠트 드랙와셔가 젖었을 수 있습니다. 원인을 소리로 구분하는 법부터 5분 자가정비 순서, 드랙 전용 그리스 사용법까지 정리했습니다.",
    "2026-09-04-windy-jma-sea-weather-widget": "갯바위 출조 전에 윈디(Windy)와 일본기상청 해상 파고 예보를 함께 보는 이유와 활용법을 정리했습니다. 바람과 너울을 언제, 어떤 순서로 확인하면 좋은지 담았습니다.",
    "2026-08-28-webfoot-octopus-season-preview-2026": "2026년 주꾸미 금어기는 8월 31일까지, 9월 1일부터 해제됩니다. 방류·산란장 조성 현황과 초반 조황 전망, 출조 전 챙길 준비물 체크리스트를 한곳에 모았습니다.",
    "2026-08-23-gangneung-dorothy-bigfin-octopus-trip": "강릉 도로시호에서 4.5kg 피문어로 선내 2등을 한 출조기입니다. 조류가 약한 날 40·50호 봉돌 운용과 60m권 합사 세팅, 선장의 배 운용까지 정리했습니다.",
    "2026-08-22-gangneung-bigfin-octopus-after-typhoon": "태풍이 지나간 뒤 강릉 바다에서 피문어를 노린 출조 준비기입니다. 40호부터 80호까지 봉돌을 준비한 이유와 달라진 물색·조류에 맞춰 채비를 바꾸는 법을 담았습니다.",
    "2026-08-20-gangneung-bigfin-octopus-trip-prep": "강릉 피문어 출조를 앞두고 낚싯대 두 대와 40·50·60호 봉돌, 새 합사, 기성 채비로 장비를 추린 과정을 적었습니다. 오전 문어, 오후 무늬오징어로 이어지는 하루 계획도 담았습니다.",
    "2026-08-19-gangneung-bigfin-squid-trip-after-typhoon": "태풍 뒤 호조황을 기대하고 나간 강릉 무늬오징어 출조기입니다. 수온은 나쁘지 않았는데도 입질이 없었던 이유를 물색과 물의 흐름, 주변 조황 이야기로 되짚었습니다.",
    "2026-08-10-ali-octopus-rod-review": "알리에서 3만 원대에 산 XH 문어대를 주문진 출조에서 써본 사용기입니다. 1kg 미만 문어가 2kg처럼 묵직하게 느껴질 만큼 예민하면서도 파워가 있다고 평가한 이유를 담았습니다.",
    "2026-08-10-gangneung-bigfin-octopus-trip-extra": "강릉 피문어 배에서 옆자리 조사님과 나눈 뜻밖의 인연을 적은 번외편입니다. 같은 포인트에서 어젯밤 무늬오징어를 낚던 이야기와 3kg대 피문어 손맛까지 담았습니다.",
    "2026-08-10-gangneung-bigfin-squid-trip-2": "새벽 알람을 놓치고 늦게 나간 강릉 무늬오징어 출조기입니다. 비를 뚫고 자리를 잡아 감자급 무늬오징어 3마리를 올린 과정과 현장 분위기를 적었습니다.",
    "2026-08-07-gangneung-bigfin-squid-trip-3-casts": "강릉 야간 에깅에서 세 번 던져 두 마리를 연달아 걸어낸 출조기입니다. 좋은 시작 뒤 발앞에서 놓친 녀석과 태풍 전 바다가 보여준 반전까지 담았습니다.",
    "2026-08-07-gangneung-3-5kg-bigfin-octopus": "강릉 유레카호에서 3.5kg 대형 피문어를 만난 출조기입니다. 물이 거의 가지 않던 오전, 옆자리 조사님의 운용을 참고해 채비를 바닥에 붙여 끌어낸 방법을 적었습니다.",
    "2026-08-05-gangneung-bigfin-squid-short-trip": "밤 9시 30분, 짧게 던져본 강릉 무늬오징어 짬낚시 후기입니다. 다음 날 문어배 예약 때문에 시간이 없어 내만권 홈통을 노렸다가 일찍 철수한 이유를 담았습니다.",
    "2026-08-05-incheon-spawning-cuttlefish-10-secrets": "인천 산란 갑오징어를 꾸준히 잡는 비결 10가지를 정리했습니다. 바닥 읽기와 스테이, 액션 크기, 무게 변화 감지, 물색에 따른 에기 색까지 실전 순서로 담았습니다.",
    "2026-08-05-incheon-cuttlefish-drag-setting": "인천 산란 갑오징어는 무늬오징어와 달리 드랙을 강하게 잡아야 합니다. PE 호수별 추천 드랙 강도와 그 이유, 훅셋이 중요한 산란 갑오징어만의 세팅을 정리했습니다.",
    "2026-08-05-reel-spool-salt-removal": "바다낚시 후 릴 외부만 헹구고 끝내면 스풀과 합사 사이에 남은 염분이 드랙과 베어링을 망칩니다. 올바른 염분 제거 순서와 건조·보관법을 정리했습니다.",
    "2026-08-05-cephalopod-water-temp-and-tide": "무늬오징어·갑오징어·주꾸미·문어의 적정 수온과 좋은 물때를 표로 정리했습니다. 수온은 활동성을, 물때는 먹이활동 시간을 정한다는 원칙과 지역별 활용법을 담았습니다.",
    "2026-08-05-cuttlefish-soft-rod-reason": "바닥을 끌며 입질을 잡는 갑오징어 낚시에 연질대가 유리한 이유를 정리했습니다. UL부터 L, ML까지 액션별 추천도와 길이, 챔질 성공률을 높이는 운용법을 담았습니다.",
    "2026-08-03-donghae-bigfin-squid-season-guide": "동해 무늬오징어 시즌의 시기와 생태, 포인트 공략법을 총정리했습니다. 날씨와 물때를 읽는 법부터 에깅·팁런 운용까지 처음 시작할 때 참고할 내용을 담았습니다.",
    "2026-07-28-sephia-ci4-s806ml-vs-xr-comparison": "무늬 캐스팅 로드 세피아 CI4+ S806ML과 세피아 XR을 직접 비교했습니다. 삼척 갯바위에서 600g급 5마리를 연달아 걸었던 경험과 중고 구매 기준, 추천 대상을 담았습니다.",
    "2026-07-28-stone-octopus-tenderize-vs-boil-blind-test": "돌문어를 몽둥이로 찜질한 뒤 삶은 것과 바로 삶은 것을 블라인드 테스트로 비교했습니다. 식감 차이보다 중요한 것은 삶는 온도와 시간이라는 결론과 손질 팁을 담았습니다.",
    "2026-07-26-single-edge-knife-sharpening": "외날칼(편날칼)을 숫돌로 갈아 날을 오래 유지하는 방법을 정리했습니다. 1000방과 3000~6000방 숫돌의 역할과 순서, 직접 써보고 느낀 연마 노하우를 담았습니다.",
    "2026-07-26-gangneung-bigfin-octopus-5-plus-tips": "강릉 피문어를 5마리 이상 꾸준히 잡는 사람들의 공통점을 정리했습니다. 바닥을 놓치지 않는 운용과 멈춤에 반응하는 문어의 습성, 포인트 공략법을 담았습니다.",
    "2026-07-21-bigfin-octopus-diy-rig": "한 개의 채비로 피문어 5마리를 낚은 자작채비를 공개합니다. 굵은 형광 튜브와 대형 볼베어링 도래, 스냅 교체가 쉬운 구성을 사진과 함께 설명했습니다.",
    "2026-07-20-ekman-transport-guide": "바람이 바다 표면을 밀어 표층수가 90도 옆으로 움직이는 에크만 수송을 설명합니다. 서해 갑오징어, 남해 무늬오징어·돌문어, 동해 피문어에 어떻게 작용하는지 정리했습니다.",
    "2026-07-19-incheon-spawning-cuttlefish-casting-strategy": "같은 포인트에서도 조과가 갈리는 인천 산란갑오징어 캐스팅 전략을 정리했습니다. 산란기 갑오징어의 이동 동선과 수초·여밭·구조물을 노리는 각도와 순서를 담았습니다.",
    "2026-07-18-donghae-bigfin-octopus-weather": "동해 피문어 낚시에서 조과를 가르는 날씨 변수를 정리했습니다. 바람과 파고, 비, 기압, 태풍 전후에 따라 입질이 달라지는 이유와 출조 전 확인 순서를 담았습니다.",
    "2026-07-18-outboard-engine-reverse-guide": "선외기 후진의 구조와 원리, 안전한 사용법을 정리했습니다. 엔진이 역회전하지 않는 이유부터 후진 추진력이 약한 이유, 초보자가 자주 하는 실수와 접안 요령을 담았습니다.",
    "2026-07-18-shimano-sephia-grade-guide": "시마노 에깅로드 세피아 등급을 BB부터 리미티드까지 정리했습니다. CI4+에서 XR로 통합된 흐름과 17 CI4+ S806M·세피아 XR 86ML의 특징, 중고 시세까지 담았습니다.",
    "2026-07-18-bigfin-octopus-closed-season-mating": "피문어 금어기와 금지체장을 출조 전에 확인해야 하는 이유, 그리고 짝물일 때 피문어를 잡는 방법을 정리했습니다. 바닥을 천천히 끌어주는 운용과 포인트 공략 팁을 담았습니다.",
    "2026-07-18-bigfin-octopus-12braid-vs-4braid": "동해 피문어 낚시에 12합사와 4합사 중 무엇이 좋은지 비교했습니다. 원사 개수와 표면, 캐스팅 거리, 내마모성, 가격 차이를 표로 정리하고 상황별 추천을 담았습니다.",
}

# 사진이 없는 글의 카드 상단에 크게 보여 줄 숫자/문구 (stat, stat_label)
STATS = {
    "2026-10-06-shimano-sephia-ci4-s806ml-review": ("91g", "8.6ft · ML 캐스팅 로드"),
    "2026-10-05-spinning-reel-drag-washer-wet-fix": ("5분", "드랙와셔 자가정비"),
    "2026-09-04-windy-jma-sea-weather-widget": ("2개", "윈디 · 일본해상날씨"),
    "2026-08-28-webfoot-octopus-season-preview-2026": ("9월 1일", "주꾸미 금어기 해제"),
    "2026-08-23-gangneung-dorothy-bigfin-octopus-trip": ("4.5kg", "선내 2등 피문어"),
    "2026-08-22-gangneung-bigfin-octopus-after-typhoon": ("40~80호", "태풍 뒤 봉돌 준비"),
    "2026-08-20-gangneung-bigfin-octopus-trip-prep": ("40·50·60호", "봉돌 출조 준비"),
    "2026-08-19-gangneung-bigfin-squid-trip-after-typhoon": ("태풍 후", "강릉 무늬오징어 조행기"),
    "2026-08-10-ali-octopus-rod-review": ("3만 원", "알리산 문어대"),
    "2026-08-10-gangneung-bigfin-octopus-trip-extra": ("3kg대", "배 위에서 만난 인연"),
    "2026-08-05-gangneung-bigfin-squid-short-trip": ("21:30", "밤 짬낚시 출조"),
    "2026-08-05-incheon-spawning-cuttlefish-10-secrets": ("10가지", "산란 갑오징어 비밀"),
    "2026-08-05-incheon-cuttlefish-drag-setting": ("1.2~1.5kg", "PE 0.8호 추천 드랙"),
    "2026-08-05-reel-spool-salt-removal": ("2배", "릴 수명 늘리기"),
    "2026-08-05-cephalopod-water-temp-and-tide": ("4종", "두족류 수온·물때"),
    "2026-08-05-cuttlefish-soft-rod-reason": ("L액션", "갑오징어 연질대"),
    "2026-07-28-sephia-ci4-s806ml-vs-xr-comparison": ("CI4+ vs XR", "무늬 캐스팅 로드"),
    "2026-07-20-ekman-transport-guide": ("90°", "에크만 수송"),
    "2026-07-18-bigfin-octopus-12braid-vs-4braid": ("12 vs 4", "합사 비교"),
}

# 기존 블로그스팟 라벨 11개 → 새 카테고리 5개 매핑
CATEGORY_BY_LABEL = {
    "조행기": "조행기",
    "채비·노하우": "채비·노하우",
    "장비 관리": "채비·노하우",
    "장비 리뷰": "장비 리뷰",
    "바다·날씨": "바다·날씨",
    "보트": "바다·날씨",
    "무늬오징어": "어종별 노트",
    "피문어": "어종별 노트",
    "갑오징어": "어종별 노트",
    "주꾸미": "어종별 노트",
    "돌문어": "어종별 노트",
}
SPECIES_CAT = "어종별 노트"

# 쿠팡 파트너스 글(3·4)의 partials 조각 이름
COUPANG_IFRAME_PARTIAL = "coupang-sephia-ci4.html"
COUPANG_CAROUSEL_PARTIAL = "coupang-drag-carousel.html"

UA = "Mozilla/5.0 (compatible; n2vana-migration/1.0)"


# ---------------------------------------------------------------------------
# 유틸
# ---------------------------------------------------------------------------
def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def norm_key(s: str) -> str:
    return re.sub(r'[\s"\'“”‘’·・\-—:：,\.!?~…|｜()\[\]<>《》/]+', "", s or "").lower()


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, norm_key(a), norm_key(b)).ratio()


def image_url_at_1600(url: str) -> str:
    """Blogger 이미지 주소의 크기 토큰(s320, w252-h320 등)을 s1600 으로 바꾼다."""
    return re.sub(r"/(?:s|w)\d+(?:-h\d+)?(?:-[a-z0-9]+)?/", "/s1600/", url)


def download_image(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 1024:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://www.n2vana.com/"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
            ctype = resp.headers.get("Content-Type", "")
        if len(data) < 1024 or "image" not in ctype.lower():
            print(f"  ! 이미지 응답 이상 ({ctype}, {len(data)}B): {url[:90]}", file=sys.stderr)
            return False
        dest.write_bytes(data)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"  ! 이미지 다운로드 실패: {exc} :: {url[:90]}", file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# HTML → 마크다운
# ---------------------------------------------------------------------------
class Converter:
    def __init__(self, slug: str, title: str, old_path_by_url: dict[str, str], download: bool, images: dict):
        self.slug = slug
        self.title = title
        self.old_path_by_url = old_path_by_url
        self.download = download
        self.images = images  # src → {"local": "/static/...", "source": url, "bytes": n}
        self.allow_bold_heads = True
        self.img_map: dict[str, str] = {}

    # -- 이미지 ------------------------------------------------------------
    def prepare_images(self, root) -> None:
        """본문의 모든 <img> 를 내려받고 src → 로컬 경로 표를 만든다."""
        used_names: dict[str, int] = {}
        for img in root.xpath(".//img"):
            src = (img.get("src") or "").strip()
            if not src:
                continue
            if src in self.img_map:
                continue
            full = image_url_at_1600(src) if "blogger.googleusercontent.com" in src else src
            name = Path(urlparse(full).path).name or f"image-{len(self.img_map) + 1}.jpg"
            name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
            base, dot, ext = name.partition(".")
            if name in used_names:
                used_names[name] += 1
                name = f"{base}-{used_names[name]}{dot}{ext}"
            else:
                used_names[name] = 1
            local = f"/static/assets/images/migrated/{self.slug}/{name}"
            dest = ROOT / local.lstrip("/")
            ok = True
            if self.download:
                ok = download_image(full, dest)
            if ok and dest.exists():
                self.images[src] = {
                    "local": local,
                    "source": full,
                    "original_url": src,
                    "bytes": dest.stat().st_size,
                }
                self.img_map[src] = local
            else:
                print(f"  ! {self.slug}: 이미지 저장 실패 — 원본 주소 유지 ({src[:80]})", file=sys.stderr)
                self.img_map[src] = src

    # -- 인라인 ------------------------------------------------------------
    def resolve_href(self, href: str) -> str:
        href = (href or "").strip()
        if not href:
            return ""
        if href.startswith("//"):
            href = "https:" + href
        if href.startswith("/"):
            href = "https://www.n2vana.com" + href
        host = urlparse(href).netloc.lower()
        if host.endswith("n2vana.com"):
            path = urlparse(href).path
            slug = SLUG_BY_PATH.get(path)
            if slug:
                return f"{slug}.html"
            print(f"  ! 알 수 없는 옛 내부 링크: {href}", file=sys.stderr)
            return href
        return href

    def inline_el(self, el) -> str:
        """요소 하나의 태그 의미(굵게·링크·이미지)를 살려 인라인 마크다운으로 바꾼다."""
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag == "":
            return ""
        if tag == "br":
            return "\n"
        if tag in ("strong", "b"):
            inner = self.inline(el).strip()
            return f"**{inner}**" if inner else ""
        if tag in ("em", "i"):
            inner = self.inline(el).strip()
            return f"*{inner}*" if inner else ""
        if tag == "code":
            return f"`{self.inline(el).strip()}`"
        if tag == "span":
            style = (el.get("style") or "").replace(" ", "").lower()
            inner = self.inline(el)
            if ("font-weight:bold" in style or "font-weight:700" in style or "font-weight:800" in style) and inner.strip():
                return f"**{inner.strip()}**"
            return inner
        if tag == "a":
            imgs = el.xpath(".//img")
            plain = norm_text("".join(el.itertext()))
            if imgs:
                # 이미지를 감싼 앵커(원본 보기 링크)는 이미지만 남긴다
                if not plain:
                    return "".join(self.image_md(im) for im in imgs)
                return self.inline(el)
            inner = self.inline(el).strip()
            href = self.resolve_href(el.get("href") or "")
            if inner:
                return f"[{inner}]({href})" if href else inner
            return ""
        if tag == "img":
            return self.image_md(el)
        return self.inline(el)

    def inline(self, node) -> str:
        """lxml 요소 하나를 인라인 마크다운으로 바꾼다(자식·꼬리 글자 포함)."""
        out: list[str] = []
        if node.text:
            out.append(node.text)
        for child in node:
            if isinstance(child.tag, str):
                out.append(self.inline_el(child))
            if child.tail:
                out.append(child.tail)
        return "".join(out)

    def image_md(self, img, caption: str = "") -> str:
        src = (img.get("src") or "").strip()
        local = self.img_map.get(src, src)
        alt = norm_text(img.get("alt") or "") or norm_text(caption)
        alt = alt.replace("[", "(").replace("]", ")").replace("\n", " ")
        return f"![{alt}]({local})"

    # -- 블록 --------------------------------------------------------------
    @staticmethod
    def has_text(el) -> bool:
        return bool(norm_text("".join(el.itertext())))

    def images_in(self, el) -> list:
        return el.xpath(".//img")

    def is_full_bold(self, el) -> bool:
        txt = norm_key("".join(el.itertext()))
        if not txt:
            return False
        bold = "".join("".join(b.itertext()) for b in el.xpath(".//b|.//strong"))
        for s in el.xpath(".//span"):
            st = (s.get("style") or "").replace(" ", "").lower()
            if "font-weight:bold" in st or "font-weight:700" in st or "font-weight:800" in st:
                bold += "".join(s.itertext())
        return len(norm_key(bold)) >= max(1, int(len(txt) * 0.9))

    def heading_candidate(self, el, txt: str) -> bool:
        if not self.allow_bold_heads:
            return False
        if len(txt) > 45:
            return False
        if txt.rstrip().endswith((".", "。", "…", "!")):
            return False
        if len(txt) < 2:
            return False
        return True

    def render_list(self, el, ordered: bool) -> str:
        items: list[str] = []
        n = 0
        for li in el.xpath("./li"):
            n += 1
            parts: list[str] = []
            if li.text:
                parts.append(li.text)
            for child in li:
                ctag = child.tag if isinstance(child.tag, str) else ""
                if ctag in ("ul", "ol"):
                    continue
                if ctag:
                    parts.append(self.inline_el(child))
                if child.tail:
                    parts.append(child.tail)
            text = norm_text("".join(parts)).replace("\n", " ")
            marker = f"{n}. " if ordered else "- "
            items.append(f"{marker}{text}".rstrip())
            for nested in li.xpath("./ul|./ol"):
                nested_ordered = nested.tag == "ol"
                for sub in self.render_list(nested, nested_ordered).split("\n"):
                    if sub.strip():
                        items.append("  " + sub.strip())
        return "\n".join(items)

    @staticmethod
    def cell_leaves(cell) -> list[str]:
        """셀 안의 글자 조각(차트용 div·p 포함)을 순서대로 모은다."""
        leaves = cell.xpath(".//div|.//p|.//li")
        parts: list[str] = []
        for d in leaves:
            if d.xpath("./div|./p|./li|./table|./ul|./ol"):
                continue
            t = norm_text("".join(d.itertext()))
            if t:
                parts.append(t)
        if not parts:
            for txt in cell.xpath("./text()"):
                t = norm_text(txt)
                if t:
                    parts.append(t)
        if not parts:
            t = norm_text("".join(cell.itertext()))
            if t:
                parts.append(t)
        return parts

    def render_table(self, table) -> list[str]:
        # Blogger 캡션 표(그림 + 설명)는 이미지 figure 로 바꾼다.
        if "tr-caption-container" in (table.get("class") or ""):
            caption = norm_text("".join(table.xpath('.//td[contains(@class,"tr-caption")]//text()')))
            out = []
            for img in table.xpath(".//img"):
                out.append(self.image_md(img, caption))
            return out

        rows = [tr for tr in table.xpath(".//tr") if tr.xpath("ancestor::table[1]")[0] is table]
        if not rows:
            txt = norm_text("".join(table.itertext()))
            return [txt] if txt else []

        parsed: list[list[str]] = []
        header_flags: list[bool] = []
        for tr in rows:
            cells = [c for c in tr if isinstance(c.tag, str) and c.tag in ("td", "th")]
            if not cells:
                continue
            row = []
            for cell in cells:
                if cell.xpath("./div|./p|./li|./table"):
                    pieces = self.cell_leaves(cell)
                    text = " · ".join(dict.fromkeys(pieces)) if pieces else ""
                else:
                    text = norm_text(self.inline(cell))
                text = text.replace("|", "·").replace("\n", " ").strip()
                row.append(text)
            parsed.append(row)
            header_flags.append(any(c.tag == "th" for c in cells))

        if not parsed:
            return []
        width = max(len(r) for r in parsed)
        parsed = [r + [""] * (width - len(r)) for r in parsed]

        has_header = any(header_flags)
        if has_header:
            header_idx = header_flags.index(True)
            header = parsed[header_idx]
            body = [r for i, r in enumerate(parsed) if i != header_idx and not header_flags[i]]
        else:
            header = parsed[0]
            body = parsed[1:]

        def esc_cell(c: str) -> str:
            return c.replace("|", "·").strip()

        lines = ["| " + " | ".join(esc_cell(c) for c in header) + " |",
                 "| " + " | ".join("---" for _ in header) + " |"]
        for r in body:
            lines.append("| " + " | ".join(esc_cell(c) for c in r) + " |")
        return ["\n".join(lines)]

    def block(self, el) -> list[str]:
        tag = el.tag if isinstance(el.tag, str) else ""
        style = (el.get("style") or "").replace(" ", "").lower()
        cls = el.get("class") or ""

        # 1) 쿠팡 파트너스 스크립트·아이프레임 → partial include
        if tag == "script":
            src = el.get("src") or ""
            txt = el.text or ""
            if "ads-partners.coupang.com" in src:
                return ["__COUPANG_SCRIPT_SRC__"]
            if "PartnersCoupang.G" in txt:
                return ["__COUPANG_SCRIPT__"]
            return []
        if tag == "iframe":
            src = (el.get("src") or "").strip()
            if "coupa.ng" in src:
                return ["<!--include:coupang-sephia-ci4.html-->"]
            return []

        if tag in ("script", "style", "svg", "form", "button", "input", "textarea", "select", "noscript"):
            return []

        if not self.has_text(el) and not self.images_in(el) and tag != "hr":
            return []

        if tag == "hr":
            return ["---"]

        if tag in ("h1", "h2", "h3", "h4"):
            out: list[str] = []
            imgs = self.images_in(el)
            if imgs:
                # 제목 안에 함께 들어간 사진은 figure 로 먼저 꺼낸다
                out.extend(self.image_md(im) for im in imgs)
            txt = norm_text("".join(el.itertext()))
            if txt and similarity(txt, self.title) < 0.75:
                level = 2 if tag in ("h1", "h2") else (3 if tag == "h3" else 4)
                out.append("#" * level + " " + txt)
            return out

        if tag == "p":
            imgs = self.images_in(el)
            plain = norm_text("".join(el.itertext()))
            if imgs and not plain:
                return [self.image_md(im) for im in imgs]
            text = norm_text(self.inline(el))
            if not text:
                return []
            if self.is_full_bold(el) and self.heading_candidate(el, plain):
                return ["### " + plain]
            return [text]

        if tag in ("ul", "ol"):
            out = self.render_list(el, ordered=(tag == "ol"))
            return [out] if out.strip() else []

        if tag == "table":
            return self.render_table(el)

        if tag == "blockquote":
            txt = norm_text(self.inline(el))
            if not txt:
                return []
            return ["> " + txt]

        if tag == "img":
            return [self.image_md(el)]

        if tag == "figure":
            imgs = self.images_in(el)
            if imgs:
                return [self.image_md(im) for im in imgs]
            txt = norm_text(self.inline(el))
            return [txt] if txt else []

        if tag in ("div", "section", "article", "header", "footer", "main", "span"):
            # '이 글 3줄 요약' 상자 → callout
            if "border-left" in style and el.xpath(".//ul/li") and norm_text("".join(el.itertext())) and ("요약" in "".join(el.itertext())):
                title_el = el.xpath(".//b|.//strong")
                head = norm_text("".join(title_el[0].itertext())) if title_el else "요약"
                body = "\n".join(
                    f"- {norm_text(''.join(li.itertext()))}" for li in el.xpath(".//li")
                )
                return [f"::: note {head}\n{body}\n:::"]

            # 안에 블록 요소가 없고 이미지/글자만 있으면 문단으로
            children = [c for c in el if isinstance(c.tag, str)]
            block_tags = {"p", "div", "h1", "h2", "h3", "h4", "ul", "ol", "table", "blockquote", "hr", "section", "article", "figure", "img", "script", "iframe"}
            has_block_child = any((c.tag in block_tags) for c in children)
            imgs = self.images_in(el)
            if imgs and not self.has_text(el):
                return [self.image_md(im) for im in imgs]
            if not has_block_child:
                txt = norm_text(self.inline(el))
                return [txt] if txt else []
            return self.blk_children(el)

        # 그 밖의 태그는 자식을 펼친다
        return self.blk_children(el)

    def blk_children(self, container) -> list[str]:
        out: list[str] = []
        pending_script_src = False
        for child in container:
            if not isinstance(child.tag, str):
                continue
            if child.tag == "script":
                src = child.get("src") or ""
                txt = child.text or ""
                if "ads-partners.coupang.com" in src:
                    pending_script_src = True
                    continue
                if "PartnersCoupang.G" in txt:
                    out.append("<!--include:coupang-drag-carousel.html-->")
                    pending_script_src = False
                    continue
                continue
            blocks = self.block(child)
            out.extend(b for b in blocks if b)
        # 스크립트 src 만 있고 본문 스크립트가 없던 경우(비정상) — 조각 하나로 처리
        if pending_script_src:
            out.append("<!--include:coupang-drag-carousel.html-->")
        return out

    def convert(self, content_html: str) -> str:
        root = LH.fragment_fromstring(content_html, create_parent="div")

        # 위젯·UI 잔여물 제거
        for bad in root.xpath(
            './/*[@id="thread-bottom-container"]|.//*[@aria-hidden="true"]|.//form|.//button|.//input|.//textarea|.//select|.//noscript|.//style|.//svg'
        ):
            bad.drop_tree()

        # 본문에 h2~h4 제목이 있는지 (없으면 굵은 문단을 소제목으로 승격)
        self.allow_bold_heads = not bool(root.xpath(".//h2|.//h3|.//h4"))

        # 이미지 준비 (다운로드 + 로컬 경로)
        self.prepare_images(root)

        blocks = self.blk_children(root)

        # 첫 블록이 제목과 거의 같은 중복 제목이면 지운다
        cleaned: list[str] = []
        for b in blocks:
            if not b.strip():
                continue
            plain = re.sub(r"^#+\s*", "", b).strip()
            if not cleaned and not plain.startswith(("<!--", ":::")) and similarity(plain, self.title) >= 0.75:
                continue
            cleaned.append(b.strip())

        text = "\n\n".join(cleaned)

        # 혹시 남은 위젯 글자(사이트 UI) 정리
        text = text.replace("\u00a0", " ")
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip() + "\n"


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------
def yaml_quote(s: str) -> str:
    s = str(s).replace("\n", " ").strip()
    if "'" in s and '"' not in s:
        return f'"{s}"'
    if '"' in s and "'" not in s:
        return f"'{s}'"
    if '"' in s and "'" in s:
        return '"' + s.replace('"', "＂") + '"'
    return f'"{s}"'


def front_matter(meta: dict) -> str:
    lines = ["---"]
    lines.append(f"title: {yaml_quote(meta['title'])}")
    lines.append(f"date: {meta['date']}")
    if meta.get("updated") and meta["updated"] != meta["date"]:
        lines.append(f"updated: {meta['updated']}")
    lines.append(f"summary: {yaml_quote(meta['summary'])}")
    lines.append("categories: [" + ", ".join(meta["categories"]) + "]")
    lines.append("tags: [" + ", ".join(meta["tags"]) + "]")
    if meta.get("image"):
        lines.append(f'image: "{meta["image"]}"')
    if meta.get("stat"):
        lines.append(f"stat: {yaml_quote(meta['stat'])}")
    if meta.get("stat_label"):
        lines.append(f"stat_label: {yaml_quote(meta['stat_label'])}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Blogger 피드 → posts/*.md 변환")
    parser.add_argument("--no-images", action="store_true", help="이미지 다운로드 건너뛰기(로컬 파일 재사용)")
    args = parser.parse_args()

    feed = json.loads(FEED_PATH.read_text(encoding="utf-8"))
    entries = feed["feed"]["entry"]
    print(f"피드 글 {len(entries)}편")

    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)

    images: dict[str, dict] = {}
    report = {"source": "https://www.n2vana.com/feeds/posts/default?alt=json&max-results=100", "posts": []}
    seen_slugs: set[str] = set()

    for entry in entries:
        title = norm_text(entry["title"]["$t"])
        alt_link = next(l["href"] for l in entry["link"] if l["rel"] == "alternate")
        old_path = urlparse(alt_link).path
        slug = SLUG_BY_PATH.get(old_path)
        if not slug:
            raise SystemExit(f"슬러그 매핑이 없습니다: {alt_link}")
        if slug in seen_slugs:
            raise SystemExit(f"슬러그 중복: {slug}")
        seen_slugs.add(slug)

        date = entry["published"]["$t"][:10]
        updated = entry["updated"]["$t"][:10]
        labels = [c["term"] for c in entry.get("category", [])]
        cats: list[str] = []
        for lb in labels:
            c = CATEGORY_BY_LABEL.get(lb)
            if not c:
                raise SystemExit(f"라벨 매핑 없음: {lb!r} ({title})")
            if c == SPECIES_CAT:
                continue
            if c not in cats:
                cats.append(c)
        if SPECIES_CAT in {CATEGORY_BY_LABEL[lb] for lb in labels}:
            cats.append(SPECIES_CAT)

        summary = SUMMARIES.get(slug)
        if not summary:
            raise SystemExit(f"요약이 없습니다: {slug}")

        conv = Converter(slug, title, {}, not args.no_images, images)
        body_md = conv.convert(entry["content"]["$t"])

        # 대표 이미지 = 본문 첫 이미지
        first_img = next(iter(conv.img_map.values()), "")
        image = first_img if first_img.startswith("/static/") else ""

        stat, stat_label = STATS.get(slug, ("", ""))
        if image:
            stat, stat_label = "", ""
        meta = {
            "title": title,
            "date": date,
            "updated": updated,
            "summary": summary,
            "categories": cats,
            "tags": labels,
            "image": image,
            "stat": stat,
            "stat_label": stat_label,
        }
        md = front_matter(meta) + body_md
        (POSTS_DIR / f"{slug}.md").write_text(md, encoding="utf-8")

        report["posts"].append(
            {
                "slug": slug,
                "title": title,
                "date": date,
                "updated": updated,
                "old_url": alt_link,
                "categories": cats,
                "tags": labels,
                "image": image,
                "body_chars": len(body_md),
                "images": [
                    {"local": v["local"], "source": v["source"], "bytes": v["bytes"]}
                    for v in conv.images.values()
                    if v["local"].startswith(f"/static/assets/images/migrated/{slug}/")
                ],
            }
        )
        print(f"  ✓ {date} {slug}  ({len(body_md):,}자, 이미지 {sum(1 for v in conv.images.values() if v['local'].startswith('/static/assets/images/migrated/' + slug + '/'))}장)")

    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    total_images = sum(len(p["images"]) for p in report["posts"])
    total_bytes = sum(im["bytes"] for p in report["posts"] for im in p["images"])
    print(f"\n완료: 글 {len(report['posts'])}편 → {POSTS_DIR}")
    print(f"이미지 {total_images}장, {total_bytes / 1024 / 1024:.1f}MB → {IMG_DIR}")
    print(f"리포트: {REPORT_PATH}")


if __name__ == "__main__":
    main()
