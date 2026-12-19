#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""n2vana 사진 없던 19편에 cover(image)와 본문 이미지(도표 또는 실사 사진)를 연결한다.

- build.py 는 frontmatter 의 `image` 를 대표/OG 이미지로 쓴다.
- 본문에는 `![캡션](/static/images/...)` 한 줄을 지정한 위치(앵커 줄 앞)에 끼워 넣는다.
- 이미 같은 이미지가 있으면 건너뛴다(재실행 안전).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "posts"

D = "/static/images/diagrams/"
P = "/static/images/posts/"

# slug -> (cover, [(anchor_line_prefix, src, caption), ...])
PLAN: dict[str, tuple[str, list[tuple[str, str, str]]]] = {
    "2026-07-18-bigfin-octopus-12braid-vs-4braid": (
        D + "2026-07-18-bigfin-octopus-12braid-vs-4braid-diagram.png",
        [
            ("### 12합사와 4합사 비교", D + "2026-07-18-bigfin-octopus-12braid-vs-4braid-diagram.png",
             "12합사와 4합사 비교 도표 — 원사 개수부터 가격까지"),
            ("### 장점 비교", P + "2026-07-18-12braid-01-braid-reel.jpg",
             "스피닝릴 스풀에 감긴 합사 라인"),
        ],
    ),
    "2026-07-20-ekman-transport-guide": (
        D + "2026-07-20-ekman-transport-guide-diagram.png",
        [
            ("## 낚시에 왜 중요한가", D + "2026-07-20-ekman-transport-guide-diagram.png",
             "에크만 수송 원리와 해역별 포인트 도표"),
        ],
    ),
    "2026-07-28-sephia-ci4-s806ml-vs-xr-comparison": (
        P + "2026-07-28-sephia-ci4-vs-xr-01-rod.jpg",
        [
            ("캐스팅 로드 비교", P + "2026-07-28-sephia-ci4-vs-xr-01-rod.jpg",
             "시마노 세피아 CI4+ S806ML 로드와 3000번 스피닝릴을 체결한 모습"),
            ("17 세피아 CI4+ → 21 세피아 XR", D + "2026-07-28-sephia-ci4-s806ml-vs-xr-comparison-diagram.png",
             "세피아 CI4+ S806M과 세피아 XR 86ML 비교 도표"),
        ],
    ),
    "2026-08-05-cephalopod-water-temp-and-tide": (
        D + "2026-08-05-cephalopod-water-temp-and-tide-diagram.png",
        [
            ("## 수온과 물때 비교", D + "2026-08-05-cephalopod-water-temp-and-tide-diagram.png",
             "두족류 어종별 활성 수온·최적 수온·좋은 물때 도표"),
        ],
    ),
    "2026-08-05-cuttlefish-soft-rod-reason": (
        P + "2026-08-05-soft-rod-01-cast.jpg",
        [
            ("## 갑오징어 낚시에 연질대를 사용하는 이유", P + "2026-08-05-soft-rod-01-cast.jpg",
             "바다를 향해 내민 로드와 핑크 베이트릴"),
            ("## 추천 액션", P + "2026-08-05-soft-rod-05-pink-egi.jpg",
             "핑크 다리 에기 — 갑오징어가 에기를 감싸는 입질을 기다린다"),
            ("## 길이 추천", P + "2026-08-05-soft-rod-03-reel.jpg",
             "베이트릴을 체결한 로드를 쥔 모습"),
            ("## 연질대 추천 모델", P + "2026-08-05-soft-rod-04-rod-blank.jpg",
             "선상에서 쓴 로드 블랭크 표기 — BETA 175MT · 1.75m · PE 0.4~1.0"),
            ("이 조합이면 캐스팅 거리와", P + "2026-08-05-soft-rod-02-rod-reel.jpg",
             "로드와 릴을 함께 쥔 손 — 무게 100g 전후가 장시간 낚시에 유리하다"),
        ],
    ),
    "2026-08-05-gangneung-bigfin-squid-short-trip": (
        D + "2026-08-05-gangneung-bigfin-squid-short-trip-diagram.png",
        [
            ("## 밤 9시 30분, 짧은 에깅 출조", D + "2026-08-05-gangneung-bigfin-squid-short-trip-diagram.png",
             "밤 9시 30분 짬낚시 흐름과 배운 점 도표"),
        ],
    ),
    "2026-08-05-incheon-cuttlefish-drag-setting": (
        P + "2026-08-05-drag-setting-01-hit.jpg",
        [
            ("## 산란 갑오징어 드랙 세팅", P + "2026-08-05-drag-setting-01-hit.jpg",
             "핑크 다리 에기를 문 갑오징어 — 산란기에는 바닥에 붙어 버티는 힘이 강하다"),
            ("## 무늬오징어 드랙 세팅", P + "2026-08-05-drag-setting-02-hookset.jpg",
             "갑판 위에 올라온 갑오징어와 핑크 에기 — 바늘을 확실히 박아야 한다"),
            ("특히 먼 거리 캐스팅 후 입질이 들어오면", P + "2026-08-05-drag-setting-03-pink-egi.jpg",
             "바닥을 끌고 온 핑크 다리 에기"),
        ],
    ),
    "2026-08-05-incheon-spawning-cuttlefish-10-secrets": (
        P + "2026-08-05-cuttlefish-10-secrets-01-catch.jpg",
        [
            ("### 1. 바닥을 정확히 읽는다.", P + "2026-08-05-cuttlefish-10-secrets-01-catch.jpg",
             "갑판에 늘어놓은 갑오징어 조과"),
            ("### 8. 산란 수온을 노린다.", P + "2026-08-05-cuttlefish-10-secrets-05-egi-colors.jpg",
             "야마시타 토토슷테 등 여러 색상의 에기"),
            ("### 8. 산란 수온을 노린다.", P + "2026-08-05-cuttlefish-10-secrets-04-pink-egi.jpg",
             "핑크 다리 에기"),
            ("## 인천에서 특히 중요한 요소", P + "2026-08-05-cuttlefish-10-secrets-02-hit-egi.jpg",
             "핑크 에기를 문 채 올라온 갑오징어"),
            ("## 인천에서 특히 중요한 요소", P + "2026-08-05-cuttlefish-10-secrets-03-hit.jpg",
             "에기에 매달린 채 올라온 갑오징어"),
        ],
    ),
    "2026-08-05-reel-spool-salt-removal": (
        D + "2026-08-05-reel-spool-salt-removal-diagram.png",
        [
            ("## 왜 스풀 관리가 중요한가?", D + "2026-08-05-reel-spool-salt-removal-diagram.png",
             "스풀 염분 제거 5단계와 관리 주기 도표"),
            ("## 올바른 염분 제거 방법", P + "2026-08-05-spool-salt-01-spool-inside.jpg",
             "스풀 안쪽 와셔 주변 — 염분과 오염이 쌓이기 쉬운 부분이다"),
            ("## 하지 말아야 할 관리법", P + "2026-08-05-spool-salt-02-reel-detail.jpg",
             "스피닝릴 스풀에 감긴 합사 라인"),
        ],
    ),
    "2026-08-10-ali-octopus-rod-review": (
        P + "2026-08-10-ali-octopus-rod-01-rod.jpg",
        [
            ("## 3만원짜리 로드로 주문진에서 5마리", P + "2026-08-10-ali-octopus-rod-01-rod.jpg",
             "알리에서 찾아본 Leydun Tako EGI-TAKO 170XH — TITAN-TIP X45 블랭크 표기"),
            ("## 예민한데 또 파워가 있다", P + "2026-08-10-ali-octopus-rod-04-on-boat.jpg",
             "배 위에서 바다를 향해 든 로드와 베이트릴"),
            ("## 행사 가격이 문제다", P + "2026-08-10-ali-octopus-rod-02-grip.jpg",
             "Leydun Tako 로드의 릴시트와 그립"),
            ("## 행사 가격이 문제다", P + "2026-08-10-ali-octopus-rod-03-two-rods.jpg",
             "Leydun Tako 로드 두 대"),
        ],
    ),
    "2026-08-10-gangneung-bigfin-octopus-trip-extra": (
        D + "2026-08-10-gangneung-bigfin-octopus-trip-extra-diagram.png",
        [
            ("## 3.5kg부터 1.7kg까지", D + "2026-08-10-gangneung-bigfin-octopus-trip-extra-diagram.png",
             "배 위에서 만난 인연 — 그날의 기록 도표"),
        ],
    ),
    "2026-08-19-gangneung-bigfin-squid-trip-after-typhoon": (
        D + "2026-08-19-gangneung-bigfin-squid-trip-after-typhoon-diagram.png",
        [
            ("### 태풍 후라 기대했던 강릉 무늬오징어 낚시", D + "2026-08-19-gangneung-bigfin-squid-trip-after-typhoon-diagram.png",
             "태풍 후 강릉 무늬오징어 출조 조건과 결과 도표"),
        ],
    ),
    "2026-08-20-gangneung-bigfin-octopus-trip-prep": (
        D + "2026-08-20-gangneung-bigfin-octopus-trip-prep-diagram.png",
        [
            ("### 낚싯대는 두 대", D + "2026-08-20-gangneung-bigfin-octopus-trip-prep-diagram.png",
             "강릉 피문어 출조 준비물과 하루 계획 도표"),
        ],
    ),
    "2026-08-22-gangneung-bigfin-octopus-after-typhoon": (
        D + "2026-08-22-gangneung-bigfin-octopus-after-typhoon-diagram.png",
        [
            ("## 이번 출조의 핵심은 태풍 이후 바다 변화", D + "2026-08-22-gangneung-bigfin-octopus-after-typhoon-diagram.png",
             "태풍 뒤 봉돌 40·50·60·80호 준비와 대응 도표"),
        ],
    ),
    "2026-08-23-gangneung-dorothy-bigfin-octopus-trip": (
        D + "2026-08-23-gangneung-dorothy-bigfin-octopus-trip-diagram.png",
        [
            ("### 4.5kg 피문어로 선내 2등", D + "2026-08-23-gangneung-dorothy-bigfin-octopus-trip-diagram.png",
             "도로시호 피문어 4.5kg 선내 2등과 라인 세팅 도표"),
        ],
    ),
    "2026-08-28-webfoot-octopus-season-preview-2026": (
        P + "2026-08-28-jukkumi-prep-01-egi-case.jpg",
        [
            ("### 2026년 주꾸미 금어기 해제는 언제일까?", P + "2026-08-28-jukkumi-prep-01-egi-case.jpg",
             "에기 케이스를 펼치면 색상·크기별 에기가 한눈에 들어온다"),
            ("### 2. 쇼크리더", P + "2026-08-28-jukkumi-prep-04-braid-reel.jpg",
             "합사가 감긴 스피닝릴 — 오래 쓴 합사는 점검하고 새로 감는다"),
            ("### 봉돌은 하나만 준비하면 안 된다", P + "2026-08-28-jukkumi-prep-02-egi-set.jpg",
             "야마시타 토토슷테 등 여러 색상의 에기"),
            ("### 봉돌은 하나만 준비하면 안 된다", P + "2026-08-28-jukkumi-prep-03-egi-lineup.jpg",
             "핑크·퍼플·오렌지·그린 등 컬러별 에기 진열"),
            ("### 금어기 해제 전 준비물 체크리스트", P + "2026-08-28-jukkumi-prep-05-shop-tools.jpg",
             "낚시용품점의 에기 바늘 교정기와 훅샤프너 — 시즌 전에 채비 도구를 점검해 두자"),
        ],
    ),
    "2026-09-04-windy-jma-sea-weather-widget": (
        D + "2026-09-04-windy-jma-sea-weather-widget-diagram.png",
        [
            ("### 1. 왜 두 개나 걸어놨나", D + "2026-09-04-windy-jma-sea-weather-widget-diagram.png",
             "윈디와 일본해상날씨 위젯 활용법 도표"),
        ],
    ),
    "2026-10-05-spinning-reel-drag-washer-wet-fix": (
        P + "2026-10-05-drag-washer-01-overview.jpg",
        [
            ("## 증상: 이카펀치는 왔는데 챔질이 안 먹힌다", P + "2026-10-05-drag-washer-01-overview.jpg",
             "시마노 세피아와 뱅퀴시, 두 릴을 분해해 와셔를 순서대로 늘어놓은 모습 — 300mm 자"),
            ("### 왜 물이 들어갔나", P + "2026-10-05-drag-washer-02-wet-felt.jpg",
             "물을 먹어 살짝 휘고 가장자리에 보풀이 일어난 펠트 드랙와셔"),
            ("### 왜 물이 들어갔나", P + "2026-10-05-drag-washer-03-felt-in-spool.jpg",
             "스풀 안쪽에서 핀셋으로 끌어올린 젖은 펠트 와셔"),
            ("## 드랙 그리스는 일반 그리스와 다르다", P + "2026-10-05-drag-washer-04-parts-order.jpg",
             "분해한 와셔를 순서대로 늘어놓은 모습 — 꺼낸 순서와 방향이 중요하다"),
            ("## 드랙 그리스는 일반 그리스와 다르다", P + "2026-10-05-drag-washer-05-two-reels.jpg",
             "세피아와 뱅퀴시 두 대의 와셔와 스풀을 나란히 정리한 모습"),
            ("## 정비 준비물 (한 번에 모아뒀다)", P + "2026-10-05-drag-washer-06-spool-inside.jpg",
             "와셔를 꺼낸 스풀 안쪽 모습"),
            ("## 정비 준비물 (한 번에 모아뒀다)", P + "2026-10-05-drag-washer-07-towel-residue.jpg",
             "와셔를 올려둔 키친타올에 배어 나온 물기와 구리스 자국"),
        ],
    ),
    "2026-10-06-shimano-sephia-ci4-s806ml-review": (
        P + "2026-10-06-sephia-ci4-review-01-rod.jpg",
        [
            ("## 내가 사용 중인 무늬오징어 로드, 시마노 세피아 CI4+ S806ML", P + "2026-10-06-sephia-ci4-review-01-rod.jpg",
             "시마노 세피아 CI4+ S806ML 로드와 3000번 스피닝릴"),
            ("### 직접 써보고 느낀 장점", D + "2026-10-06-shimano-sephia-ci4-s806ml-review-diagram.png",
             "세피아 CI4+ S806ML 한눈에 보기 — 8.6ft · 91g · ML"),
        ],
    ),
}


def main() -> None:
    for slug, (cover, items) in PLAN.items():
        path = POSTS / f"{slug}.md"
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---"):
            raise SystemExit(f"{slug}: frontmatter 없음")
        # 1) frontmatter image 추가/갱신
        end = text.find("\n---\n", 4)
        fm, rest = text[:end], text[end:]
        if re.search(r"^image:", fm, re.M):
            fm = re.sub(r"^image:.*$", f'image: "{cover}"', fm, count=1, flags=re.M)
        else:
            fm = fm + f'\nimage: "{cover}"'
        # 2) 본문 삽입
        for anchor, src, caption in items:
            if src in rest:
                continue
            assert "]" not in caption and ")" not in caption, caption
            lines = rest.split("\n")
            hits = [i for i, ln in enumerate(lines) if ln.strip().startswith(anchor)]
            if len(hits) != 1:
                raise SystemExit(f"{slug}: 앵커 '{anchor}' {len(hits)}개 매칭")
            i = hits[0]
            block = ["", f"![{caption}]({src})", ""]
            lines[i:i] = block
            rest = "\n".join(lines)
        path.write_text(fm + rest, encoding="utf-8")
        print(f"OK {slug}  images={rest.count('![')}  cover={cover.split('/')[-1]}")


if __name__ == "__main__":
    main()
