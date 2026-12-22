# static/data/sea-now.json 스키마 (실시간 바다 상황 수온 카드)

`sea-live.html` 상단 "대한민국 수온 4권역" 카드가 읽는 파일입니다. 지금은
`tools/fetch_sea_now.py`가 **API 키 없이** Open-Meteo 공개 API에서 다음 값을 받아 씁니다.

- 표층수온(`sst_c`), 유의파고(`wave_m`): Open-Meteo Marine API — 해양모델 예측값(관측소 실측 아님)
- 바람(`wind_ms`, `wind_deg`, `wind_dir`): Open-Meteo Forecast API — 10m 풍속(km/h → m/s 변환)

값을 못 받으면 숫자를 지어내지 않고 `null`로 둡니다. 페이지는 값이 `null`이면 숫자 대신
"—"와 공식(NIFS·바다누리) 링크만 보여 줍니다.

## 갱신 방법

```bash
python3 tools/fetch_sea_now.py   # 4권역 Open-Meteo 값 → static/data/sea-now.json
python3 build.py                  # docs/static/data/sea-now.json 복사 + 카드 초기값 반영
```

GitHub Actions 예시(추후 연결): `cron`으로 위 두 명령을 실행한 뒤 `docs/` 변경분을
커밋·푸시. 주의할 점은 `build.py`가 `docs/`를 통째로 다시 만들므로 일반 게시 글 발행과
같은 브랜치(`main`)에서 충돌 없이 돌려야 한다는 것.

## 스키마 (schema_version 1)

```json
{
  "schema_version": 1,
  "updated_at": "2026-12-22T23:28:44+09:00",
  "source": {
    "name": "Open-Meteo 해양·기상 모델",
    "sst_note": "표층수온·파고: Open-Meteo Marine API (모델 예측값, 관측소 실측 아님)",
    "wind_note": "바람: Open-Meteo Forecast API (10m 풍속)",
    "docs": "https://open-meteo.com/en/docs/marine-weather-api"
  },
  "regions": [
    {
      "id": "west",
      "name": "서해·인천/영종",
      "short": "서해·영종",
      "label_en": "WEST",
      "lat": 37.458,
      "lon": 126.458,
      "sst_c": 6.7,
      "wave_m": 0.2,
      "wind_ms": 5.6,
      "wind_deg": 194,
      "wind_dir": "남풍",
      "time": "2026-12-22T23:00:00+09:00"
    }
  ]
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `schema_version` | int | 현재 1 |
| `updated_at` | string | JSON 생성 시각(ISO 8601, +09:00). 헤더 배지에 표시 |
| `source.name` | string | 데이터 출처 이름 |
| `source.sst_note` / `source.wind_note` / `source.docs` | string | 출처 설명·문서 URL |
| `regions[].id` | string | `west` / `east` / `south` / `jeju` (카드 매칭 키) |
| `regions[].name` / `.short` / `.label_en` | string | 카드 제목·좁은 화면용 이름·영문 라벨 |
| `regions[].lat` / `.lon` | number | 대표 좌표 (Open-Meteo 격자에 맞춰 스냅된 값) |
| `regions[].sst_c` | number \| null | 표층수온 ℃ |
| `regions[].wave_m` | number \| null | 유의파고 m |
| `regions[].wind_ms` | number \| null | 10m 풍속 m/s |
| `regions[].wind_deg` / `.wind_dir` | number \| string \| null | 풍향 도(0=북)·한글 이름 |
| `regions[].time` | string | 수온·파고 기준 시각(ISO 8601) |
