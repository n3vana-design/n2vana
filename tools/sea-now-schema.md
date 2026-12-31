# static/data/sea-now.json 스키마 (실시간 바다 상황 수온 카드)

`sea-live.html` 이 읽는 파일입니다. 지금은
`tools/fetch_sea_now.py`가 **API 키 없이** Open-Meteo 공개 API에서 다음 값을 받아 씁니다.

- 표층수온(`sst_c`), 유의파고(`wave_m`): Open-Meteo Marine API — 해양모델 예측값(관측소 실측 아님)
- 바람(`wind_ms`, `wind_deg`, `wind_dir`): Open-Meteo Forecast API — 10m 풍속(km/h → m/s 변환)
- 기온(`air_temp_c`), 체감온도(`feels_like_c`): Open-Meteo Forecast API — 현재 2m 기온·체감온도(℃, 소수 1자리)

값을 못 받으면 숫자를 지어내지 않고 `null`로 둡니다. 페이지는 값이 `null`이면 `자료 없음`으로
표시합니다. 네 권역이 전부 실패하면 파일을 바꾸지 않고 오류로 끝냅니다.

## 갱신 방법

```bash
python3 tools/fetch_sea_now.py   # 4권역 Open-Meteo 값 → static/data/sea-now.json
python3 build.py                  # docs/static/data/sea-now.json 복사 + 페이지 초기값 반영
```

자동 갱신은 `.github/workflows/sea-live.yml` 이 6시간마다 같은 순서로 돌립니다.
페이지 본문은 `templates/sea-live/` 의 `main.html`·`style.css`·`app.js` 를 고칩니다.

## 스키마 (schema_version 1)

```json
{
  "schema_version": 1,
  "updated_at": "2026-12-22T23:28:44+09:00",
  "source": {
    "name": "Open-Meteo 해양·기상 모델",
    "sst_note": "표층수온·파고: Open-Meteo Marine API (모델 예측값, 관측소 실측 아님)",
    "wind_note": "바람·기온: Open-Meteo Forecast API (10m 풍속, 2m 기온·체감온도)",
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
      "air_temp_c": -6.2,
      "feels_like_c": -17.5,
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
| `regions[].air_temp_c` | number \| null | 현재 기온 ℃ (소수 1자리) |
| `regions[].feels_like_c` | number \| null | 현재 체감온도 ℃ (소수 1자리) |
| `regions[].time` | string | 수온·파고 기준 시각(ISO 8601) |
| `regions[].daily[]` | array | 오늘부터 16일. `date`, `sst_c`(하루 평균), `wave_max_m`·`wind_max_ms`(하루 최대). 수온·파고는 8일까지 |
| `regions[].sst_history[]` | array | 그제·어제·오늘. `date`, `sst_c`(하루 평균) |

### 아직 자동으로 채우지 않는 키 (없으면 페이지에 `자료 없음`)

`fetch_sea_now.py` 는 파일을 통째로 다시 쓰므로 손으로 넣은 값은 다음 갱신 때 사라집니다.
연동할 때는 이 스크립트에 추가하세요.

| 키 | 설명 |
| --- | --- |
| `regions[].alert` | 발효 중인 기상특보 이름. 확인 결과 없으면 `""` |
| `regions[].tide_no` / `.tide_name` | 물때 숫자 1~13 / 조금인 날만 `"조금"` |
| `regions[].low_tide` | 간조 시각 배열 `["HH:MM", …]` |
| `regions[].tide_flows` | 서해·남해·제주(조류예보 지점이 있는 권역). 들물1·썰물1·들물2·썰물2 순서로 `{ "kn", "deg", "peak" }`. 동해(강릉)는 국립해양조사원 조류예보 지점이 없어 넣지 않는다 |
| `regions[].flow_station` | 조류예보 지점명 (예: `인천대교 (16LTC01)`, `비진도남측 (16LTC10)`, `제주항 (02JJ-1)`) |
| `regions[].obs_flow` | 서해(west)만. 인천항 HF레이더 실측 최신 관측 |
