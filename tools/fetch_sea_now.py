#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""실시간 바다 상황(sea-live.html) 데이터 수집 스크립트.

■ 수온·파고·바람·기온: 환경변수 없이 Open-Meteo 공개 API(무료·비상업/비키)로 4권역의
  표층수온·파고·바람·기온·체감온도를 받아 옵니다.
■ 조석·조류: 환경변수 DATA_GO_KR_KEY(공공데이터포털 일반 인증키)가 있을 때만
  국립해양조사원 오픈API에서 조석예보(시계열)·조류예보 최강창낙조 및 전류·
  해수유동 관측소 실측 유향·유속을 받아 옵니다. 키가 없으면 조석·조류 항목은
  비워 두거나(같은 날 기존 값이 있으면 그대로 유지) 페이지가 자료 없음으로 보입니다.
■ 기상특보: 같은 DATA_GO_KR_KEY 로 기상청 기상특보 조회서비스(WthrWrnInfoService)
  특보현황(getPwnStatus)을 받아 4개 권역 대표 해역에 발효 중인 해상 특보 이름을
  regions[].alert 에 넣습니다. 발효 특보가 없으면 "", 조회·해석 실패·키 미설정은 null.

    DATA_GO_KR_KEY=... python3 tools/fetch_sea_now.py
    python3 build.py   # JSON → docs/static/data/sea-now.json 으로 복사되고 초기값에 반영

■ static/data/sea-now.json 스키마 (schema_version 1)
{
  "schema_version": 1,
  "updated_at": "2026-12-25T18:40:00+09:00",   # 이 JSON 을 만든 시각 (ISO 8601, +09:00)
  "source": {
    "name": "Open-Meteo 해양·기상 모델",
    "sst_note": "표층수온·파고: Open-Meteo Marine API (모델 예측값, 관측소 실측 아님)",
    "wind_note": "바람·기온: Open-Meteo Forecast API (10m 풍속, 2m 기온·체감온도)",
    "docs": "https://open-meteo.com/en/docs/marine-weather-api",
    "tide_note": "조석·조류: 국립해양조사원 오픈API(공공데이터포털) 예보",
    "tide_docs": "https://www.data.go.kr/data/15156022/openapi.do"
  },
  "regions": [
    {
      "id": "west",                 # west / east / south / jeju
      "name": "서해·인천/영종",       # 카드에 보이는 권역 이름
      "short": "서해·영종",           # Windy 지역 버튼·좁은 화면용
      "label_en": "WEST",
      "lat": 37.45, "lon": 126.45,  # 대표 좌표 (Open-Meteo 가 격자에 맞춰 스냅한 값)
      "sst_c": 6.7, "wave_m": 0.2, "wind_ms": 5.6, "wind_deg": 194, "wind_dir": "남풍",
      "air_temp_c": -1.2, "feels_like_c": -8.5,   # 현재 기온·체감온도 (℃, 소수 1자리. 모르면 null)
      "time": "2026-12-25T18:00+09:00",
      "alert": "풍랑주의보",         # 기상청 발효 중 해상 특보 이름("강풍주의보·풍랑주의보"). 없으면 "", 확인 못 하면 null
      "daily": [...], "sst_history": [...],
      # ── 조석·조류 (DATA_GO_KR_KEY 있을 때만. 없으면 null/빈 배열) ──
      "tide_station": "소무의도 (DT_0093)",
      "tide_date": "2026-12-25",
      "tide_system": "7물때식",     # west=서해 7물때식, east/south/jeju=8물때식
      "lunar_day": 17,              # 음력 날짜
      "tide_no": 8,                 # 물때 숫자(1~13 또는 1~14). 조금·무시는 null
      "tide_name": "",              # "조금" | "무시" | ""
      "tide_label": "8물",          # 화면에 그대로 쓰는 이름
      "low_tide": ["11:33"],        # 오늘 간조 시각 (1분 조위 시계열에서 찾음)
      "high_tide": ["05:18", "17:54"],
      "tide_flows": [               # 조류예보 지점이 있는 권역(west·south·jeju). [들물1, 썰물1, 들물2, 썰물2]
        { "kn": 1.4, "deg": 41.8, "peak": "01:53" }, null, null, null
      ],
      "flow_station": "인천대교 (16LTC01)",
      "obs_flow": {                 # 서해(west)만. HF레이더 실측(최신 관측 시각)
        "name": "인천항 HF레이더", "time": "16:00", "dir_deg": 81.4, "speed_kn": 1.2,
        "lat": 37.386, "lon": 126.537
      }
    }
  ]
}

값이 없거나 API 호출이 실패하면 해당 값을 null 로 두고, 페이지는 숫자 대신
자료 없음을 보여 줍니다(가짜 숫자 금지).
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "static" / "data" / "sea-now.json"
TZ = ZoneInfo("Asia/Seoul")
TIMEOUT = 30
HISTORY_DAYS = 2  # 최근 3일 수온 차트용: 그제·어제
MARINE_DAYS = 8   # 수온·파고: Open-Meteo Marine API 의 최대 일수
WIND_DAYS = 16    # 바람: Open-Meteo Forecast API 의 최대 일수

# 조석·조류: 공공데이터포털 국립해양조사원 오픈API (자료 출처 표시: 공공누리 제1유형)
TIDE_API = "https://apis.data.go.kr/1192136"
TIDE_TIMEOUT = 15  # 조석 API 응답 대기(초). 2026-12 에 GitHub 러너에서 무응답이 있어 짧게 끊는다
TIDE_ATTEMPTS = 2  # 403/401 은 즉시, 무응답·5xx 는 이 횟수만 재시도
TIDE_POINTS = {
    "west": {"obs_code": "DT_0093", "name": "소무의도"},
    "east": {"obs_code": "SO_0733", "name": "강릉항"},
    "south": {"obs_code": "DT_0014", "name": "통영"},
    "jeju": {"obs_code": "DT_0004", "name": "제주"},
}
# 서해 물때·조류: 서해안은 7물때식(조금 다음 날 '무시'), 동해·남해·제주는 8물때식
TIDE_SYSTEM = {"west": "7물때식", "east": "8물때식", "south": "8물때식", "jeju": "8물때식"}
TIDE_7 = ["7물", "8물", "9물", "10물", "11물", "12물", "13물", "조금", "무시", "1물", "2물", "3물", "4물", "5물", "6물"]
TIDE_8 = ["8물", "9물", "10물", "11물", "12물", "13물", "14물", "조금", "1물", "2물", "3물", "4물", "5물", "6물", "7물"]
# 조류예보 최강창낙조 및 전류(crntFcstFldEbb) 예보지점.
# 국립해양조사원 오픈API 활용가이드(data.go.kr 15156025)의 예보지점 목록에서 권역 대표 좌표에
# 가장 가까운 곳을 골랐다. 동해(강릉) 연안은 이 서비스의 예보지점이 없다(가장 북쪽이 울산신항·해운대).
# → east 는 일부러 비워 두고, 화면은 '조류 관측소 미제공'으로 수치를 비워 둔다.
FLOW_POINTS = {
    "west": {"obs_code": "16LTC01", "name": "인천대교"},
    "south": {"obs_code": "16LTC10", "name": "비진도남측"},
    "jeju": {"obs_code": "02JJ-1", "name": "제주항"},
}
HF_POINT = {"obs_code": "HF_0069", "name": "인천항 HF레이더", "ref_lat": 37.3979, "ref_lon": 126.5486}
# 기상청 기상특보 조회서비스(공공데이터포털 15000415) 특보현황 getPwnStatus.
# 응답 항목: tmFc(발표시각), tmSeq, tmEf(특보발효현황 시각), t6(특보발효현황 내용), t7(예비특보), other.
KMA_WRN_API = "https://apis.data.go.kr/1360000/WthrWrnInfoService"
KMA_WRN_TIMEOUT = 15
KMA_WRN_ATTEMPTS = 2
# 4개 권역 대표 해역(기상청 해상 특보구역명). t6 특보발효현황 문구의 구역 이름과 맞춰 본다.
# t6 에서 '서해중부전해상'·'제주도전해상' 같은 '...전해상'은 그 해상 구역 전체를 뜻하고,
# '서해중부앞바다(충남북부앞바다, 충남남부앞바다)'처럼 괄호가 붙으면 괄호 안 하위 구역만 가리킨다.
REGION_SEA_ZONES = {
    "west": {
        "인천.경기남부앞바다", "인천.경기북부앞바다",
        "서해중부앞바다", "서해중부전해상", "서해중부해상", "서해중부먼바다",
        "서해중부남쪽안쪽먼바다", "서해중부남쪽바깥먼바다",
        "서해중부북쪽안쪽먼바다", "서해중부북쪽바깥먼바다",
        "서해중부안쪽먼바다", "서해중부바깥먼바다",
    },
    "east": {
        "강원북부앞바다", "강원중부앞바다", "강원남부앞바다",
        "동해중부앞바다", "동해중부전해상", "동해중부해상", "동해중부먼바다",
        "동해중부안쪽먼바다", "동해중부바깥먼바다",
    },
    "south": {
        "경남서부남해앞바다", "경남중부남해앞바다", "거제시동부앞바다",
        "전남동부남해앞바다", "전남서부남해앞바다",
        "남해동부앞바다", "남해동부안쪽먼바다", "남해동부바깥먼바다", "남해동부중간먼바다",
        "남해동부먼바다", "남해동부전해상",
        "남해서부앞바다", "남해서부동쪽먼바다", "남해서부서쪽먼바다",
        "남해서부먼바다", "남해서부전해상", "남해전해상",
    },
    "jeju": {
        "제주도북부앞바다", "제주도동부앞바다", "제주도남부앞바다", "제주도서부앞바다",
        "제주도앞바다", "제주도전해상", "제주도해상", "제주도먼바다",
        "제주도남쪽바깥먼바다", "제주도남쪽안쪽먼바다",
        "제주도남동쪽안쪽먼바다", "제주도남서쪽안쪽먼바다",
        "제주도남동쪽바깥먼바다", "제주도남서쪽바깥먼바다",
    },
}
# alert 문자열 안에서 특보 종류를 늘어놓을 순서(출조에 직접 영향을 주는 해상 특보부터)
ALERT_TYPE_ORDER = ["태풍", "폭풍해일", "지진해일", "강풍", "풍랑", "대설", "호우", "안개", "한파", "건조", "폭염", "황사"]
CM_PER_KNOT = 51.444  # 1노트 = 51.444 cm/s
TIDE_KEYS = ("tide_station", "tide_date", "tide_system", "lunar_day", "tide_no", "tide_name", "tide_label",
             "low_tide", "high_tide", "tide_flows", "flow_station", "obs_flow")

REGIONS = [
    {"id": "west", "name": "서해·인천/영종", "short": "서해·영종", "label_en": "WEST", "lat": 37.45, "lon": 126.45},
    {"id": "east", "name": "동해·강릉", "short": "동해·강릉", "label_en": "EAST", "lat": 37.78, "lon": 129.00},
    {"id": "south", "name": "남해·거제/여수", "short": "남해·거제", "label_en": "SOUTH", "lat": 34.75, "lon": 128.35},
    {"id": "jeju", "name": "제주", "short": "제주", "label_en": "JEJU", "lat": 33.50, "lon": 126.53},
]

WIND_DIR_KO = ["북풍", "북동풍", "동풍", "남동풍", "남풍", "남서풍", "서풍", "북서풍"]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (n2vana sea-live fetch)"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
                return json.loads(res.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 — 잠깐 끊긴 것이면 다시 시도
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("unreachable")


def wind_dir_ko(deg: float | None) -> str:
    if deg is None:
        return ""
    idx = int(((deg % 360) + 22.5) // 45) % 8
    return WIND_DIR_KO[idx]


def daily_marine(hourly: dict) -> dict[str, dict]:
    """시간별 수온·파고를 날짜별 평균 수온과 최대 파고로 묶는다. 빠진 시간은 건너뛴다."""
    days: dict[str, dict] = {}
    for key, name in (("sea_surface_temperature", "sst"), ("wave_height", "wave")):
        for t, v in zip(hourly.get("time", []), hourly.get(key, [])):
            if v is not None:
                days.setdefault(t[:10], {}).setdefault(name, []).append(float(v))
    return days


def fetch_region(region: dict, now: dt.datetime) -> dict:
    lat, lon = region["lat"], region["lon"]
    marine_url = (
        "https://marine-api.open-meteo.com/v1/marine?"
        + urllib.parse.urlencode(
            {
                "latitude": lat,
                "longitude": lon,
                "hourly": "sea_surface_temperature,wave_height",
                "timezone": "Asia/Seoul",
                "past_days": HISTORY_DAYS,
                "forecast_days": MARINE_DAYS,
            }
        )
    )
    wind_url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urllib.parse.urlencode(
            {
                "latitude": lat,
                "longitude": lon,
                "current": "wind_speed_10m,wind_direction_10m,temperature_2m,apparent_temperature",
                "daily": "wind_speed_10m_max",
                "forecast_days": WIND_DAYS,
                "timezone": "Asia/Seoul",
            }
        )
    )
    out = dict(region)
    out.update({"sst_c": None, "wave_m": None, "wind_ms": None, "wind_deg": None, "wind_dir": "",
                "air_temp_c": None, "feels_like_c": None, "time": "", "alert": None})
    today = now.date()
    dates = [(today + dt.timedelta(days=i)).isoformat() for i in range(max(MARINE_DAYS, WIND_DAYS))]
    daily = {d: {"date": d, "sst_c": None, "wave_max_m": None, "wind_max_ms": None} for d in dates}
    out["daily"] = list(daily.values())
    past = [(today - dt.timedelta(days=i)).isoformat() for i in range(HISTORY_DAYS, -1, -1)]
    history = {d: {"date": d, "sst_c": None} for d in past}
    out["sst_history"] = list(history.values())
    try:
        marine = fetch_json(marine_url)
        hourly = marine.get("hourly", {})
        times = hourly.get("time", [])
        for d, v in daily_marine(hourly).items():
            if d in history and v.get("sst"):
                history[d]["sst_c"] = round(sum(v["sst"]) / len(v["sst"]), 1)
            if d in daily:
                if v.get("sst"):
                    daily[d]["sst_c"] = round(sum(v["sst"]) / len(v["sst"]), 1)
                if v.get("wave"):
                    daily[d]["wave_max_m"] = round(max(v["wave"]), 2)
        sst = hourly.get("sea_surface_temperature", [])
        wave = hourly.get("wave_height", [])
        if times:
            target = now.strftime("%Y-%m-%dT%H:00")
            if target in times:
                i = times.index(target)
            else:
                i = min(
                    range(len(times)),
                    key=lambda j: abs(
                        dt.datetime.fromisoformat(times[j]) - now.replace(tzinfo=None)
                    ),
                )
            if i < len(sst) and sst[i] is not None:
                out["sst_c"] = round(float(sst[i]), 1)
            if i < len(wave) and wave[i] is not None:
                out["wave_m"] = round(float(wave[i]), 2)
            if times[i]:
                out["time"] = times[i] + ":00+09:00"
            if marine.get("latitude") is not None:
                out["lat"] = round(float(marine["latitude"]), 3)
            if marine.get("longitude") is not None:
                out["lon"] = round(float(marine["longitude"]), 3)
    except Exception as exc:  # noqa: BLE001 — 실패 시 null 로 두고 페이지는 링크만 표시
        print(f"[warn] marine {region['id']}: {exc}", file=sys.stderr)
    try:
        wind = fetch_json(wind_url)
        cur = wind.get("current", {})
        if cur.get("wind_speed_10m") is not None:
            out["wind_ms"] = round(float(cur["wind_speed_10m"]) / 3.6, 1)
        if cur.get("wind_direction_10m") is not None:
            deg = round(float(cur["wind_direction_10m"]))
            out["wind_deg"] = deg
            out["wind_dir"] = wind_dir_ko(deg)
        if cur.get("temperature_2m") is not None:
            out["air_temp_c"] = round(float(cur["temperature_2m"]), 1)
        if cur.get("apparent_temperature") is not None:
            out["feels_like_c"] = round(float(cur["apparent_temperature"]), 1)
        wd = wind.get("daily", {})
        for d, v in zip(wd.get("time", []), wd.get("wind_speed_10m_max", [])):
            if d in daily and v is not None:
                daily[d]["wind_max_ms"] = round(float(v) / 3.6, 1)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] wind {region['id']}: {exc}", file=sys.stderr)
    return out


# ─────────────────────────── 조석·조류 (국립해양조사원) ───────────────────────────

def tide_get(service: str, op: str, params: dict, key: str) -> tuple[list[dict], int]:
    """국립해양조사원 오픈API 한 페이지. (items, totalCount) 를 돌려준다. 일시적인 504 는 다시 시도."""
    q = dict(params)
    q.update({"serviceKey": key, "type": "json"})
    url = f"{TIDE_API}/{service}/{op}?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (n2vana sea-live fetch)"})
    last: Exception | None = None
    for attempt in range(TIDE_ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=TIDE_TIMEOUT) as res:
                data = json.loads(res.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            # 401/403 은 재시도해도 같으니 바로 알리고, 응답 본문의 오류 코드를 남긴다(키 값은 출력하지 않음)
            detail = ""
            try:
                body = json.loads(exc.read().decode("utf-8", "replace"))
                hdr = (body.get("OpenAPI_ServiceResponse") or {}).get("cmmMsgHeader") or {}
                detail = f" {hdr.get('errMsg', '')} (코드 {hdr.get('returnReasonCode', '')}) {hdr.get('returnAuthMsg', '')}".rstrip()
            except Exception:  # noqa: BLE001
                pass
            last = exc
            if exc.code in (400, 401, 403) or attempt == TIDE_ATTEMPTS - 1:
                raise RuntimeError(f"HTTP {exc.code}{detail}") from exc
            time.sleep(2 + 3 * attempt)
        except Exception as exc:  # noqa: BLE001 — 504 Gateway Timeout 등은 잠시 뒤 다시
            last = exc
            if attempt == TIDE_ATTEMPTS - 1:
                raise
            time.sleep(2 + 3 * attempt)
    else:  # pragma: no cover
        raise RuntimeError(f"tide api failed: {last}")
    head = data.get("header") or {}
    code = head.get("resultCode")
    if code != "00":
        if code == "03":  # NODATA
            return [], 0
        raise RuntimeError(f"{service}: {code} {head.get('resultMsg')}")
    body = data.get("body") or {}
    items = (body.get("items") or {}).get("item", [])
    if isinstance(items, dict):
        items = [items]
    try:
        total = int(body.get("totalCount") or len(items))
    except (TypeError, ValueError):
        total = len(items)
    return items or [], total


def fetch_tide_series(obs_code: str, date_compact: str, key: str) -> list[tuple[str, float]]:
    """하루 1분 간격 조위(cm) 시계열 → [(HH:MM, cm), …]. 최대 1440행이라 300행씩 나눠 받는다."""
    iso = f"{date_compact[:4]}-{date_compact[4:6]}-{date_compact[6:]}"
    rows: list[dict] = []
    total = None
    for page in range(1, 8):
        items, total = tide_get("tideFcstTime", "GetTideFcstTimeApiService", {
            "obsCode": obs_code, "reqDate": date_compact, "min": 1,
            "numOfRows": 300, "pageNo": page, "include": "predcDt,tdlvHgt",
        }, key)
        rows.extend(items)
        if total is not None and len(rows) >= total:
            break
        if not items:
            break
    out: list[tuple[str, float]] = []
    for r in rows:
        t = str(r.get("predcDt") or "")
        if not t.startswith(iso):
            continue
        try:
            v = float(r.get("tdlvHgt"))
        except (TypeError, ValueError):
            continue
        out.append((t[11:16], v))
    out.sort()
    return out


def find_extrema(series: list[tuple[str, float]], window: int = 60, prominence: float = 6.0,
                 smooth: int = 15) -> list[dict]:
    """조위 시계열에서 고조·저조를 찾는다.

    동해처럼 조차가 작은 지점은 1분 값이 0.01cm 단위로 계단처럼 끊겨 있어서
    ±15분 이동평균으로 누른 뒤 ±60분 구간의 최소·최대만 후보로 삼고,
    앞 극값과의 차이(prominence, cm)가 작은 후보는 버린다. 양 끝(00:00·23:59)은 제외.
    """
    n = len(series)
    if n < 3:
        return []
    v = [p[1] for p in series]
    sm: list[float] = []
    for i in range(n):
        a = max(0, i - smooth)
        b = min(n, i + smooth + 1)
        sm.append(sum(v[a:b]) / (b - a))
    cand: list[tuple[int, str]] = []
    for i in range(1, n - 1):
        a = max(0, i - window)
        b = min(n, i + window + 1)
        seg = sm[a:b]
        if sm[i] <= min(seg) + 1e-9:
            cand.append((i, "저"))
        elif sm[i] >= max(seg) - 1e-9:
            cand.append((i, "고"))
    merged: list[tuple[int, str]] = []
    for i, t in cand:
        if merged and merged[-1][1] == t:
            pi = merged[-1][0]
            if (t == "저" and sm[i] < sm[pi]) or (t == "고" and sm[i] > sm[pi]):
                merged[-1] = (i, t)
        else:
            merged.append((i, t))
    res: list[tuple[int, str]] = []
    for i, t in merged:
        if res and res[-1][1] == t:
            continue
        if res:
            j, pt = res[-1]
            if pt == "저" and sm[i] - sm[j] < prominence:
                continue
            if pt == "고" and sm[j] - sm[i] < prominence:
                continue
        res.append((i, t))
    return [{"type": t, "time": series[i][0], "cm": round(series[i][1], 1)} for i, t in res]


def _new_moon_jde(k: int) -> float:
    """Meeus 『Astronomical Algorithms』 49장 삭(신월) 시각(JDE). 1900~2100년대에 1분 안팎 정확."""
    T = k / 1236.85
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * T ** 2 - 0.000000150 * T ** 3
           + 0.00000000073 * T ** 4)
    E = 1 - 0.002516 * T - 0.0000074 * T ** 2
    M = math.radians((2.5534 + 29.10535670 * k - 0.0000014 * T ** 2 - 0.00000011 * T ** 3) % 360)
    Mp = math.radians((201.5643 + 385.81693528 * k + 0.0107582 * T ** 2 + 0.00001238 * T ** 3
                       - 0.000000058 * T ** 4) % 360)
    F = math.radians((160.7108 + 390.67050284 * k - 0.0016118 * T ** 2 - 0.00000227 * T ** 3
                      + 0.000000011 * T ** 4) % 360)
    Om = math.radians((124.7746 - 1.56375588 * k + 0.0020672 * T ** 2 + 0.00000215 * T ** 3) % 360)
    c = (-0.40720 * math.sin(Mp) + 0.17241 * E * math.sin(M) + 0.01608 * math.sin(2 * Mp)
         + 0.01039 * math.sin(2 * F) + 0.00739 * E * math.sin(Mp - M) - 0.00514 * E * math.sin(Mp + M)
         + 0.00208 * E * E * math.sin(2 * M) - 0.00111 * math.sin(Mp - 2 * F) - 0.00057 * math.sin(Mp + 2 * F)
         + 0.00056 * E * math.sin(2 * Mp + M) - 0.00042 * math.sin(3 * Mp) + 0.00042 * E * math.sin(M + 2 * F)
         + 0.00038 * E * math.sin(M - 2 * F) - 0.00024 * E * math.sin(2 * Mp - M) - 0.00017 * math.sin(Om)
         - 0.00007 * math.sin(Mp + 2 * M) + 0.00004 * math.sin(2 * Mp - 2 * F) + 0.00004 * math.sin(3 * M)
         + 0.00003 * math.sin(Mp + M - 2 * F) + 0.00003 * math.sin(2 * Mp + 2 * F)
         - 0.00003 * math.sin(Mp + M + 2 * F) + 0.00003 * math.sin(Mp - M + 2 * F)
         - 0.00002 * math.sin(Mp - M - 2 * F) - 0.00002 * math.sin(3 * Mp + M) + 0.00002 * math.sin(4 * Mp))
    return jde + c


def new_moon_kst_date(k: int) -> dt.date:
    """삭이 드는 한국 날짜. 그날을 음력 1일로 센다."""
    jd_utc = _new_moon_jde(k) - 69.184 / 86400.0  # TT → UT (ΔT 2026년 무렵 ≈ 69초)
    ts = (jd_utc - 2440587.5) * 86400.0
    return (dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc) + dt.timedelta(hours=9)).date()


def lunar_day(day: dt.date) -> int:
    """양력 날짜 → 음력 날짜(1~30). 음력 달 길이는 삭(신월) 사이 날짜 차이로 정한다."""
    k0 = int((day.year + (day.month - 0.5) / 12 - 2000) * 12.3685) - 2
    last: dt.date | None = None
    for k in range(k0, k0 + 7):
        nm = new_moon_kst_date(k)
        if nm <= day:
            last = nm
        else:
            break
    if last is None:
        raise RuntimeError("new moon not found")
    return (day - last).days + 1


def tide_day(day: dt.date, system: str) -> dict:
    """음력 날짜로 물때를 정한다.
    서해 7물때식: 음력 8·23일 조금, 9·24일 무시, 10·25일부터 1물 … 7·22일 13물.
    동해·남해·제주 8물때식: 음력 8·23일 조금, 9·24일부터 1물 … 7·22일 14물."""
    ld = lunar_day(day)
    label = (TIDE_7 if system == "7물때식" else TIDE_8)[(ld - 1) % 15]
    if label in ("조금", "무시"):
        return {"lunar_day": ld, "tide_no": None, "tide_name": label, "tide_label": label}
    return {"lunar_day": ld, "tide_no": int(label.replace("물", "")), "tide_name": "", "tide_label": label}


def _ebb_page(obs_code: str, page: int, key: str) -> tuple[list[dict], int]:
    return tide_get("crntFcstFldEbb", "GetCrntFcstFldEbbApiService", {
        "obsCode": obs_code, "numOfRows": 300, "pageNo": page,
    }, key)


def fetch_ebb_day(obs_code: str, iso: str, key: str) -> list[dict]:
    """조류예보 최강창낙조 및 전류에서 특정 날짜의 항목만 꺼낸다.
    응답이 날짜순으로 수천 건이라 페이지를 이분 탐색해 그날이 있는 쪽을 찾는다."""
    items, total = _ebb_page(obs_code, 1, key)
    if not items:
        return []
    pages = max(1, math.ceil(total / 300))
    lo, hi = 1, pages
    hit: tuple[int, list[dict]] | None = None
    while lo <= hi:
        mid = (lo + hi) // 2
        its = items if mid == 1 else _ebb_page(obs_code, mid, key)[0]
        if not its:
            hi = mid - 1
            continue
        a, b = str(its[0].get("predcDt", ""))[:10], str(its[-1].get("predcDt", ""))[:10]
        if iso < a:
            hi = mid - 1
        elif iso > b:
            lo = mid + 1
        else:
            hit = (mid, its)
            break
    if not hit:
        return []
    pg, its = hit
    res = [x for x in its if str(x.get("predcDt", ""))[:10] == iso]
    if pg > 1:
        res = [x for x in _ebb_page(obs_code, pg - 1, key)[0] if str(x.get("predcDt", ""))[:10] == iso] + res
    if pg < pages:
        res += [x for x in _ebb_page(obs_code, pg + 1, key)[0] if str(x.get("predcDt", ""))[:10] == iso]
    res.sort(key=lambda x: str(x.get("predcDt", "")))
    return res


def build_tide_flows(items: list[dict], series: list[tuple[str, float]]) -> list[dict | None]:
    """오늘의 최강 유속 항목(창조·낙조)을 [들물1, 썰물1, 들물2, 썰물2] 자리에 넣는다.
    들어오는지(들물) 빠지는지(썰물)는 같은 날 조위가 오르는 중인지 내리는 중인지로 가른다.
    유속 0 인 항목(전류 시각)은 최강 유속이 아니므로 뺀다."""
    vals = {t: v for t, v in series}
    order = [t for t, _ in series]
    idx = {t: i for i, t in enumerate(order)}

    def trend(hm: str) -> int:
        if hm not in idx:
            return 0
        i = idx[hm]
        a = vals[order[max(0, i - 10)]]
        b = vals[order[min(len(order) - 1, i + 10)]]
        return 1 if b > a else -1 if b < a else 0

    floods: list[dict] = []
    ebbs: list[dict] = []
    for it in items:
        try:
            crsp = float(it.get("crsp"))
            crdir = float(it.get("crdir"))
        except (TypeError, ValueError):
            continue
        if crsp <= 0:
            continue
        hm = str(it.get("predcDt", ""))[11:16]
        entry = {"kn": round(crsp / CM_PER_KNOT, 1), "deg": round(crdir, 1), "peak": hm}
        tr = trend(hm)
        if tr > 0:
            floods.append(entry)
        elif tr < 0:
            ebbs.append(entry)
    slots = [floods[0] if len(floods) > 0 else None, ebbs[0] if len(ebbs) > 0 else None,
             floods[1] if len(floods) > 1 else None, ebbs[1] if len(ebbs) > 1 else None]
    return slots if any(slots) else []


def fetch_obs_flow(point: dict, key: str) -> dict | None:
    """해수유동(HF레이더) 관측소 실측 표층 유향·유속. 가장 최근 관측 시각 자료 중
    기준 좌표(인천대교)와 가장 가까운 격자점 하나를 고른다."""
    rows: list[dict] = []
    total = None
    for page in range(1, 5):
        items, total = tide_get("hfCurrent", "GetHFCurrentApiService", {
            "obsCode": point["obs_code"], "numOfRows": 300, "pageNo": page,
        }, key)
        rows.extend(items)
        if total is not None and len(rows) >= total:
            break
        if not items:
            break
    if not rows:
        return None
    latest = max(str(x.get("obsrvnDt", "")) for x in rows)
    ok = []
    for x in rows:
        if str(x.get("obsrvnDt", "")) != latest:
            continue
        try:
            ok.append((float(x["lat"]), float(x["lot"]), float(x["crdir"]), float(x["crsp"])))
        except (KeyError, TypeError, ValueError):
            continue
    if not ok:
        return None
    kx = math.cos(math.radians(point["ref_lat"]))
    lat, lon, deg, spd = min(ok, key=lambda p: (p[0] - point["ref_lat"]) ** 2 + ((p[1] - point["ref_lon"]) * kx) ** 2)
    return {
        "name": point["name"], "time": latest[11:16],
        "dir_deg": round(deg, 1), "speed_kn": round(spd / CM_PER_KNOT, 1),
        "lat": round(lat, 3), "lon": round(lon, 3),
    }


def _norm_zone(name: str) -> str:
    """특보구역 이름 비교용: 공백을 지우고 가운뎃점 종류를 '.' 로 맞춘다."""
    s = re.sub(r"\s+", "", name)
    return s.translate(str.maketrans({"·": ".", "ㆍ": ".", "․": ".", "•": "."}))


def _split_areas(seg: str) -> list[str]:
    """괄호 안 쉼표는 구역 이름의 일부이므로 괄호 밖 쉼표로만 나눈다."""
    out: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in seg:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch in ",，" and depth == 0:
            out.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return [x.strip() for x in out if x.strip()]


def _expand_area(token: str) -> list[str]:
    """'상위구역(하위1, 하위2)' 토큰은 괄호 안 하위 구역들로 펼친다."""
    t = token.strip().strip(".")
    if not t or "..." in t or "…" in t:
        return []
    m = re.match(r"^(.+?)\((.+)\)$", t)
    if m:
        return [_norm_zone(x) for x in _split_areas(m.group(2)) if x]
    return [_norm_zone(t)]


def parse_wrn_status(t6: str) -> dict[str, str] | None:
    """기상청 특보발효현황(t6) 문구에서 4개 권역별 발효 특보 이름을 뽑는다.
    같은 종류가 주의보·경보로 섞이면 더 센 쪽(경보) 하나만 남긴다.
    발효 특보가 없다는 문구면 모두 "", 해석할 수 없는 문구면 None(미확인)."""
    text = (t6 or "").strip()
    for marker in ("<특정관리해역", "<참고사항", "<예비특보"):
        if marker in text:
            text = text.split(marker, 1)[0].strip()
    hits = list(re.finditer(r"([가-힣]{2,8}(?:주의보|경보))\s*:\s*", text))
    if not hits:
        compact = re.sub(r"\s+", "", text)
        if not compact or "없음" in compact or not re.search(r"주의보|경보", compact):
            return {rid: "" for rid in REGION_SEA_ZONES}
        return None
    zones = {rid: {_norm_zone(z) for z in zs} for rid, zs in REGION_SEA_ZONES.items()}
    found: dict[str, dict[str, int]] = {rid: {} for rid in REGION_SEA_ZONES}
    for i, m in enumerate(hits):
        name = m.group(1)
        end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        seg = text[m.end():end].strip()
        seg = re.sub(r"o\s*$", "", seg).strip()  # 줄바꿈 없이 붙어 온 다음 항목 머리글 'o'
        if name.endswith("경보"):
            kind, level = name[:-2], 2
        elif name.endswith("주의보"):
            kind, level = name[:-3], 1
        else:
            continue
        for token in _split_areas(seg):
            for z in _expand_area(token):
                for rid, zset in zones.items():
                    if z in zset:
                        found[rid][kind] = max(found[rid].get(kind, 0), level)
    out: dict[str, str] = {}
    for rid, kinds in found.items():
        ordered = sorted(kinds.items(), key=lambda kv: ALERT_TYPE_ORDER.index(kv[0]) if kv[0] in ALERT_TYPE_ORDER else 99)
        out[rid] = "·".join(f"{k}{'경보' if lv == 2 else '주의보'}" for k, lv in ordered)
    return out


def fetch_wrn_status(key: str) -> dict:
    """기상청 특보현황(getPwnStatus)의 가장 최근 항목을 돌려준다. 실패하면 RuntimeError."""
    q = {"serviceKey": key, "dataType": "JSON", "pageNo": 1, "numOfRows": 10}
    url = f"{KMA_WRN_API}/getPwnStatus?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (n2vana sea-live fetch)"})
    data = None
    for attempt in range(KMA_WRN_ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=KMA_WRN_TIMEOUT) as res:
                raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                # dataType=JSON 인데도 게이트웨이가 XML 오류 봉투를 돌려주는 경우가 있다
                code = re.search(r"<returnReasonCode>([^<]+)</returnReasonCode>", raw)
                msg = re.search(r"<returnAuthMsg>([^<]+)</returnAuthMsg>", raw) or re.search(r"<errMsg>([^<]+)</errMsg>", raw)
                if code:
                    raise RuntimeError(f"gateway {code.group(1).strip()} {msg.group(1).strip() if msg else ''}".strip())
                raise RuntimeError(f"JSON 아님 ({len(raw)}자)")
            break
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                body = json.loads(exc.read().decode("utf-8", "replace"))
                hdr = (body.get("OpenAPI_ServiceResponse") or {}).get("cmmMsgHeader") or {}
                detail = f" {hdr.get('returnReasonCode', '')} {hdr.get('returnAuthMsg', '') or hdr.get('errMsg', '')}".rstrip()
            except Exception:  # noqa: BLE001
                pass
            if exc.code in (400, 401, 403) or attempt == KMA_WRN_ATTEMPTS - 1:
                raise RuntimeError(f"HTTP {exc.code}{detail}") from exc
            time.sleep(2 + 3 * attempt)
        except RuntimeError:
            raise
        except Exception as exc:  # noqa: BLE001 — 연결 끊김·시간 초과는 한 번 더
            if attempt == KMA_WRN_ATTEMPTS - 1:
                raise RuntimeError(f"{type(exc).__name__}") from exc
            time.sleep(2 + 3 * attempt)
    if not isinstance(data, dict):
        raise RuntimeError("응답 형식 이상")
    if data.get("OpenAPI_ServiceResponse"):  # 게이트웨이 오류 봉투(HTTP 200 으로 올 때도 있음)
        hdr = (data["OpenAPI_ServiceResponse"] or {}).get("cmmMsgHeader") or {}
        raise RuntimeError(f"gateway {hdr.get('returnReasonCode', '?')} {hdr.get('returnAuthMsg', '') or hdr.get('errMsg', '')}".strip())
    resp = data.get("response") or {}
    head = resp.get("header") or {}
    code = str(head.get("resultCode", "")).strip()
    if code == "03":  # NODATA → 발효 중인 특보 없음
        return {"t6": "", "tmFc": "", "tmSeq": "", "tmEf": ""}
    if code != "00":
        raise RuntimeError(f"resultCode {code} {head.get('resultMsg', '')}".strip())
    body = resp.get("body") or {}
    items = (body.get("items") or {}).get("item") or []
    if isinstance(items, dict):
        items = [items]
    items = [x for x in items if isinstance(x, dict)]
    if not items:
        return {"t6": "", "tmFc": "", "tmSeq": "", "tmEf": ""}
    latest = max(items, key=lambda x: (str(x.get("tmFc") or ""), str(x.get("tmSeq") or "")))
    return {"t6": str(latest.get("t6") or ""), "tmFc": str(latest.get("tmFc") or ""),
            "tmSeq": str(latest.get("tmSeq") or ""), "tmEf": str(latest.get("tmEf") or "")}


def collect_alerts(key: str) -> dict[str, str | None]:
    """4개 권역 alert 값. 조회·해석 실패 시 모든 권역 None("" = 특보 없음과 구분)."""
    none_all = {rid: None for rid in REGION_SEA_ZONES}
    try:
        st = fetch_wrn_status(key)
        alerts = parse_wrn_status(st["t6"])
        if alerts is None:
            print(f"[warn] kma alert: t6 문구를 해석하지 못했습니다 (tmFc {st.get('tmFc', '')}, {len(st['t6'])}자)", file=sys.stderr)
            return none_all
        print(f"[info] kma alert: 발표 {st.get('tmFc') or '-'} (tmSeq {st.get('tmSeq') or '-'}) → "
              + ", ".join(f"{rid}={'없음' if not alerts.get(rid) else alerts[rid]}" for rid in REGION_SEA_ZONES), file=sys.stderr)
        return {rid: alerts.get(rid, "") for rid in REGION_SEA_ZONES}
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] kma alert: {exc}", file=sys.stderr)
        return none_all


def collect_tides(now: dt.datetime, key: str) -> dict[str, dict]:
    """4권역 조석(물때·간조·고조)과 조류예보 지점이 있는 권역의 조류·서해 실측 유속을
    모아 region id 별 dict 로 돌려준다. 권역 하나가 실패해도 나머지는 채운다."""
    today = now.date()
    iso = today.isoformat()
    compact = today.strftime("%Y%m%d")
    out: dict[str, dict] = {}
    series_by_region: dict[str, list[tuple[str, float]]] = {}
    for region in REGIONS:
        rid = region["id"]
        pt = TIDE_POINTS[rid]
        info: dict = {
            "tide_station": f"{pt['name']} ({pt['obs_code']})",
            "tide_date": iso,
            "tide_system": TIDE_SYSTEM[rid],
            **tide_day(today, TIDE_SYSTEM[rid]),
            "low_tide": [], "high_tide": [],
        }
        try:
            series = fetch_tide_series(pt["obs_code"], compact, key)
            series_by_region[rid] = series
            ext = find_extrema(series)
            info["low_tide"] = [e["time"] for e in ext if e["type"] == "저"]
            info["high_tide"] = [e["time"] for e in ext if e["type"] == "고"]
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] tide {rid}: {exc}", file=sys.stderr)
        out[rid] = info
    # 조류예보 지점이 있는 권역만 최강창낙조 및 전류를 받아 들물·썰물 자리에 넣는다
    for rid, point in FLOW_POINTS.items():
        series = series_by_region.get(rid) or []
        if not series:
            print(f"[warn] flow {rid}: 조위 시계열이 없어 들물·썰물을 가르지 못해 건너뜁니다", file=sys.stderr)
            continue
        try:
            # GitHub Actions 러너에서는 data.go.kr 이 간간이 연결을 끊어('Remote end closed connection') 최강창낙조만
            # 통째로 빠지는 날이 있다. 조류예보는 권역마다 이 호출 하나로 끝나므로 한 번 더 시도한다.
            ebb_items = []
            for attempt in range(2):
                try:
                    ebb_items = fetch_ebb_day(point["obs_code"], iso, key)
                    break
                except Exception:
                    if attempt == 1:
                        raise
                    time.sleep(3)
            if not ebb_items:
                print(f"[warn] flow {rid}: 오늘 최강창낙조 자료 없음 ({point['obs_code']})", file=sys.stderr)
                continue
            flows = build_tide_flows(ebb_items, series)
            if flows:
                out[rid]["tide_flows"] = flows
                out[rid]["flow_station"] = f"{point['name']} ({point['obs_code']})"
            else:
                print(f"[warn] flow {rid}: 최강유속 자료에서 들물·썰물 구간을 찾지 못했습니다", file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] flow {rid}: {exc}", file=sys.stderr)
    try:
        obs = fetch_obs_flow(HF_POINT, key)
        if obs:
            out["west"]["obs_flow"] = obs
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] hfCurrent: {exc}", file=sys.stderr)
    return out


def carried_tides(today_iso: str) -> dict[str, dict]:
    """키가 없을 때: 기존 sea-now.json 에 오늘 날짜 조석 값이 남아 있으면 그대로 이어 쓴다."""
    out: dict[str, dict] = {}
    try:
        prev = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return out
    for r in prev.get("regions", []) or []:
        if r.get("tide_date") == today_iso:
            out[r.get("id", "")] = {k: r.get(k) for k in TIDE_KEYS if k in r}
    return out


def main() -> None:
    now = dt.datetime.now(TZ).replace(microsecond=0)
    regions = [fetch_region(r, now) for r in REGIONS]
    if all(r["sst_c"] is None and r["wave_m"] is None and r["wind_ms"] is None for r in regions):
        # 전부 실패했는데 저장하면 빈 값에 새 시각이 찍힌다. 기존 파일을 그대로 두고 실패로 끝낸다.
        raise SystemExit("[error] 네 권역 값을 하나도 받지 못해 sea-now.json 을 바꾸지 않았습니다.")
    key = (os.environ.get("DATA_GO_KR_KEY") or "").strip()
    if key:
        # 키 값은 출력하지 않고 형식만 요약한다(Secret 오타·줄바꿈 진단용)
        hexn = sum(c in "0123456789abcdefABCDEF" for c in key)
        ws = sum(c.isspace() for c in key)
        pct = key.count("%")
        other = len(key) - hexn - ws - pct
        print(f"[info] DATA_GO_KR_KEY 설정됨 (길이 {len(key)}자, 16진수 {hexn}자, 공백·줄바꿈 {ws}개, "
              f"% {pct}개, 그 밖 {other}자)", file=sys.stderr)
        if len(key) != 64 or hexn != len(key):
            print("[warn] DATA_GO_KR_KEY 가 data.go.kr 일반 인증키 형식(64자 16진수)과 다릅니다. "
                  "GitHub Secret 값을 다시 확인해 주세요.", file=sys.stderr)
        tides = collect_tides(now, key)
        # API 가 일부/전체 실패해 빈칸이 생기면 같은 날짜의 기존 조석·조류 값으로 메운다
        for rid, old in carried_tides(now.date().isoformat()).items():
            cur = tides.setdefault(rid, {})
            for k, v in old.items():
                if cur.get(k) in (None, [], {}) and v not in (None, [], {}):
                    cur[k] = v
        alerts = collect_alerts(key)
    else:
        print("[info] DATA_GO_KR_KEY 없음 → 조석·조류는 건너뛰고(오늘 날짜 기존 값 있으면 유지) 수온·파고·바람만 갱신합니다.", file=sys.stderr)
        tides = carried_tides(now.date().isoformat())
        alerts = {r["id"]: None for r in REGIONS}
    for r in regions:
        r.update(tides.get(r["id"], {}))
        r["alert"] = alerts.get(r["id"])
    data = {
        "schema_version": 1,
        "updated_at": now.isoformat(),
        "source": {
            "name": "Open-Meteo 해양·기상 모델",
            "sst_note": "표층수온·파고: Open-Meteo Marine API (모델 예측값, 관측소 실측 아님)",
            "wind_note": "바람·기온: Open-Meteo Forecast API (10m 풍속, 2m 기온·체감온도)",
            "docs": "https://open-meteo.com/en/docs/marine-weather-api",
            "tide_note": "조석·조류: 국립해양조사원 오픈API(공공데이터포털) 조석예보(시계열)·조류예보 최강창낙조 및 전류·해수유동 관측소 실측 유향·유속",
            "tide_docs": "https://www.data.go.kr/data/15156022/openapi.do",
            "alert_note": "기상특보: 기상청 기상특보 조회서비스(공공데이터포털) 특보현황 getPwnStatus — 권역 대표 해역에 발효 중인 해상 특보",
            "alert_docs": "https://www.data.go.kr/data/15000415/openapi.do",
        },
        "regions": regions,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"saved {OUT_PATH.relative_to(ROOT)} · {now.isoformat()}")
    for r in regions:
        print(f"  {r['id']:5} {r['sst_c']}℃  wave {r['wave_m']}m  wind {r['wind_ms']}m/s {r['wind_dir']}"
              f"  air {r.get('air_temp_c')}℃ (체감 {r.get('feels_like_c')}℃)"
              f"  | 물때 {r.get('tide_label', '-')} 간조 {r.get('low_tide')}"
              f"  | 특보 {r.get('alert')!r}")


if __name__ == "__main__":
    main()
