#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""실시간 바다 상황(sea-live.html) 상단 수온 카드용 데이터 수집 스크립트.

API 키 없이 Open-Meteo 공개 API(무료·비상업/비키)로 4권역의 표층수온·파고·바람을
받아서 static/data/sea-now.json 을 다시 씁니다. 표준 라이브러리만 사용합니다.

    python3 tools/fetch_sea_now.py
    python3 build.py   # JSON → docs/static/data/sea-now.json 으로 복사되고 카드 초기값에 반영

■ static/data/sea-now.json 스키마 (schema_version 1)
{
  "schema_version": 1,
  "updated_at": "2026-12-22T23:25:00+09:00",   # 이 JSON 을 만든 시각 (ISO 8601, +09:00)
  "source": {
    "name": "Open-Meteo 해양·기상 모델",
    "sst_note": "표층수온·파고: Open-Meteo Marine API (모델 예측값, 관측소 실측 아님)",
    "wind_note": "바람: Open-Meteo Forecast API (10m 풍속)",
    "docs": "https://open-meteo.com/en/docs/marine-weather-api"
  },
  "regions": [
    {
      "id": "west",                 # west / east / south / jeju
      "name": "서해·인천/영종",       # 카드에 보이는 권역 이름
      "short": "서해·영종",           # Windy 지역 버튼·좁은 화면용
      "label_en": "WEST",
      "lat": 37.45, "lon": 126.45,  # 대표 좌표 (Open-Meteo 가 격자에 맞춰 스냅한 값)
      "sst_c": 6.7,                 # 표층수온 ℃ (해당 정시)
      "wave_m": 0.2,                # 유의파고 m
      "wind_ms": 5.6,               # 10m 풍속 m/s
      "wind_deg": 194,              # 풍향 도 (0=북, 90=동)
      "wind_dir": "남풍",
      "time": "2026-12-22T23:00+09:00", # 수온·파고 기준 시각
      "daily": [                        # 오늘부터 16일. 수온·파고는 8일까지, 그 뒤와 빈 값은 null
        { "date": "2026-12-22", "sst_c": 6.8, "wave_max_m": 0.4, "wind_max_ms": 6.1 }
      ],
      "sst_history": [                  # 그제·어제·오늘 하루 평균 수온
        { "date": "2026-12-20", "sst_c": 7.0 }
      ]                                 # daily 의 sst_c 도 하루 평균, wave_max_m·wind_max_ms 하루 최대
    }
  ]
}

값이 없거나 API 호출이 실패하면 해당 값을 null 로 두고, 페이지는 숫자 대신
"실시간 수온 확인 ↗" 링크만 보여 주도록 설계되어 있습니다(가짜 숫자 금지).
"""

from __future__ import annotations

import datetime as dt
import json
import sys
import time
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
                "current": "wind_speed_10m,wind_direction_10m",
                "daily": "wind_speed_10m_max",
                "forecast_days": WIND_DAYS,
                "timezone": "Asia/Seoul",
            }
        )
    )
    out = dict(region)
    out.update({"sst_c": None, "wave_m": None, "wind_ms": None, "wind_deg": None, "wind_dir": "", "time": ""})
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
        wd = wind.get("daily", {})
        for d, v in zip(wd.get("time", []), wd.get("wind_speed_10m_max", [])):
            if d in daily and v is not None:
                daily[d]["wind_max_ms"] = round(float(v) / 3.6, 1)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] wind {region['id']}: {exc}", file=sys.stderr)
    return out


def main() -> None:
    now = dt.datetime.now(TZ).replace(microsecond=0)
    regions = [fetch_region(r, now) for r in REGIONS]
    if all(r["sst_c"] is None and r["wave_m"] is None and r["wind_ms"] is None for r in regions):
        # 전부 실패했는데 저장하면 빈 값에 새 시각이 찍힌다. 기존 파일을 그대로 두고 실패로 끝낸다.
        raise SystemExit("[error] 네 권역 값을 하나도 받지 못해 sea-now.json 을 바꾸지 않았습니다.")
    data = {
        "schema_version": 1,
        "updated_at": now.isoformat(),
        "source": {
            "name": "Open-Meteo 해양·기상 모델",
            "sst_note": "표층수온·파고: Open-Meteo Marine API (모델 예측값, 관측소 실측 아님)",
            "wind_note": "바람: Open-Meteo Forecast API (10m 풍속)",
            "docs": "https://open-meteo.com/en/docs/marine-weather-api",
        },
        "regions": regions,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"saved {OUT_PATH.relative_to(ROOT)} · {now.isoformat()}")
    for r in regions:
        print(f"  {r['id']:5} {r['sst_c']}℃  wave {r['wave_m']}m  wind {r['wind_ms']}m/s {r['wind_dir']}")


if __name__ == "__main__":
    main()
