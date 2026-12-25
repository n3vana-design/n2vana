# 뭐라도 — 실시간 바다·물때·조류 · 낚시·해루질 가이드

무늬오징어·문어·갑오징어·주꾸미 조행기와 장비 이야기를 다루는 정적 낚시 사이트입니다.
서버·데이터베이스 없이 `posts/` 의 마크다운 글을 `build.py` 로 HTML 로 바꿔 `docs/` 에 내보내고,
GitHub Pages(`main` 브랜치 `/docs`)로 배포합니다.

- 미리보기(1단계 시안): https://n3vana-design.github.io/n2vana/
- 기존 블로그스팟 `n2vana.com` 의 두족류 낚시 글 34편을 전부 옮겨와 다시 정리한 사이트입니다.
- 현재 `site.json` 의 `base_url` 은 GitHub Pages 미리보기 주소이고 `cname` 은 비어 있습니다
  (가비아 DNS·`n2vana.com` 도메인은 아직 연결하지 않았습니다).

## 폴더 구조

```
n2vana-site/
├── site.json                 사이트 이름·주소·문의 채널 설정
├── build.py                  정적 사이트 생성기 (파이썬 표준 라이브러리만 사용)
├── posts/                    글 원본 34편 (마크다운 + 머리말)
├── pages/                    소개·개인정보처리방침·문의
├── partials/                 본문에 끼워 넣는 HTML 조각 (쿠팡 파트너스 제휴 상자·스크립트)
├── templates/base.html       공통 뼈대 (머리말·바닥글·메타 태그)
├── static/                   CSS·아이콘·공유 카드·옮겨온 사진
│   ├── style.css             (다크 에디토리얼 매거진 스타일 · Noto Serif KR/Playfair · .affiliate-box · .thumb.is-ghost)
│   ├── og/                   default.png + 카테고리 5장 (1200×630)
│   └── assets/images/
│       ├── migrated/{slug}/  n2vana.com 본문 사진 28장
│       └── affiliate/        제휴 상자용 상품 사진
├── backup/
│   ├── blogger-feed.json     원본 Blogger 피드 백업 (34편 전체)
│   └── conversion-report.json 변환 결과(슬러그·이미지·용량) 기록
├── tools/
│   ├── convert_blogger.py    Blogger 피드 → posts/*.md 변환기
│   └── make_assets.py        아이콘·공유 카드 생성
├── docs/                     생성된 사이트 — 이 폴더를 배포합니다
└── README.md
```

## 빌드

```bash
cd n2vana-site
python3 build.py          # docs/ 새로 생성 + 내부 링크·필수 파일 검사
python3 build.py --serve  # 빌드 후 http://localhost:8000 미리보기
```

빌드는 `docs/` 를 통째로 다시 만듭니다. `docs/` 안의 파일은 직접 고치지 말고
`posts/`·`pages/`·`static/`·`templates/`·`partials/` 를 고친 뒤 다시 빌드하세요.

> GitHub Pages 프로젝트 주소(`/n2vana/`) 같은 하위 경로에 배포되므로, 생성되는 내부 링크는
> 모두 상대 경로여야 합니다. `build.py` 의 검사가 루트 절대 경로(`/...`)가 생기면 빌드를 멈춥니다.

## 카테고리 (기존 블로그스팟 라벨 11개 → 5개 메뉴)

| 새 카테고리 | 기존 라벨 |
| --- | --- |
| 조행기 (`trips`) | 조행기 |
| 채비·노하우 (`tackle`) | 채비·노하우, 장비 관리 |
| 장비 리뷰 (`gear`) | 장비 리뷰 |
| 바다·날씨 (`sea`) | 바다·날씨, 보트 |
| 어종별 노트 (`species`) | 무늬오징어, 피문어, 갑오징어, 주꾸미, 돌문어 |

기존 라벨은 `tags` 로 그대로 남아 있습니다.

## 새 글 추가

`posts/` 에 `YYYY-MM-DD-영문-슬러그.md` 파일을 만들고 맨 위에 머리말을 씁니다.

```markdown
---
title: "글 제목"
date: 2026-12-20
updated: 2026-12-20
summary: "목록과 검색 결과에 나갈 한두 문장 요약"
categories: [조행기, 어종별 노트]
tags: [무늬오징어, 조행기]
image: "/static/assets/images/....jpg"   # 선택 — og:image·목록 썸네일
---
```

### 본문에서 쓸 수 있는 문법

| 문법 | 결과 |
| --- | --- |
| `## 제목` / `### 소제목` | 목차에 자동으로 들어갑니다 |
| `**굵게**`, `*강조*`, `` `코드` `` | 인라인 서식 |
| `[문구](https://...)` | 링크 (같은 폴더 글이면 `슬러그.html`) |
| `![설명](/static/...)` | 사진 figure (설명은 캡션) |
| `| 표 | ... |` | 표 (헤더 구분선 필요) |
| `- 항목` / `1. 항목` | 목록 |
| `> 인용` | 인용문 |
| `::: note 제목` … `:::` | 강조 상자 (`note`, `warn`) |
| `<!--include:파일.html-->` | `partials/` 의 HTML 조각 삽입 |

## 제휴 상품 박스 (tsurinews.jp 스타일)

`static/style.css` 에 `.affiliate-box` 컴포넌트가 들어 있습니다. 본문에 생 HTML 을 못 쓰므로
`partials/` 에 조각을 두고 `<!--include:...-->` 로 끼워 넣습니다.

- `partials/coupang-sephia-ci4.html` — 글 3(시마노 세피아 CI4+ S806ML 리뷰)의 제휴 상품 상자.
  원문 쿠팡 파트너스 링크 `https://coupa.ng/cpX8ib` 와 `[광고]` 고지 문구를 그대로 보존합니다.
- `partials/coupang-drag-carousel.html` — 글 4(드랙와셔 자가정비)의 원문 쿠팡 파트너스 캐러셀 스크립트.

쿠팡 파트너스 링크에는 `target="_blank" rel="sponsored nofollow noopener"` 를 유지하고,
제휴 고지(`[광고] 이 포스팅은 쿠팡 파트너스 활동의 일환으로…`)를 함께 둡니다.

## 기존 글 다시 옮기기

```bash
python3 tools/convert_blogger.py              # backup/blogger-feed.json → posts/*.md + 이미지 다운로드
python3 tools/convert_blogger.py --no-images  # 이미 내려받은 사진 재사용
python3 tools/make_assets.py                  # 아이콘·공유 카드 다시 생성
```

`convert_blogger.py` 는 슬러그·요약·카테고리 매핑 표를 안에 가지고 있습니다.
슬러그는 `날짜-영문-키워드` 형식이라 기존 글 URL(`2026/10/2026-316.html` 등)과 다릅니다.

## 배포 (GitHub Pages)

1. 이 폴더를 `n3vana-design/n2vana` 저장소 `main` 브랜치에 올립니다.
2. 저장소 Settings → Pages → Source: `Deploy from a branch`, Branch `main`, Folder `/docs`.
3. `docs/.nojekyll` 이 있어 Jekyll 처리 없이 그대로 배포됩니다.
4. 나중에 `n2vana.com` 도메인을 연결할 때는 `site.json` 의 `base_url` 을
   `https://www.n2vana.com` 으로, `cname` 을 `"n2vana.com"` 으로 고치고 다시 빌드한 뒤
   가비아 DNS 를 설정합니다. (1단계 시안에서는 DNS 를 건드리지 않습니다.)
5. (선택) `main` 에 푸시할 때마다 `docs/` 를 자동 빌드하려면 `tools/github-actions-build.yml` 파일을
   저장소의 `.github/workflows/build.yml` 로 올리면 됩니다. GitHub App 연결 토큰에는 워크플로 파일
   푸시 권한이 없어서 이 파일은 저장소에 넣지 않고 따로 두었습니다(웹 편집기로 추가).
