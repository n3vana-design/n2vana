(function () {
  'use strict';
  /* 데이터: static/data/sea-now.json (schema_version 1)
     기존 키  updated_at, regions[]: id name sst_c wave_m wind_ms wind_dir air_temp_c feels_like_c time
     추가 키(없거나 null 이면 자료 없음으로 표시)  regions[]:
       daily        [{ "date": "YYYY-MM-DD", "sst_c": 하루 평균, "wave_max_m": 하루 최대, "wind_max_ms": 하루 최대 }]  오늘부터 16개. 9일째부터는 바람만 있음
       sst_history  [{ "date": "YYYY-MM-DD", "sst_c": 숫자|null }]  오래된 날짜부터 3개
       alert        특보 이름, 발효 중인 특보가 없으면 "", 확인하지 못했으면 null(기상청 확인 링크로 표시)
       tide_name    "조금" 또는 서해 7물때식의 "무시". 그 밖에는 "" 이고 tide_no(서해 1~13, 8물때식 1~14)가 있음
       tide_label   화면에 쓰는 물때 이름("8물"·"조금"·"무시")
       tide_system  "7물때식"(서해) | "8물때식"(동해·남해·제주) · lunar_day · tide_date "YYYY-MM-DD"
       tide_station 조석예보 지점명(예: "소무의도 (DT_0093)")
       tide_flows   조류예보 지점이 있는 권역(west·south·jeju)에 있음. 동해(east)는 지점 없음
                    [들물1, 썰물1, 들물2, 썰물2] 순서로 4개(없는 자리는 null)
                    { "kn": 유속(노트), "deg": 흘러가는 쪽 방위(0 북, 90 동), "peak": "HH:MM" 최강유속 시각 }
       flow_station 조류예보 지점명(예: "인천대교 (16LTC01)")
       obs_flow     서해(west)만. HF레이더 실측 { "name", "time": "HH:MM", "dir_deg", "speed_kn", "lat", "lon" }
       tide_no      물때 숫자,  low_tide·high_tide  ["HH:MM", …] 오늘 간조·만조 시각 */
  var SHOW_SAMPLE = false;  // 실제 서비스에서는 샘플 숫자를 보여 주지 않습니다. sst_history 가 없거나 비면 자료 없음
  var SAMPLE = [{ d: '그제', v: 10.0 }, { d: '어제', v: 9.6 }, { d: '오늘', v: 9.1 }];
  var BLANK = '<span class="blank">자료 없음</span>';
  var BLANK_S = '<span class="blank">없음</span>';

  // o 최적 수온, a 활성 수온, t 물때, c 금어기, z 금지체장. null 은 근거를 못 찾은 값
  // t 는 공식 수산 자료가 없어 채비·자리·지역에 따라 물때가 갈리는 어종은 null 로 둡니다
  // (출처와 비운 이유는 main.html 의 '어류·낙지 수온·물때 기준과 출처' 참고)
  var SP = {
    gap: { n: '갑오징어', o: [15, 20], a: [10, 24], t: [2, 7], c: '시행령 지정 없음', z: '없음(시행령)', d: '봄 산란기 14~18℃, 가을 16~20℃' },
    jju: { n: '주꾸미', o: [11, 16], a: [8, 20], t: [4, 9], c: '5.11~8.31 (2026년)', z: '없음(시행령)', d: '20℃를 넘으면 깊은 곳으로 이동' },
    nak: { n: '낙지', o: [18, 20], a: [10, 25], t: null, c: '인천 6.21~7.20 · 그 밖 6.1~6.30', z: '없음(시행령)', d: '활동 최고 18~20℃ · 25℃ 넘으면 뻘 속 깊이 숨음' },
    dol: { n: '돌문어', o: [18, 22], a: [14, 26], t: [3, 8], c: '5.16~6.30 (시·도 고시 우선)', z: '없음(시행령)', d: '여름 고수온기에도 활발' },
    pi: { n: '피문어', o: [7, 12], a: [4, 16], t: [4, 10], c: '시행령 지정 없음', z: '600g 이하 금지', d: '16℃를 넘으면 깊은 수심으로 이동' },
    muni: { n: '무늬오징어', o: [22, 25], a: [18, 28], t: [3, 8], c: '시행령 지정 없음', z: '없음(시행령)', d: '절대 수온보다 3일 사이 수온 변화가 중요' },
    ureok: { n: '우럭', o: [15, 18], a: [7, 26], t: [1, 5], c: '시행령 지정 없음', z: '23cm 이하 금지', d: '봄엔 얕은 곳, 가을엔 깊은 곳 · 27℃부터 폐사' },
    gwang: { n: '광어', o: [21, 24], a: [12, 28], t: [1, 5], c: '시행령 지정 없음', z: '35cm 이하 금지', d: '12℃ 아래서 섭이 감소 · 28℃ 넘으면 사료 공급 중지' },
    gamseong: { n: '감성돔', o: [17, 25], a: [9, 27], t: null, c: '5.1~5.31', z: '25cm 이하 금지', d: '10℃ 아래면 거의 안 먹음 · 5℃ 이하면 폐사 위험' },
    bengeo: { n: '벵에돔', o: [18, 25], a: [12, 26], t: [3, 6], c: '시행령 지정 없음', z: '없음(시행령)', d: '11℃에서 먹이활동 중단 · 0.5℃ 변화에도 예민' },
    chamdom: { n: '참돔', o: [18, 25], a: [9, 28], t: null, c: '시행령 지정 없음', z: '24cm 이하 금지', d: '10℃ 이하에선 거의 먹지 않고 월동 · 7℃가 양식 하한' }
  };
  // 해루질(서해). ban: 신호등용 금어기 [MMDD, MMDD], c 금어기, z 금지체장, w 권장 물때 [최소, 최대], m 사리/조금, l 간조 전후
  var HAE = [
    { k: 'nak', n: '낙지', ban: [601, 720], c: '인천 6.21~7.20<br>그 밖 6.1~6.30 (시·도 고시 우선)', z: '시행령 기준 없음', w: null, m: null, l: null },
    { k: 'sora', n: '소라', s: '참소라', ban: null, c: '확인 필요', z: '소라 각고 5cm 이하 금지<br>참소라(피뿔고둥) 적용 여부 확인 필요', w: null, m: null, l: null },
    { k: 'jogae', n: '조개', s: '바지락·동죽', ban: null, c: '시행령에 없음 · 지역 규정 확인 필요', z: '시행령에 없음 · 지역 규정 확인 필요', w: null, m: null, l: null },
    { k: 'haesam', n: '해삼', ban: [701, 731], c: '7.1~7.31', z: '시행령 기준 없음', w: null, m: null, l: null },
    { k: 'kkot', n: '꽃게', ban: [621, 915], c: '6.21~8.20<br>연평 7.1~8.31 · 백령·대청·소청 7.16~9.15', z: '두흉갑장 6.4cm 이하 금지', w: null, m: null, l: null }
  ];
  // 어종 실루엣 (직접 그린 그림, viewBox 0 0 64 48)
  var IC = {
    "gamseong": "<path d=\"M16 15L19 4 22 8 25 2 28 7 31 2 34 7 37 4 39 9 45 9 48 19Z\" class=\"f\"/><path d=\"M33 38L36 46 46 35Z\" class=\"f\"/><path d=\"M20 38L23 45 29 38Z\" class=\"f\"/><path d=\"M2 27C5 15 15 9 26 9 38 9 46 17 51 21L62 12Q57 24 62 36L51 28C45 34 38 40 26 40 14 40 6 35 2 27Z\"/><path d=\"M2.5 28Q6 29.5 9 29\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M17 14Q20 24 16 34\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M24 13Q26 20 24 27M31 13Q33 20 31 29M38 17Q39.5 22 38 29\" fill=\"none\" class=\"d\" stroke-width=\"2\" stroke-linecap=\"round\"/><circle cx=\"11\" cy=\"20.5\" r=\"2.6\" class=\"e\"/>",
    "bengeo": "<path d=\"M15 13L18 5 21 8 24 4 27 7 30 4 33 7 36 5 39 8Q46 8 48 19Z\" class=\"f\"/><path d=\"M31 39L35 46 46 35Z\" class=\"f\"/><path d=\"M19 39L22 45 28 39Z\" class=\"f\"/><path d=\"M3 25C5 13 15 8 26 8 38 8 46 16 51 20L61 15Q58 24 61 34L51 28C46 34 38 41 26 41 13 41 5 36 3 25Z\"/><path d=\"M3.5 26.5Q5 28 7 27.5\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M17 14Q20 24 17 35\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M23 17H44M23 22H48M23 27H48M23 32H42\" fill=\"none\" class=\"d\" stroke-width=\"1\" stroke-linecap=\"round\"/><circle cx=\"11\" cy=\"21\" r=\"3\" class=\"e\"/><circle cx=\"11\" cy=\"21\" r=\"1.3\" fill=\"#5fb8ff\"/>",
    "chamdom": "<path d=\"M14 14L17 4 20 8 23 2 26 7 29 3 32 7 35 4 38 9 44 10 48 19Z\" class=\"f\"/><path d=\"M32 38L36 47 45 34Z\" class=\"f\"/><path d=\"M18 39L20 46 28 39Z\" class=\"f\"/><path d=\"M2 28C4 14 15 8 25 8 38 8 46 17 51 21L63 9Q55 24 63 39L51 28C45 33 38 40 25 40 13 40 5 36 2 28Z\"/><path d=\"M2.5 29Q6 30.5 9 30\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M17 14Q20 24 16 34\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><circle cx=\"11\" cy=\"21\" r=\"2.7\" class=\"e\"/><circle cx=\"24\" cy=\"14\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"30\" cy=\"16\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"36\" cy=\"17\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"26\" cy=\"20\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"33\" cy=\"22\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"40\" cy=\"22\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"24\" cy=\"27\" r=\"1.2\" fill=\"#2b7bff\"/><circle cx=\"31\" cy=\"28\" r=\"1.2\" fill=\"#2b7bff\"/><path d=\"M22 27Q30 24 34 30 28 33 23 31\" fill=\"none\" class=\"d\" stroke-width=\"1.1\" stroke-linecap=\"round\"/>",
    "gap": "<path d=\"M20 24C20 9 32 6 42 6 55 6 62 14 62 24S55 42 42 42C32 42 20 39 20 24Z\" class=\"f\"/><path d=\"M20 24C20 14 31 10.5 41 10.5 52 10.5 58 17 58 24S52 37.5 41 37.500C31 37.5 20 34 20 24Z\"/><path d=\"M24 15C17 14 12 18 11 24 12 30 17 34 24 33Z\"/><path d=\"M14 19Q8 16 3 19\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3\" stroke-linecap=\"round\"/><path d=\"M12 22Q7 20.5 2 23.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3\" stroke-linecap=\"round\"/><path d=\"M12 26Q7 27 2 27.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3\" stroke-linecap=\"round\"/><path d=\"M14 29Q8 32 4 31\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3\" stroke-linecap=\"round\"/><path d=\"M31 13Q28 24 31 35M37 12Q34 18 37 23M38 28Q37 32 38 36M44 12Q42 24 44 36M50 14Q48 19 50 23M50 28Q49 31 49 34\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><circle cx=\"17\" cy=\"20.5\" r=\"2\" class=\"e\"/>",
    "muni": "<path d=\"M23 18C32 4 47 1 62 24 47 47 32 44 23 30Z\" class=\"f\"/><path d=\"M22 16.500C36 14 50 16 62 24 50 32 36 34 22 31.500Z\"/><path d=\"M24 17.500C18 16 13 19 12 24 13 29 18 32 24 30.500Z\"/><path d=\"M14 20Q8 15 3 17\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.4\" stroke-linecap=\"round\"/><path d=\"M13 22.500Q7 20 2 21.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.4\" stroke-linecap=\"round\"/><path d=\"M13 25.500Q7 28 2 26.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.4\" stroke-linecap=\"round\"/><path d=\"M14 28Q8 33 3 31\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.4\" stroke-linecap=\"round\"/><path d=\"M13 24Q4 22 1 9\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M13 24.500Q4 27 1 39\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><circle cx=\"31\" cy=\"21\" r=\"1.1\" class=\"e\"/><circle cx=\"36\" cy=\"26\" r=\"1.1\" class=\"e\"/><circle cx=\"40\" cy=\"20\" r=\"1.1\" class=\"e\"/><circle cx=\"45\" cy=\"25\" r=\"1.1\" class=\"e\"/><circle cx=\"50\" cy=\"22\" r=\"1.1\" class=\"e\"/><circle cx=\"32\" cy=\"28\" r=\"1.1\" class=\"e\"/><circle cx=\"41\" cy=\"29\" r=\"1.1\" class=\"e\"/><circle cx=\"52\" cy=\"26\" r=\"1.1\" class=\"e\"/><circle cx=\"18\" cy=\"21.5\" r=\"2.8\" class=\"e\"/>",
    "jju": "<path d=\"M32 3C40 3 43 10 42 17 41 22 39 25 38 28H26C25 25 23 22 22 17 21 10 24 3 32 3Z\"/><path d=\"M27 27Q22 33 15 31T7 36\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M28 28Q24 38 17 38T11 44\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M30 28Q29 38 25 41T22 46\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M34 28Q35 38 39 41T42 46\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M36 28Q40 38 47 38T53 44\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M37 27Q42 33 49 31T57 36\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><circle cx=\"27.5\" cy=\"22\" r=\"1.5\" class=\"e\"/><circle cx=\"36.5\" cy=\"22\" r=\"1.5\" class=\"e\"/><circle cx=\"26.5\" cy=\"27.5\" r=\"1.9\" fill=\"#ffd36b\"/><circle cx=\"37.5\" cy=\"27.5\" r=\"1.9\" fill=\"#ffd36b\"/>",
    "nak": "<path d=\"M32 1C37 1 39 6 38.5 11 38 15 36.5 17 36 20H28C27.5 17 26 15 25.5 11 25 6 27 1 32 1Z\"/><path d=\"M29 19Q24 24 15 21T3 26Q1 30 5 31\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M29 20Q24 30 14 29T4 37Q3 41 7 41\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M30 20Q27 34 19 36T13 45\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M31.5 20Q31 34 27 39T27 47\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M33 20Q34 34 38 38T39 47\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M34 20Q37 33 45 35T52 45\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M35 20Q40 29 50 28T60 36Q61 40 57 41\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><path d=\"M35 19Q40 24 49 20T61 25Q63 29 59 30\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\"/><circle cx=\"29.5\" cy=\"16\" r=\"1.2\" class=\"e\"/><circle cx=\"34.5\" cy=\"16\" r=\"1.2\" class=\"e\"/>",
    "oct": "<path d=\"M32 1C43 1 48 8 47 15 46 21 41 23 40 28H24C23 23 18 21 17 15 16 8 21 1 32 1Z\"/><path d=\"M26 26Q19 33 11 28 4 24 3 30 3 34 7 33\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"5\" stroke-linecap=\"round\"/><path d=\"M27 28Q22 39 13 38 6 38 6 43\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"5\" stroke-linecap=\"round\"/><path d=\"M30 28Q30 39 24 42 19 45 23 46\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"5\" stroke-linecap=\"round\"/><path d=\"M34 28Q34 39 40 42 45 45 41 46\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"5\" stroke-linecap=\"round\"/><path d=\"M37 28Q42 39 51 38 58 38 58 43\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"5\" stroke-linecap=\"round\"/><path d=\"M38 26Q45 33 53 28 60 24 61 30 61 34 57 33\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"5\" stroke-linecap=\"round\"/><circle cx=\"26.5\" cy=\"21\" r=\"2\" class=\"e\"/><circle cx=\"37.5\" cy=\"21\" r=\"2\" class=\"e\"/><circle cx=\"20\" cy=\"30.5\" r=\".9\" class=\"e\"/><circle cx=\"14\" cy=\"30\" r=\".9\" class=\"e\"/><circle cx=\"20\" cy=\"36.5\" r=\".9\" class=\"e\"/><circle cx=\"14\" cy=\"38\" r=\".9\" class=\"e\"/><circle cx=\"29\" cy=\"36\" r=\".9\" class=\"e\"/><circle cx=\"26\" cy=\"41\" r=\".9\" class=\"e\"/><circle cx=\"35\" cy=\"36\" r=\".9\" class=\"e\"/><circle cx=\"38\" cy=\"41\" r=\".9\" class=\"e\"/><circle cx=\"44\" cy=\"36.5\" r=\".9\" class=\"e\"/><circle cx=\"50\" cy=\"38\" r=\".9\" class=\"e\"/><circle cx=\"44\" cy=\"30.5\" r=\".9\" class=\"e\"/><circle cx=\"50\" cy=\"30\" r=\".9\" class=\"e\"/>",
    "gwang": "<path d=\"M12 19C20 6 32 2 40 5 46 8 50 14 53 20V28C50 34 46 40 40 43 32 46 20 42 12 30Z\" class=\"f\"/><path d=\"M3 26C10 15 22 10 32 10 42 10 49 18 53 22L62 15Q59 24 62 33L53 26C49 31 42 38 32 38 22 38 10 34 3 26Z\"/><path d=\"M3.5 26Q8 27.5 11 30\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M19 16Q23 25 18 35M22 26Q24 21 29 22T52 24\" fill=\"none\" class=\"d\" stroke-width=\"1.2\" stroke-linecap=\"round\"/><circle cx=\"12.5\" cy=\"19.5\" r=\"1.9\" class=\"e\"/><circle cx=\"14.5\" cy=\"24.5\" r=\"1.9\" class=\"e\"/><circle cx=\"29\" cy=\"16\" r=\"1.2\" class=\"e\"/><circle cx=\"36\" cy=\"28\" r=\"1.2\" class=\"e\"/><circle cx=\"40\" cy=\"17\" r=\"1.2\" class=\"e\"/><circle cx=\"30\" cy=\"32\" r=\"1.2\" class=\"e\"/><circle cx=\"44\" cy=\"29\" r=\"1.2\" class=\"e\"/>",
    "ureok": "<path d=\"M17 14L20 5 23 9 26 3 29 8 32 3.5 35 8.5 38 5 40 10Q48 6 49 16L44 20H18Z\" class=\"f\"/><path d=\"M33 36L37 45 45 36ZM22 37L25 46 32 37Z\" class=\"f\"/><path d=\"M2 25C6 17 14 11 25 11 38 11 45 18 51 21L61 14Q59 24 61 35L51 28C45 33 38 39 25 39 14 39 7 33 2 25Z\"/><path d=\"M2.5 25.500Q8 28 12 30\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M21 15Q25 25 20 36\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/><path d=\"M26 25Q30 21 34 25 32 31 27 30\" fill=\"none\" class=\"d\" stroke-width=\"1.2\" stroke-linecap=\"round\"/><circle cx=\"12.5\" cy=\"20.5\" r=\"3\" class=\"e\"/><path d=\"M16 23L20 24M16 26L20 28\" fill=\"none\" class=\"d\" stroke-width=\"1\" stroke-linecap=\"round\"/>",
    "sora": "<path d=\"M33 1L37 7 42 10 44 14 52 18Q58 25 52 34 45 43 33 47 29 47 29 43 17 40 13 30 10 21 19 16L25 13 26 8 30 6Z\"/><path d=\"M30 25C40 20 48 24 47 31 45 38 37 43 32 45 29 39 24 31 30 25Z\" fill=\"#ff9f43\" opacity=\".85\"/><path d=\"M26 8Q32 12 38 8M22 14.500Q32 20 45 14.500M15 22Q22 18 30 21\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/>",
    "jogae": "<path d=\"M27 6Q31 3 34 7C48 10 60 20 60 29 59 39 46 43 32 43S4 40 4 29C5 19 16 11 27 6Z\"/><path d=\"M8 27Q12 37.5 32 38 52 37.5 56 27M13 23Q17 31.5 32 32 47 31.5 51 23M18 19Q21 25.5 32 26 43 25.5 46 19M23 15.500Q26 20 32 20 38 20 41 15.5\" fill=\"none\" class=\"d\" stroke-width=\"1.4\" stroke-linecap=\"round\"/>",
    "haesam": "<path d=\"M10 18V13.5M13 35V39.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M16 18V13.5M19 35V40.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M22 18V12.0M25 35V39.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M28 18V13.5M31 35V40.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M34 18V13.5M37 35V39.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M40 18V15.0M43 35V40.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M46 18V13.5M49 35V39.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M52 18V15.0M55 35V40.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.4\" stroke-linecap=\"round\"/><path d=\"M4 27C4 18 12 14 22 15 32 16 42 12 52 15 60 18 62 26 58 32 52 39 42 36 32 37 20 39 5 38 4 27Z\"/><circle cx=\"14\" cy=\"22\" r=\"1.7\" class=\"e\"/><circle cx=\"22\" cy=\"20\" r=\"1.7\" class=\"e\"/><circle cx=\"31\" cy=\"21\" r=\"1.7\" class=\"e\"/><circle cx=\"40\" cy=\"19\" r=\"1.7\" class=\"e\"/><circle cx=\"49\" cy=\"21\" r=\"1.7\" class=\"e\"/><circle cx=\"18\" cy=\"29\" r=\"1.7\" class=\"e\"/><circle cx=\"27\" cy=\"28\" r=\"1.7\" class=\"e\"/><circle cx=\"36\" cy=\"27\" r=\"1.7\" class=\"e\"/><circle cx=\"45\" cy=\"28\" r=\"1.7\" class=\"e\"/><circle cx=\"54\" cy=\"27\" r=\"1.7\" class=\"e\"/>",
    "kkot": "<path d=\"M4 23L14 18C20 12 26 11 32 11S44 12 50 18L60 23 50 27C46 34 39 36 32 36S18 34 14 27Z\"/><path d=\"M16 19Q8 17 9 10\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.6\" stroke-linecap=\"round\"/><path d=\"M48 19Q56 17 55 10\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"3.6\" stroke-linecap=\"round\"/><path d=\"M9 12C4 9 5 3 12 1L10 6 16 2C17 8 14 12 9 12ZM55 12C60 9 59 3 52 1L54 6 48 2C47 8 50 12 55 12Z\"/><path d=\"M15 28Q8 30 5 36\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.3\" stroke-linecap=\"round\"/><path d=\"M18 31Q11 34 9 41\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.3\" stroke-linecap=\"round\"/><path d=\"M49 28Q56 30 59 36\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.3\" stroke-linecap=\"round\"/><path d=\"M46 31Q53 34 55 41\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.3\" stroke-linecap=\"round\"/><path d=\"M22 34L18 39\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.6\" stroke-linecap=\"round\"/><path d=\"M42 34L46 39\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2.6\" stroke-linecap=\"round\"/><ellipse cx=\"16.5\" cy=\"42\" rx=\"2.7\" ry=\"4.6\" transform=\"rotate(30 16.5 42)\"/><ellipse cx=\"47.5\" cy=\"42\" rx=\"2.7\" ry=\"4.6\" transform=\"rotate(-30 47.5 42)\"/><path d=\"M27 19L29.5 24 27 29M37 19L34.5 24 37 29M29.5 24H34.5M18 23L21 24M46 23L43 24\" fill=\"none\" class=\"d\" stroke-width=\"1.3\" stroke-linecap=\"round\"/><circle cx=\"27.5\" cy=\"14.5\" r=\"1.3\" class=\"e\"/><circle cx=\"36.5\" cy=\"14.5\" r=\"1.3\" class=\"e\"/>"
};
  function pic(k) { return '<svg class="pic" viewBox="0 0 64 48" aria-hidden="true">' + IC[k] + '</svg>'; }
  /* 신호등 렌즈: 검은 테두리 → 볼록 렌즈 → LED 알갱이 → 유리 반사 → 챙 순서로 겹칩니다. l: 0 빨강, 1 노랑, 2 초록 */
  function lens(l, on, cx, cy, r) {
    var id = ['r', 'y', 'g'][l] + (on ? '1' : '0'), C = function (R, f) { return '<circle cx="' + cx + '" cy="' + cy + '" r="' + (r * R).toFixed(2) + '" fill="' + f + '"/>'; };
    var P = function (x, y) { return (cx + x * r).toFixed(2) + ' ' + (cy + y * r).toFixed(2); };
    return C(1.2, 'url(#lm-b)') + C(1.03, '#05080b') + C(0.95, 'url(#lm-' + id + ')') + C(0.95, 'url(#lm-d)') +
      '<path d="M' + P(-0.95, -0.02) + 'A' + r * 0.95 + ' ' + r * 0.95 + ' 0 0 1 ' + P(0.95, -0.02) + 'Q' + P(0, on ? -0.86 : -0.5) + ' ' + P(-0.95, -0.02) + 'Z" fill="#000" opacity="' + (on ? 0.34 : 0.5) + '"/>' +
      '<ellipse cx="' + (cx - r * 0.3) + '" cy="' + (cy - r * 0.34) + '" rx="' + r * 0.3 + '" ry="' + r * 0.15 + '" transform="rotate(-32 ' + (cx - r * 0.3) + ' ' + (cy - r * 0.34) + ')" fill="#fff" opacity="' + (on ? 0.6 : 0.14) + '"/>' +
      '<path d="M' + P(-1.24, 0.1) + 'A' + r * 1.24 + ' ' + r * 1.24 + ' 0 0 1 ' + P(1.24, 0.1) + 'L' + P(1.02, 0.02) + 'A' + r * 1.02 + ' ' + r * 1.02 + ' 0 0 0 ' + P(-1.02, 0.02) + 'Z" fill="url(#lm-v)"/>';
  }
  function lamp(l) { return '<svg class="lamp l' + l + '" viewBox="0 0 26 26" aria-hidden="true">' + lens(l, true, 13, 13.5, 9.8) + '</svg>'; }
  function signal(l) {
    var s = '<svg class="sig l' + l + '" viewBox="0 0 30 74" role="img" aria-label="신호등 ' + ['빨간불', '노란불', '초록불'][l] + '"><rect x="1" y="1" width="28" height="72" rx="8" fill="url(#lm-h)" stroke="#4b5a64" stroke-width=".8"/><rect x="3" y="3" width="24" height="68" rx="6.5" fill="none" stroke="#000" stroke-opacity=".6"/>';
    [0, 1, 2].forEach(function (i) { s += lens(i, i === l, 15, 14.5 + i * 22.5, 8.2); });
    return '<i class="sigbox l' + l + '">' + s + '</svg></i>';
  }
  document.body.insertAdjacentHTML('afterbegin', '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' +
    [['r1', '#fff1e6', '#ff5a3c', '#ff1d12', '#9c0500'], ['y1', '#fffbe2', '#ffd24a', '#ffac00', '#a85c00'], ['g1', '#f2fff6', '#5dffb4', '#00e58a', '#00764a'], ['r0', '#4d1511', '#3a0f0d', '#260908', '#140404'], ['y0', '#4a3812', '#38290c', '#251b07', '#130d03'], ['g0', '#0f4030', '#0c3126', '#07201a', '#03100d']].map(function (g) {
      return '<radialGradient id="lm-' + g[0] + '" cx=".5" cy=".54" r=".56"><stop offset="0" stop-color="' + g[1] + '"/><stop offset=".34" stop-color="' + g[2] + '"/><stop offset=".74" stop-color="' + g[3] + '"/><stop offset="1" stop-color="' + g[4] + '"/></radialGradient>'; }).join('') +
    '<linearGradient id="lm-h" x2="1" y2=".25"><stop stop-color="#34424b"/><stop offset=".3" stop-color="#1a242b"/><stop offset="1" stop-color="#080d11"/></linearGradient><linearGradient id="lm-b" x2="0" y2="1"><stop stop-color="#0b1014"/><stop offset="1" stop-color="#47555f"/></linearGradient><linearGradient id="lm-v" x2="0" y2="1"><stop stop-color="#4c5b65"/><stop offset=".3" stop-color="#1c262d"/><stop offset="1" stop-color="#06090c"/></linearGradient>' +
    '<linearGradient id="tm-g"><stop stop-color="#fff" stop-opacity=".34"/><stop offset=".45" stop-color="#cfe8ee" stop-opacity=".1"/><stop offset="1" stop-color="#fff" stop-opacity=".24"/></linearGradient><linearGradient id="tm-l" gradientUnits="userSpaceOnUse" x1="34" x2="40" y1="0" y2="0"><stop stop-color="#ff7a68"/><stop offset=".5" stop-color="#ff2a1c"/><stop offset="1" stop-color="#a80c04"/></linearGradient><radialGradient id="tm-r" cx=".38" cy=".34" r=".75"><stop stop-color="#ff8a78"/><stop offset=".45" stop-color="#f5261a"/><stop offset="1" stop-color="#8d0a04"/></radialGradient><pattern id="lm-d" width="2" height="2" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".62" fill="#fff" opacity=".17"/><path d="M0 0H2M0 0V2" stroke="#000" stroke-width=".32" opacity=".26"/></pattern></defs></svg>');
  document.querySelectorAll('[data-lamp]').forEach(function (e) { e.innerHTML = lamp(+e.dataset.lamp); });
  var LV = [['bad', '보류'], ['mid', '보통'], ['good', '좋음']];

  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function num(v) { return v === null || v === undefined || v === '' || !isFinite(Number(v)) ? null : Number(v); }
  // 권역 탭 바가 머리말 바로 아래에 붙도록 top(--hdr-h)을 실제 머리말 높이로 맞춥니다
  function syncHeader() { var hd = document.querySelector('.site-header'); if (hd) { var h = Math.round(hd.getBoundingClientRect().height); if (h > 0) { document.documentElement.style.setProperty('--hdr-h', h + 'px'); } } }
  syncHeader(); addEventListener('resize', syncHeader); addEventListener('orientationchange', syncHeader);
  function rng(r, u) { return r ? r[0] + '~' + r[1] + u : '<span class="blank">기준 없음</span>'; }
  function within(v, r) { return v >= r[0] && v <= r[1]; }
  function kst(iso) { var d = iso ? new Date(iso) : null; return d && !isNaN(d) ? new Date(d.getTime() + 324e5) : null; }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function md(k) { return (k.getUTCMonth() + 1) + '.' + p2(k.getUTCDate()); }
  function wave(v) { return (v < 1 ? v.toFixed(2).replace(/0$/, '') : v.toFixed(1)) + 'm'; }

  /* 유리 온도계 (0~30℃). 값이나 기준을 모르면 눈금 없이 회색 빈 온도계로 둡니다 */
  function tube(x, top, bot, r, R, by, blank) {
    // 관과 구슬을 한 윤곽으로 이은 유리
    var dy = Math.sqrt(R * R - r * r), d = 'M' + (x - r) + ' ' + (by - dy).toFixed(2) + 'V' + top + 'A' + r + ' ' + r + ' 0 0 1 ' + (x + r) + ' ' + top + 'V' + (by - dy).toFixed(2) + 'A' + R + ' ' + R + ' 0 1 1 ' + (x - r) + ' ' + (by - dy).toFixed(2) + 'Z';
    return [d, '<path d="' + d + '" fill="' + (blank ? 'rgba(150,160,168,.16)' : 'url(#tm-g)') + '" stroke="' + (blank ? '#7d8890' : '#d5e6ea') + '" stroke-width="1.2"/>'];
  }
  function bulb(x, by, R, blank) {
    return '<circle cx="' + x + '" cy="' + by + '" r="' + (R - 2) + '" fill="' + (blank ? '#5b656c' : 'url(#tm-r)') + '"/><ellipse cx="' + (x - R * 0.32) + '" cy="' + (by - R * 0.34) + '" rx="' + R * 0.24 + '" ry="' + R * 0.16 + '" fill="#fff" opacity="' + (blank ? 0.25 : 0.8) + '"/>';
  }
  function bigTherm(t) {
    var X = 37, Y = function (v) { return 82 - Math.max(-1, Math.min(31.5, v)) * 2.2; }, blank = t === null, s = tube(X, 14, 0, 5.5, 10, 97, blank)[1];
    if (!blank) {
      for (var v = 0; v <= 30; v += 2.5) { var big = v % 10 === 0; s += '<path d="M' + (X - 7.5) + ' ' + Y(v).toFixed(1) + 'h' + (big ? -7 : v % 5 === 0 ? -4.5 : -2.5) + '" stroke="#d5e6ea" stroke-width="' + (big ? 1.4 : 0.8) + '" opacity="' + (big ? 1 : 0.7) + '"/>'; if (big) { s += '<text x="' + (X - 17) + '" y="' + (Y(v) + 5).toFixed(1) + '" text-anchor="end">' + v + '</text>'; } }
      s += '<path d="M' + X + ' 95V' + Y(t).toFixed(1) + '" stroke="url(#tm-l)" stroke-width="5.4" stroke-linecap="butt"/>';
    }
    s += bulb(X, 97, 10, blank) + '<path d="M' + (X - 3) + ' 15V84" stroke="#fff" stroke-width="1.3" stroke-linecap="round" opacity="' + (blank ? 0.18 : 0.6) + '"/>';
    if (!blank) { s += '<path d="M' + (X - 6) + ' ' + Y(t).toFixed(1) + 'h12" stroke="#fff" stroke-width="1.8"/><path d="M' + (X + 7) + ' ' + Y(t).toFixed(1) + 'l6-3.6v7.2z" fill="#fff"/>'; }
    return '<svg viewBox="0 0 52 110" width="52" height="110" role="img" aria-label="' + (blank ? '수온 자료 없음' : '온도계 ' + t.toFixed(1) + '도') + '">' + s + '</svg>';
  }
  function therm(s, t) {
    var X = 13, Y = function (v) { return +(37 - Math.max(0, Math.min(30, v)) * 1.1).toFixed(1); }, blank = !s.a, g = tube(X, 4.5, 0, 4.2, 6.6, 45, blank), o = g[1];
    var band = function (r, c) { return '<rect x="' + (X - 3.5) + '" width="7" y="' + Y(r[1]) + '" height="' + (Y(r[0]) - Y(r[1])).toFixed(1) + '" fill="' + c + '"/>'; };
    if (!blank) {
      o += band(s.a, '#1fb8a6') + band(s.o, '#ffae42');
      for (var v = 0; v <= 30; v += 10) { o += '<path d="M' + (X - 5.4) + ' ' + Y(v) + 'h-2.8" stroke="#d5e6ea" stroke-width=".9" opacity=".8"/>'; }
      if (t !== null) { o += '<path d="M' + X + ' 43V' + Y(t) + '" stroke="#ff3b2e" stroke-width="2.2"/>'; }
    }
    o += bulb(X, 45, 6.6, blank) + '<path d="M' + (X - 2.5) + ' 5V36" stroke="#fff" stroke-width=".8" stroke-linecap="round" opacity="' + (blank ? 0.16 : 0.5) + '"/>';
    if (!blank && t !== null) { o += '<path d="M' + (X - 7) + ' ' + Y(t) + 'h14" stroke="#05080d" stroke-width="4"/><path d="M' + (X - 7) + ' ' + Y(t) + 'h14" stroke="#fff" stroke-width="2"/><path d="M' + (X + 6) + ' ' + Y(t) + 'l5.5-3.4v6.8z" fill="#fff"/>'; }
    return '<svg class="tm" viewBox="0 0 26 53" aria-hidden="true">' + o + '</svg>';
  }
  /* 밤바다 장면(캔버스). 선택한 권역의 파고(m)를 따라갑니다. 높을수록 물결이 크고 가파르고 빨라지며 배가 더 흔들립니다.
     약 0.7m부터 흰 거품, 1m부터 하늘이 어두워지고, 1.5m를 넘으면 물마루가 말리며 물방울이 튑니다. 자료가 없으면 배와 불빛을 띄우지 않습니다. */
  var sea = { W: 0, HH: 0, h: null, to: null, ph: 0, last: 0, t: 1.5, off: false }, hero = document.querySelector('.hero');
  var calmOnly = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function lim(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function rnd(i, k) { var v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); }
  function mix(a, b, g) { return a.map(function (v, n) { return Math.round(v + (b[n] - v) * g); }); }
  function rgba(c, a) { return 'rgba(' + c.join(',') + ',' + a + ')'; }
  function ampOf(l) { var h = Math.min(sea.h, 3); return h > 0.01 ? (2.8 + 10.7 * h) * (l.k + (0.86 - l.k) * lim(h / 2, 0, 1)) : 0; }
  function surf(l, x) {
    var h = sea.h, amp = ampOf(l), len = l.len * (1 - 0.38 * lim((h - 0.4) / 1.8, 0, 1));
    var q = (x + sea.ph * l.sp) / len * 2 * Math.PI, m = lim((h - 0.5) / 2.2, 0, 0.55);
    return l.y + sea.drop - amp * ((1 - m) * (Math.sin(q) + 0.35 * Math.sin(2 * q + 1)) + m * (1.25 - 2.2 * Math.sqrt(Math.pow(Math.sin((q - 0.9 + 0.35 * Math.sin(q - 0.9)) / 2), 2) + 0.035)));
  }
  function sprite(stops) {
    var c = document.createElement('canvas'), g; c.width = c.height = 128; var x = c.getContext('2d');
    g = x.createRadialGradient(64, 64, 0, 64, 64, 64); stops.forEach(function (s) { g.addColorStop(s[0], s[1]); });
    x.fillStyle = g; x.fillRect(0, 0, 128, 128); return c;
  }
  function vgrad(y0, y1, stops) { var g = sea.x.createLinearGradient(0, y0, 0, y1); stops.forEach(function (s) { g.addColorStop(s[0], s[1]); }); return g; }
  function buildSea() {
    var c = $('sea'), W = sea.W = hero.clientWidth, HH = sea.HH = hero.clientHeight, wide = sea.wide = W >= 760, H = sea.H = wide ? 210 : 150, top = H * 0.18 + 8;
    var dpr = sea.dpr = Math.min(window.devicePixelRatio || 1, wide ? 1.5 : 2);
    c.width = Math.round(W * dpr); c.height = Math.round(HH * dpr); sea.x = c.getContext('2d');
    sea.L = [{ y: top, len: 330, sp: 1, k: 0.62 }, { y: H * 0.36 + 8, len: 280, sp: 1.35, k: 0.85 }, { y: H * 0.58 + 8, len: 235, sp: 1.7, k: 1 }];
    // 배: [가로 위치, 크기]
    sea.B = wide ? [[0.47, 0.9], [0.585, 0.68], [0.71, 1.6], [0.92, 0.85]] : [[0.385, 0.5], [0.635, 0.62], [0.87, W < 350 ? 0.95 : 1.2]];
    if (!sea.halo) {
      sea.halo = sprite([[0, 'rgba(255,250,226,1)'], [0.07, 'rgba(255,240,190,.82)'], [0.2, 'rgba(255,214,130,.36)'], [0.45, 'rgba(196,190,130,.12)'], [0.75, 'rgba(90,170,160,.035)'], [1, 'rgba(60,140,150,0)']]);
      sea.soft = sprite([[0, 'rgba(255,224,150,.5)'], [0.4, 'rgba(240,190,110,.2)'], [1, 'rgba(120,150,130,0)']]);
      sea.fog = sprite([[0, 'rgba(172,206,212,.5)'], [0.5, 'rgba(140,185,195,.2)'], [1, 'rgba(120,170,180,0)']]);
    }
    sea.R = []; for (var i = 0; i < (wide ? 520 : 210); i++) { sea.R.push([rnd(i, 1), Math.pow(rnd(i, 2), 0.8), rnd(i, 3), rnd(i, 4)]); }
  }
  // 큰 파도: 물마루가 진행 방향(왼쪽)으로 말렸다가 무너지며 물방울이 튑니다
  function breakers() {
    var l = sea.L[0], pw = lim((sea.h - 1.5) / 0.7, 0, 1), body = '', rim = '', lip = '', drops = ['', '', ''];
    if (!pw) { return null; }
    var len = l.len * (1 - 0.38 * lim((sea.h - 0.4) / 1.8, 0, 1)), off = sea.ph * l.sp, best = 0, by = 1e9, i, y;
    for (i = 0; i < len; i += 1) { y = surf(l, i - off); if (y < by) { by = y; best = i; } }
    var ya = surf(l, best - 1 - off), yb = surf(l, best + 1 - off); best += (ya - yb) / (2 * (ya + yb - 2 * by) || 1);
    var R = Math.min(30, ampOf(l) * 1.25) * (0.55 + 0.45 * pw), n0 = Math.floor((off - 60 - best) / len);
    for (var n = n0; ; n++) {
      var cx = n * len + best - off; if (cx > sea.W + 70) { break; }
      if (cx < -70) { continue; }
      var T = 3.1, u = ((sea.t / T + n * 0.382) % 1 + 1) % 1, a = (u < 0.45 ? 0.35 + 0.65 * Math.sin(u / 0.45 * Math.PI / 2) : u < 0.68 ? 1 : 0.35 + 0.65 * Math.pow(1 - (u - 0.68) / 0.32, 1.5)) * pw;
      var fall = lim((u - 0.3) / 0.38, 0, 1) * a, k = R * a, cy = surf(l, cx);
      var P = function (x, y) { return (cx + x).toFixed(1) + ' ' + (cy + y).toFixed(1) + ' '; };
      var tx = -1.5 * k, ty = (-0.1 + 0.85 * fall) * k, xr = 1.5 * R, xl = -0.62 * R, yr = surf(l, cx + xr) - cy + 1.5, yl = surf(l, cx + xl) - cy + 3;
      var edge = 'C' + P(0.75 * R, yr * 0.35 - 0.12 * k) + P(0.35 * k, -0.62 * k) + P(-0.3 * k, -0.62 * k) + 'C' + P(-1.0 * k, -0.62 * k) + P(-1.5 * k, -0.42 * k) + P(tx, ty);
      body += 'M' + P(xr, yr) + edge + 'C' + P(-1.32 * k, -0.12 * k) + P(-1.0 * k, -0.3 * k) + P(-0.66 * k, -0.22 * k) + 'C' + P(-0.22 * k, -0.1 * k) + P(-0.2 * k, 0.5 * yl) + P(xl, yl) + 'L' + P(0, yl + 8) + 'Z';
      rim += 'M' + P(xr, yr) + edge;
      lip += 'M' + P(0.3 * k, -0.52 * k) + 'C' + P(0.05 * k, -0.62 * k) + P(-0.15 * k, -0.62 * k) + P(-0.3 * k, -0.62 * k) + 'C' + P(-1.0 * k, -0.62 * k) + P(-1.5 * k, -0.42 * k) + P(tx, ty) + 'M' + P(tx + 0.16 * k, ty - 0.1 * k) + 'l1 ' + (0.14 * k).toFixed(1) + 'M' + P(tx + 0.3 * k, ty - 0.34 * k) + 'l1 ' + (0.2 * k).toFixed(1);
      // 물방울: 앞 18개는 말리는 끝에서, 뒤 22개는 떨어진 자리에서 튑니다
      for (i = 0; i < 40; i++) {
        var hit = i > 17, f1 = (i * 0.618 + n * 0.27 + 9) % 1, f2 = (i * 0.414 + n * 0.53 + 9) % 1, s = (u - (hit ? 0.6 : 0.16 + 0.4 * f2) - (hit ? 0.1 * f2 : 0)) * T;
        if (s < 0 || s > 0.95) { continue; }
        var vx = hit ? (f1 - 0.62) * 74 : -14 - 44 * f1, vy = hit ? -34 - 46 * f2 : -16 - 34 * f1;
        var dx = (hit ? -1.45 * R * pw : -0.4 * k - 1.0 * k * f2) + vx * s, dy = (hit ? 0.55 * R * pw : -0.55 * k + 0.4 * k * f2) + vy * s + 62 * s * s;
        var b = s > 0.68 ? 2 : (i + (s > 0.36 ? 1 : 0)) % 3; drops[b] += 'M' + P(dx, dy) + 'h.1';
      }
    }
    return { pw: pw, body: new Path2D(body), rim: new Path2D(rim), lip: new Path2D(lip), drops: drops.map(function (d) { return new Path2D(d); }) };
  }
  function boat(x, k, y, rot, lit) {
    var c = sea.x; c.save(); c.translate(x, y); c.rotate(rot); c.scale(k, k);
    c.strokeStyle = '#0a1820'; c.lineWidth = 1.2; c.beginPath(); c.moveTo(-20, -9); c.lineTo(-20, -29); c.moveTo(17, -9); c.lineTo(17, -28); c.moveTo(-7, -20); c.lineTo(-7, -35); c.stroke();
    var g = c.createLinearGradient(0, -11, 0, 5); g.addColorStop(0, '#33444a'); g.addColorStop(0.35, '#13232c'); g.addColorStop(1, '#040b11');
    c.fillStyle = '#1d2f37'; c.beginPath(); c.moveTo(-17, -9); c.lineTo(-16, -21); c.lineTo(-3, -21); c.lineTo(1, -9); c.fill();
    c.fillStyle = 'rgba(255,226,150,.95)'; c.fillRect(-13.5, -18.5, 3.5, 3.5); c.fillRect(-8.5, -18.5, 3.5, 3.5);
    c.fillStyle = g; c.beginPath(); c.moveTo(-28, -10); c.quadraticCurveTo(-4, -6.5, 33, -14.5); c.quadraticCurveTo(29, -2, 21, 5); c.lineTo(-23, 5); c.quadraticCurveTo(-28, -2, -28, -10); c.fill();
    c.strokeStyle = 'rgba(255,224,150,.75)'; c.lineWidth = 0.9; c.beginPath(); c.moveTo(-28, -10); c.quadraticCurveTo(-4, -6.5, 33, -14.5); c.stroke();
    c.strokeStyle = 'rgba(20,40,48,.9)'; c.beginPath(); c.moveTo(-20, -27); c.quadraticCurveTo(-1, -23, 17, -26); c.stroke();
    c.globalCompositeOperation = 'lighter';
    for (var n = 0; n < 8; n++) { var bx = -18 + n * 4.8, by = -25 + 1.7 * Math.sin(n / 7 * Math.PI), s = 15 * lit; c.drawImage(sea.halo, bx - s / 2, by - s / 2, s, s); c.fillStyle = '#fffef4'; c.beginPath(); c.arc(bx, by, 1.250, 0, 7); c.fill(); }
    c.restore();
  }
  function paintSea() {
    var c = sea.x, W = sea.W, H = sea.H, h = sea.h, t = sea.t, wide = sea.wide, i, j, x, y;
    var g = lim((h - 0.8) / 1.4, 0, 1), foam = lim((h - 0.7) / 0.9, 0, 1); sea.drop = 16 * lim((h - 0.5) / 1.5, 0, 1.25);
    c.setTransform(sea.dpr, 0, 0, sea.dpr, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; c.lineCap = 'round'; c.lineJoin = 'round';
    var oy = sea.HH - H, y0 = sea.L[0].y;
    // 하늘 → 별 → 수평선 안개
    c.fillStyle = vgrad(0, oy + y0 + 10, [[0, '#03070f'], [0.42, rgba(mix([6, 20, 34], [8, 13, 21], g), 1)], [0.78, rgba(mix([11, 48, 62], [20, 32, 42], g), 1)], [1, rgba(mix([38, 98, 104], [44, 60, 70], g), 1)]]);
    c.fillRect(0, 0, W, sea.HH);
    c.fillStyle = '#dcebf2';
    for (i = 0; i < (wide ? 90 : 42); i++) { c.globalAlpha = (1 - g) * (0.12 + 0.4 * rnd(i, 7)) * (0.75 + 0.25 * Math.sin(t * 1.3 + i)); y = Math.pow(rnd(i, 6), 1.3) * (oy + y0 - 34); j = 0.5 + 0.7 * rnd(i, 8); c.fillRect(rnd(i, 5) * W, y, j, j); }
    c.globalAlpha = 1; c.translate(0, oy);
    // 먼 섬 그림자와 먼 배 불빛
    c.fillStyle = rgba(mix([13, 44, 56], [22, 34, 43], g), 0.85); c.beginPath(); c.moveTo(0, y0 + 30);
    for (x = 0; x <= W + 8; x += 8) { c.lineTo(x, y0 + 3 - Math.max(0, 11 * Math.sin(x / W * 5.2 + 0.7) + 4 * Math.sin(x / W * 17) + 1.5 * Math.sin(x / W * 47))); }
    c.lineTo(W + 8, y0 + 30); c.fill();
    // 물결 골 사이로 보이는 먼바다
    c.fillStyle = vgrad(y0, y0 + 70, [[0, rgba(mix([30, 84, 92], [34, 54, 64], g), 1)], [1, rgba(mix([10, 48, 62], [11, 36, 50], g), 1)]]); c.fillRect(0, y0 + 2, W, H - y0);
    c.globalCompositeOperation = 'lighter';
    if (!sea.off) { for (i = 0; i < (wide ? 13 : 7); i++) { x = rnd(i, 11) * W; j = 7 + 8 * rnd(i, 12); c.globalAlpha = (0.45 + 0.2 * Math.sin(t * 2 + i * 2)) * (1 - 0.6 * g); c.drawImage(sea.halo, x - j / 2, y0 - 2 - j / 2, j, j); } }
    c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
    c.fillStyle = vgrad(y0 - 52, y0 + 16, [[0, 'rgba(120,178,186,0)'], [0.72, 'rgba(136,188,194,.26)'], [1, 'rgba(136,188,194,0)']]); c.fillRect(0, y0 - 52, W, 68);
    for (i = 0; i < 4; i++) { j = W * (wide ? 0.5 : 0.95); x = ((rnd(i, 13) + t * 0.004 * (1 + i * 0.4)) % 1) * (W + j) - j; c.globalAlpha = 0.34; c.drawImage(sea.fog, x, y0 - 26 - 5 * i, j, 40); }
    c.globalAlpha = 1;
    // 배와 집어등 빛 번짐
    var pos = sea.B.map(function (b, i) {
      var x = W * b[0], s = 10 + 8 * b[1], y = surf(sea.L[0], x) + 1.1 * Math.sin(t * 1.4 + i * 1.7), a = Math.atan((surf(sea.L[0], x + s) - surf(sea.L[0], x - s)) / (2 * s)) * 57.3;
      return [x, b[1], y, (lim(a, -22, 22) + 2.6 * Math.sin(t * 1.9 + i * 2.1)) / 57.3, 1 + 0.05 * Math.sin(t * 5 + i * 3) + 0.03 * Math.sin(t * 13 + i)];
    });
    if (!sea.off) { pos.forEach(function (b) {
      var x = b[0], k = b[1], ly = b[2] - 24 * k, f = b[4]; c.globalCompositeOperation = 'lighter';
      c.globalAlpha = 0.5 * f; c.drawImage(sea.halo, x - 105 * k, ly - 82 * k, 210 * k, 164 * k);
      c.globalAlpha = 0.34 * f; c.drawImage(sea.soft, x - 34 * k, ly - 135 * k, 68 * k, 210 * k);
      c.globalAlpha = 0.5 * f; c.drawImage(sea.soft, x - 120 * k, ly - 5 * k, 240 * k, 10 * k);
      c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; boat(x, k, b[2], b[3], f);
    }); }
    // 물결 세 겹: 위는 안개빛, 아래로 갈수록 깊고 어둡게
    var br = sea.off ? null : breakers(), col = [[[32, 92, 100], [9, 50, 64]], [[13, 66, 80], [5, 33, 47]], [[7, 44, 60], [2, 17, 28]]], st = [[[30, 84, 100], [12, 52, 70]], [[18, 64, 82], [8, 38, 54]], [[10, 42, 58], [3, 18, 29]]];
    sea.L.forEach(function (l, i) {
      var p = new Path2D(), e = new Path2D(), fo = new Path2D(), on = false, ln = l.y + sea.drop - ampOf(l) * 0.5, tp = l.y + sea.drop - ampOf(l);
      p.moveTo(0, H + 2);
      for (var x = 0; x <= W + 7; x += 7) { var y = surf(l, x); p.lineTo(x, y); if (x) { e.lineTo(x, y); } else { e.moveTo(x, y); } if (y < ln) { if (on) { fo.lineTo(x, y + 1); } else { fo.moveTo(x, y + 1); } on = true; } else { on = false; } }
      p.lineTo(W + 7, H + 2); p.closePath();
      var a = i ? 0.74 : 1, fill = vgrad(tp, tp + H * 0.5 + ampOf(l), [[0, rgba(mix(col[i][0], st[i][0], g), a)], [1, rgba(mix(col[i][1], st[i][1], g), a)]]);
      c.fillStyle = fill; c.fill(p);
      if (!i && br) { c.fill(br.body); }
      c.strokeStyle = 'rgba(170,232,226,' + [0.34, 0.12, 0.09][i] + ')'; c.lineWidth = 1; c.stroke(e); if (!i && br) { c.stroke(br.rim); }
      if (foam) { c.setLineDash([13, 4, 5, 5, 1, 6]); c.strokeStyle = 'rgba(233,255,251,' + foam * [0.85 * (1 - (br ? lim((h - 1.5) / 0.5, 0, 1) : 0)), 0.34, 0.2][i] + ')'; c.lineWidth = 1 + 1.6 * lim((h - 0.7) / 1.5, 0, 1); c.stroke(fo); c.setLineDash([]); }
    });
    // 잔물결: 수평선 쪽은 촘촘하고 가늘게, 앞쪽은 굵고 길게
    var deep = H - y0 - sea.drop, at = function (x, p) { var s = surf(sea.L[0], x); return s + (H - s) * Math.pow(p, 1.55); }, bk = [];
    for (i = 0; i < 6; i++) { bk.push(new Path2D()); }
    sea.R.forEach(function (r, n) {
      var p = 0.03 + 0.95 * r[1], w = (3 + 24 * p) * (0.5 + r[2]), x = (((r[0] * (W + 80) - sea.ph * (0.35 + 1.1 * p)) % (W + 80)) + W + 80) % (W + 80) - 40, tw = Math.sin(t * (0.9 + r[3]) + n);
      if (tw < -0.35) { return; }
      var y = at(x, p), q = bk[(p < 0.3 ? 0 : p < 0.62 ? 2 : 4) + n % 2]; w *= 0.6 + 0.4 * tw; q.moveTo(x - w / 2, y); q.quadraticCurveTo(x, y - 0.6 - 1.8 * p, x + w / 2, y);
    });
    for (i = 0; i < 6; i++) { c.lineWidth = [0.7, 1.1, 1.6][i >> 1]; c.strokeStyle = i % 2 ? 'rgba(2,14,24,' + [0.3, 0.42, 0.5][i >> 1] + ')' : 'rgba(150,222,220,' + [0.3, 0.2, 0.13][i >> 1] + ')'; c.stroke(bk[i]); }
    // 집어등 수면 반사: 멀수록 촘촘하고, 가까울수록 퍼지며 부서집니다
    if (!sea.off) {
      c.globalCompositeOperation = 'lighter';
      pos.forEach(function (b, n) {
        var x = b[0], k = b[1], s0 = surf(sea.L[0], x), rough = 1 + 1.3 * lim(h / 2, 0, 1), q, m;
        c.save(); c.beginPath(); c.rect(0, s0, W, H); c.clip();
        c.globalAlpha = 0.6 * (1 - 0.45 * g); c.drawImage(sea.soft, x - 80 * k, s0 - 16 * k, 160 * k, 32 * k);
        c.globalAlpha = 0.5 * (1 - 0.45 * g); c.drawImage(sea.soft, x - 24 * k, s0 - H * 0.55, 48 * k, H * 1.15); c.restore(); c.globalAlpha = 1;
        for (q = 0; q < 4; q++) {
          var d = new Path2D();
          for (m = 0; m < 15; m++) {
            var id = q * 15 + m + n * 71, p = (q + (m + 0.5) / 15) / 4, fl = Math.sin(t * (2.2 + 2 * rnd(id, 21)) + id * 1.7); if (fl < -0.45) { continue; }
            var wob = (rnd(id, 22) - 0.5) * (9 + 26 * p) * k * rough + Math.sin(t * 1.6 + p * 14) * 3 * p * k, w = (17 - 9 * p) * k * (0.35 + 0.9 * rnd(id, 23)) * (0.6 + 0.4 * fl) + 1, y = at(x, p * 0.94);
            d.moveTo(x + wob - w / 2, y); d.lineTo(x + wob + w / 2, y);
          }
          c.lineWidth = (0.9 + 0.5 * q) * Math.max(0.75, Math.sqrt(k)); c.strokeStyle = 'rgba(' + ['255,240,196', '255,220,146', '255,196,108', '236,170,92'][q] + ',' + [0.85, 0.6, 0.38, 0.2][q] * (1 - 0.4 * g) + ')'; c.stroke(d);
        }
      });
      c.globalCompositeOperation = 'source-over';
    }
    // 수면 위로 깔리는 옅은 안개, 글자 뒤는 어둡게
    c.fillStyle = vgrad(y0 - 16, y0 + 34, [[0, 'rgba(150,196,202,0)'], [0.45, 'rgba(150,196,202,.13)'], [1, 'rgba(150,196,202,0)']]); c.fillRect(0, y0 - 16, W, 50);
    c.fillStyle = vgrad(H * 0.36, H, [[0, 'rgba(2,9,16,0)'], [0.4, 'rgba(2,9,16,.4)'], [1, 'rgba(2,9,16,.66)']]); c.fillRect(0, H * 0.36, W, H * 0.64);
    if (br) {
      c.strokeStyle = 'rgba(242,255,252,' + br.pw * 0.92 + ')'; c.lineWidth = 1.2 + 1.6 * br.pw; c.stroke(br.lip);
      br.drops.forEach(function (d, i) { c.strokeStyle = 'rgba(236,255,251,' + [0.95, 0.85, 0.7][i] + ')'; c.lineWidth = [3.6, 2.5, 1.4][i]; c.stroke(d); });
    }
  }
  function tickSea(now) {
    var dt = Math.min(0.1, (now - sea.last) / 1000);
    if (dt >= 0.03) {
      sea.last = now;
      if (scrollY < hero.offsetHeight - 40) { // 밤바다가 거의 안 보이면 쉽니다
        if (hero.clientHeight !== sea.HH || hero.clientWidth !== sea.W) { buildSea(); }
        sea.h += (sea.to - sea.h) * Math.min(1, dt * 2.2);
        sea.ph += dt * (20 + 11 * Math.min(sea.h, 3)); sea.t += dt;
        paintSea();
        if (flag.w !== null) { flag.w += (flag.to - flag.w) * Math.min(1, dt * 2.2); flag.t += dt; flag.ph += dt * (1.6 + 1.25 * Math.min(flag.w, 14)); paintFlag(); }
      }
    }
    requestAnimationFrame(tickSea);
  }
  function drawSea(h) {
    if (sea.W !== hero.clientWidth || sea.HH !== hero.clientHeight) { buildSea(); }
    sea.off = h === null; $('sea').classList.toggle('off', sea.off);
    var first = sea.h === null;
    sea.to = Math.max(0, h || 0);
    if (first || calmOnly) { sea.h = sea.to; }
    paintSea();
    if (first && !calmOnly) { requestAnimationFrame(tickSea); }
  }

  /* 바람 깃발: 풍속(m/s)을 따라갑니다. 약하면 처지고, 세질수록 옆으로 펴지며 빠르고 거칠게 펄럭입니다.
     아래 이름은 보퍼트 풍력계급. 깃발은 늘 오른쪽으로 날리고, 풍향은 바람 글자 옆 화살표가 알려 줍니다.
     그림을 바꾸려면 FLAG_ART 만 다른 이미지 주소(가로 2 : 세로 1, 배경 투명)로 바꾸면 됩니다. */
  var FLAG_ART = 'data:image/webp;base64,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';
  var BFT = [[0.3, '고요'], [1.6, '실바람'], [3.4, '남실바람'], [5.5, '산들바람'], [8, '건들바람'], [10.8, '흔들바람'], [13.9, '된바람'], [17.2, '센바람'], [20.8, '큰바람'], [24.5, '큰센바람'], [28.5, '노대바람'], [32.7, '왕바람'], [999, '싹쓸바람']];
  var flag = { w: null, to: 0, t: 2, ph: 0, img: new Image(), ok: false }, FN = 26;
  flag.img.onload = function () { flag.ok = true; if (flag.w !== null) { paintFlag(); } };
  function sizeFlag() {
    var cv = $('flag'), W = sea.W, wide = sea.wide; flag.S = Math.min(window.devicePixelRatio || 1, 2);
    flag.L = wide ? 146 : W < 350 ? 56 : 78; flag.H = flag.L * 0.57;                    // 천 길이·높이
    flag.cw = flag.L * 1.32 + 14; flag.pole = wide ? 158 : W < 350 ? 88 : 104; flag.ch = flag.pole + 8; flag.top = wide ? 30 : 13; // 깃대는 하늘에 떠 있고 배까지 내려오지 않습니다
    var right = wide ? Math.max(18, (W - 1160) / 2 + 22) : 2, px = W - right - flag.L - 5; // 깃대 위치
    cv.width = Math.round(flag.cw * flag.S); cv.height = Math.round(flag.ch * flag.S);
    cv.style.cssText = 'left:' + (px - 10) + 'px;top:' + (wide ? 58 : 50) + 'px;width:' + flag.cw + 'px;height:' + flag.ch + 'px';
    $('fbox').style.cssText = 'left:' + (px + (wide ? 34 : W < 350 ? 0 : 12)) + 'px;top:' + ((wide ? 58 : 50) + flag.pole + (wide ? 4 : 1)) + 'px';
  }
  function paintFlag() {
    if (flag.HH !== sea.HH || flag.W !== sea.W) { flag.HH = sea.HH; flag.W = sea.W; sizeFlag(); }
    var c = $('flag').getContext('2d'), S = flag.S, L = flag.L, FH = flag.H, px = 10, y0 = flag.top, z = L / 80;
    c.setTransform(S, 0, 0, S, 0, 0); c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, flag.cw, flag.ch); c.imageSmoothingQuality = 'high';
    // 돌풍처럼 세기가 조금씩 오르내립니다
    var w = Math.max(0, flag.w * (1 + 0.14 * Math.sin(flag.t * 0.9) + 0.1 * Math.sin(flag.t * 2.3 + 1))), hang = Math.exp(-Math.pow(w / 4.6, 1.7)), rough = lim((w - 8) / 8, 0, 1);
    var seg = L * (1 - 0.4 * hang) / FN, amp = 0.05 + 0.42 * lim(w / 6, 0, 1) * (1 - 0.3 * lim((w - 7) / 6, 0, 1)) + 0.36 * rough, x = px + 4 * z, y = y0 + 3 * z, pts = [[x, y, FH, 0, 0]];
    for (var i = 1; i <= FN; i++) {
      var u = i / FN, k = flag.ph - u * (5 + 3.5 * rough), wob = amp * (0.3 + 0.7 * u) * (Math.sin(k) + rough * 0.65 * Math.sin(k * 2.3 + 1.3) * u);
      var ang = 1.28 * hang * (0.5 + 0.5 * Math.min(1, u * 2)) + 0.03 + wob;
      x += Math.cos(ang) * seg; y += Math.sin(ang) * seg;
      // 처졌을 때는 천이 접혀 아래쪽이 깃대로 모입니다
      pts.push([x, y, FH * (1 - 0.1 * hang * u), Math.cos(k), -hang * FH * 0.11 * u * (1 + 0.5 * Math.sin(u * 9 + flag.ph))]);
    }
    if (flag.ok) {
      var iw = flag.img.naturalWidth, ih = flag.img.naturalHeight, sw = iw / FN;
      for (i = 0; i < FN; i++) { var a = pts[i], b = pts[i + 1], cw = Math.min(sw + 3, iw - i * sw); c.save(); c.transform((b[0] - a[0]) / sw, (b[1] - a[1]) / sw, a[4] / ih, a[2] / ih, a[0], a[1]); c.drawImage(flag.img, i * sw, 0, cw, ih, 0, 0, cw, ih); c.restore(); }
      // 천 주름의 밝고 어두운 면
      c.globalCompositeOperation = 'source-atop';
      var x0 = pts[0][0], xn = Math.max(pts[FN][0], x0 + 1), gr = c.createLinearGradient(x0, 0, xn, 0), at = 0;
      pts.forEach(function (p, i) {
        var sh = 0.22 * p[3] * lim(w / 4, 0, 1) - 0.2 * hang * (0.5 + 0.5 * Math.sin(i * 1.5)); at = lim((p[0] - x0) / (xn - x0), at, 1);
        gr.addColorStop(at, sh > 0 ? 'rgba(170,215,225,' + (sh * 0.62).toFixed(3) + ')' : 'rgba(0,4,9,' + (-sh * 1.5).toFixed(3) + ')');
      });
      c.fillStyle = gr; c.fillRect(0, 0, flag.cw, flag.ch);
      c.globalCompositeOperation = 'source-over';
    }
    // 깃대: 짙은 쇠기둥, 고리, 줄
    var g = c.createLinearGradient(px - 2.2 * z, 0, px + 2.2 * z, 0); g.addColorStop(0, '#1b2830'); g.addColorStop(0.32, '#8fa3ae'); g.addColorStop(0.5, '#3d4d57'); g.addColorStop(1, '#0c141a');
    c.fillStyle = g; c.beginPath(); c.rect(px - 1.7 * z, y0 - 2, 3.4 * z, flag.pole - y0); c.arc(px, flag.pole - 2, 1.7 * z, 0, 7); c.fill();
    c.fillStyle = '#22313a'; c.fillRect(px - 2.8 * z, y0 - 3.6 * z, 5.6 * z, 2.6 * z);
    g = c.createRadialGradient(px - z, y0 - 8 * z, 0.3, px, y0 - 6.8 * z, 3.6 * z); g.addColorStop(0, '#c4d3da'); g.addColorStop(0.4, '#4d606b'); g.addColorStop(1, '#131d24');
    c.fillStyle = g; c.beginPath(); c.arc(px, y0 - 6.8 * z, 3.3 * z, 0, 7); c.fill();
    c.strokeStyle = '#7f929d'; c.lineWidth = 0.8 * z; [0.05, 0.95].forEach(function (f) { c.beginPath(); c.moveTo(px, pts[0][1] + FH * f - z); c.lineTo(pts[1][0], pts[0][1] + FH * f); c.stroke(); });
  }
  flag.img.src = FLAG_ART;
  function drawFlag(w) {
    $('fbox').hidden = $('flag').hidden = w === null;
    $('bft').textContent = w === null ? '' : BFT.filter(function (b) { return Math.round(w * 10) / 10 < b[0]; })[0][1];
    flag.to = Math.max(0, w || 0);
    if (flag.w === null || calmOnly) { flag.w = flag.to; }
    paintFlag();
  }

  /* 바닷속 장면(SVG). 단계는 바깥 class s1~s5 로만 바뀌고 움직임은 모두 CSS 입니다. s0 은 자료 없음: 회색 정지 */
  function underwater() {
    var kelp = [[7, 5, 0, 1], [21, 4, 1, .82], [172, 5, 2, 1.02], [190, 4, 1, .84], [207, 5, 0, .92], [341, 5, 2, .96], [353, 4, 1, .8]].map(function (k, n) {
      var s = '', N = 5, W = [2.6, 4.6, 5.4, 4.8, 3.2, .6];
      for (var i = N - 1; i >= 0; i--) {
        var a = W[i], b = W[i + 1];
        s = '<g class="kg" style="--i:' + i + ';--n:' + n + '"><path class="f k' + k[2] + '" d="M' + -a + ' 1Q' + (-a - 1.6) + ' -8 ' + -b + ' -16Q0 -18 ' + b + ' -16Q' + (a + 1.4) + ' -7 ' + a + ' 1Q0 3 ' + -a + ' 1Z"/><path class="rib dt" d="M0 1V-15"/>' + (s ? '<g transform="translate(0 -15)">' + s + '</g>' : '') + '</g>';
      }
      return '<g transform="translate(' + k[0] + ' 163) scale(' + k[3] + ')">' + s + '</g>';
    }).join('');
    var eyes = function (x, y, r) {
      var E = function (f) { return f(-x) + f(x); };
      return '<g class="dt">' +
        '<g class="e1">' + E(function (v) { return '<circle cx="' + v + '" cy="' + y + '" r="' + r + '" fill="#06202a"/><circle cx="' + (v + r * .3) + '" cy="' + (y - r * .35) + '" r="' + r * .38 + '" fill="#fff"/>'; }) + '<path d="M-1.4 ' + (y + 2.6) + 'q1.4 1.5 2.8 0" class="mo"/></g>' +
        '<g class="e3">' + E(function (v) { var d = v < 0 ? 1 : -1; return '<circle cx="' + v + '" cy="' + y + '" r="' + r * .9 + '" fill="#06202a"/><path class="mo" d="M' + (v - d * r * 1.4) + ' ' + (y - r * 1.9) + 'L' + (v + d * r * 1.1) + ' ' + (y - r * 1.05) + '"/>'; }) + '<path d="M-1.6 ' + (y + 3) + 'h3.2" class="mo"/></g>' +
        '<g class="e4">' + E(function (v) { var d = v < 0 ? 1 : -1; return '<path class="mo" d="M' + (v - d * r) + ' ' + (y - r) + 'L' + (v + d * r) + ' ' + y + 'L' + (v - d * r) + ' ' + (y + r) + '"/>'; }) + '<path d="M-2 ' + (y + 3.4) + 'l1-1 1 1 1-1 1 1" class="mo"/></g>' +
        '<g class="e5">' + E(function (v) { return '<circle cx="' + v + '" cy="' + y + '" r="' + r * 1.35 + '" fill="#fff"/><circle cx="' + v + '" cy="' + y + '" r="' + r * .55 + '" fill="#06202a"/>'; }) + '<ellipse cx="0" cy="' + (y + 3.8) + '" rx="1.2" ry="1.6" fill="#06202a"/></g></g>';
    };
    var arms = function (list, c, w) { return '<g class="ar">' + list.map(function (d) { return '<path class="l ' + c + '" stroke-width="' + w + '" d="' + d + '"/>'; }).join('') + '</g>'; };
    // (0,0)이 다리 끝 = 바위를 붙잡는 점
    var squid = arms(['M-5-17Q-10-9-8.5-1', 'M-2.6-16Q-4.5-8-3.5 1', 'M.3-16Q1-8 .3 1.5', 'M3.2-16Q5.5-8 4.3 1', 'M5.2-17Q10-9 9-1'], 'mint', 2.5) +
      '<path class="f mint2" d="M0-49C-11-46-17-39-14.5-33.5-10-34-7.5-32.5-6-31ZM0-49C11-46 17-39 14.5-33.5 10-34 7.5-32.5 6-31Z"/><path class="f mint" d="M-7.5-21C-9.5-32-5.5-43 0-50 5.5-43 9.5-32 7.5-21 8-15.5 4-14 0-14S-8-15.5-7.5-21Z"/><path class="dt shine" d="M-4-26Q-5-35-1-43"/><g class="dt" fill="#ff9d8a" opacity=".65"><circle cx="-6" cy="-17" r="1.3"/><circle cx="6" cy="-17" r="1.3"/></g>' + eyes(3.5, -20.5, 1.9);
    var octo = arms(['M-7-12Q-15-10-15-1Q-15 1-12.5 0', 'M-4.5-11Q-9-6-8 1', 'M-1.5-11Q-3-5-2.5 1.5', 'M1.5-11Q3-5 2.5 1.5', 'M4.5-11Q9-6 8 1', 'M7-12Q15-10 15-1Q15 1 12.5 0'], 'gold', 3.1) +
      '<path class="f gold" d="M0-35C9-35 12.5-28 11.5-21 11-16 9-13 7-11.5 3-9.5-3-9.5-7-11.5-9-13-11-16-11.5-21-12.5-28-9-35 0-35Z"/><path class="dt shine" d="M-7-24Q-7-30-2-32"/><g class="dt" fill="none" stroke="#8a5a1c" stroke-width="1"><circle cx="-7.3" cy="-12.5" r="1.5"/><circle cx="7.3" cy="-12.5" r="1.5"/></g><g class="dt" fill="#ff8a70" opacity=".6"><circle cx="-7.5" cy="-16" r="1.5"/><circle cx="7.5" cy="-16" r="1.5"/></g>' + eyes(4, -19.5, 2.1);
    var conch = '<path class="f shell" d="M-9 0C-11-5-8-10-2-11L1-15 4-11C9-10 11-5 9 0 6 2-6 2-9 0Z"/><path class="f shell2" d="M1 .8C-1-4 3-7.5 7-6 10-4 9.5 0 7.5 1Z"/><path class="dt ln" d="M-2-11Q1-9 4-11M-7.5-6.500Q-2-9 3-7M-8.8-2.500Q-5-5-.5-4"/>';
    var abal = '<path class="f foot" d="M-12 1Q0 3.5 12 1L11-1H-11Z"/><path class="f ab" d="M-12 0C-11-6-5-8.5 1-8.5 8-8.5 12-5 12 0Z"/><path class="dt" d="M-9-1.500C-7-5.5-3-6.8 2-6.8" fill="none" stroke="#8ff0dc" stroke-width="1.1" stroke-linecap="round" opacity=".8"/><g class="dt" fill="#0b2a33"><circle cx="-2" cy="-5.2" r=".8"/><circle cx="1.5" cy="-5.4" r=".9"/><circle cx="5" cy="-4.6" r=".9"/><circle cx="8" cy="-3" r=".8"/></g>';
    var st = '', bb = '', i;
    for (i = 0; i < 16; i++) { st += '<g transform="translate(0 ' + (10 + (i * 37) % 118) + ')"><path class="sk" style="--k:' + ((i * .618) % 1).toFixed(3) + ';--v:' + (.8 + (i * .37) % .6).toFixed(2) + '" d="M0 0h-12"/></g>'; }
    [[118, 104], [131, 98], [110, 96], [283, 100], [297, 94], [275, 92]].forEach(function (b, n) { bb += '<g transform="translate(' + b[0] + ' ' + b[1] + ')"><circle class="bb" style="--n:' + n + '" r="' + (1.3 + n % 3 * .6) + '"/></g>'; });
    // ---- 배경: 먼 층(저명도) → 빛 → 바닥 질감. 흐림 필터 대신 명도 차이로 원근을 냅니다
    var bk = '', pt = '', gr = '', pb = '', ri = '', cs = '', R = function (n, k) { var v = Math.sin(n * 91.7 + k * 47.3) * 9301.13; return v - Math.floor(v); };
    [[52, 96, .8], [66, 78, .7], [128, 104, .9], [143, 84, .7], [226, 92, .8], [240, 110, .95], [312, 88, .75], [326, 102, .85]].forEach(function (k, n) {
      var h = k[1] * .62; bk += '<g transform="translate(' + k[0] + ' 158)"><path class="far" style="--n:' + n + '" fill="' + (n % 2 ? '#0c3f49' : '#0f4a50') + '" opacity="' + k[2] * .8 + '" d="M-3 0C-6 ' + -h * .3 + ' 2 ' + -h * .5 + ' -2.5 ' + -h * .75 + 'Q-1 ' + -h * .95 + ' 1.5 ' + -h + 'Q3 ' + -h * .85 + ' 2 ' + -h * .65 + 'C5 ' + -h * .42 + ' -1 ' + -h * .25 + ' 3 0Z"/></g>';
    });
    for (i = 0; i < 46; i++) { gr += 'M' + (R(i, 1) * 360).toFixed(1) + ' ' + (161 + R(i, 2) * 6).toFixed(1) + 'h.01'; }
    [[40, 162, 3.4, 2], [51, 164.5, 2, 1.3], [152, 163, 2.6, 1.6], [163, 165, 3.6, 2.1], [183, 164, 2.2, 1.4], [214, 165, 3, 1.8], [225, 162.5, 1.8, 1.2], [333, 163.5, 3.2, 1.9], [345, 165.5, 2, 1.3], [104, 166, 2.4, 1.4], [272, 166, 2.8, 1.6]].forEach(function (p, n) { pb += '<ellipse cx="' + p[0] + '" cy="' + p[1] + '" rx="' + p[2] + '" ry="' + p[3] + '" fill="' + ['#2c4a4e', '#4a4a38', '#1f3a40'][n % 3] + '"/><path d="M' + (p[0] - p[2] * .6) + ' ' + (p[1] - p[3] * .55) + 'q' + p[2] * .6 + ' ' + -p[3] * .5 + ' ' + p[2] * 1.2 + ' 0" stroke="' + (n % 2 ? '#e8d09c' : '#9ff0dc') + '" stroke-width=".6" stroke-opacity=".55" fill="none" stroke-linecap="round"/>'; });
    for (i = 0; i < 16; i++) { var near = i % 3 === 0; pt += '<g transform="translate(0 ' + (14 + R(i, 3) * 128).toFixed(1) + ')"><circle class="sk pt" style="--k:' + R(i, 4).toFixed(3) + ';--v:' + (near ? 1 : .5 + R(i, 5) * .3).toFixed(2) + ';--l:1" r="' + (near ? 1.2 : .7) + '" fill="' + (i % 4 ? '#bff5ea' : '#e8d09c') + '" opacity="' + (near ? .6 : .38) + '"/></g>'; }
    [[36, 158, 1.5], [160, 160, 1.1], [216, 158, 1.7], [334, 156, 1.2]].forEach(function (b, n) { ri += '<g transform="translate(' + b[0] + ' ' + b[1] + ')"><circle class="ri" style="--n:' + n + '" r="' + b[2] + '"/></g>'; });
    // 코스틱스: 그물 모양 물빛 두 겹이 엇갈려 흐릅니다
    var net = function (k, sx, sy, y0, rows) {
      var d = '', V = function (c, r) { return [-50 + c * sx + (R(c * 3 + r * 11, k) - .5) * sx * .7 + (r % 2) * sx * .5, y0 + r * sy + (R(c * 5 + r * 7, k + 1) - .5) * sy * .9]; };
      for (var r = 0; r < rows; r++) { for (var c = 0; c * sx < 470; c++) { [[1, 0], [0, 1]].forEach(function (e, n) {
        if (R(c * 13 + r * 17 + n * 5, k + 2) < .34) { return; }
        var a = V(c, r), b = V(c + e[0], r + e[1]), m = (R(c + r * 9 + n, k + 3) - .5) * 9; d += 'M' + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + 'Q' + ((a[0] + b[0]) / 2 + m).toFixed(1) + ' ' + ((a[1] + b[1]) / 2 - 2.5 - Math.abs(m) * .4).toFixed(1) + ' ' + b[0].toFixed(1) + ' ' + b[1].toFixed(1);
      }); } }
      return d;
    };
    var glint = ''; for (i = 0; i < 15; i++) { var gx = R(i, 8) * 370 - 5, gw = 8 + R(i, 9) * 22; glint += 'M' + gx.toFixed(1) + ' ' + (2 + R(i, 10) * 9).toFixed(1) + 'q' + (gw / 2).toFixed(1) + ' ' + (i % 2 ? 2.2 : -1.8) + ' ' + gw.toFixed(1) + ' 0'; }
    cs = '<g clip-path="url(#uw-c)"><path class="ca" d="' + net(1, 27, 11, 123, 4) + '"/><path class="ca c2" d="' + net(6, 36, 14, 126, 3) + '"/></g><path class="ca c3" d="' + glint + '"/>';
    // 4·5단계에만 보이는 땀방울과 흰 물살 궤적 (생물 그림 바깥에 덧그림)
    var drop = function (x, y, r, n) { return '<g transform="translate(' + x + ' ' + y + ') rotate(' + r + ')"><path class="sd" style="--n:' + n + '" d="M0-3.6C1.5-1.4 2 0 2 1A2 2 0 0 1-2 1C-2 0-1.5-1.4 0-3.6Z"/></g>'; };
    var fx = function (w, h) { return '<g class="fx dt"><g class="wk"><path style="--n:0" d="M' + -w + ' -6Q' + (-w - 3) + ' ' + -h * .5 + ' ' + -w + ' ' + -h * 1.12 + '"/><path style="--n:1" d="M' + w + ' -9Q' + (w + 3.5) + ' ' + -h * .6 + ' ' + (w - 1) + ' ' + -h * 1.2 + '"/><path style="--n:2" d="M' + (w + 5) + ' -16Q' + (w + 7) + ' ' + -h * .6 + ' ' + (w + 4) + ' ' + -h + '"/></g><g class="sp"><path d="M' + -(w + 5) + ' ' + -h * .5 + 'Q' + -(w + 5) + ' ' + -h * .85 + ' ' + -w * .7 + ' ' + -h * 1.05 + '"/><path d="M' + -(w + 9) + ' ' + -h * .55 + 'Q' + -(w + 9) + ' ' + -h * .75 + ' ' + -(w + 4) + ' ' + -h * .9 + '"/><path d="M' + (w + 5) + ' ' + -h * .5 + 'Q' + (w + 5) + ' ' + -h * .2 + ' ' + w * .75 + ' 1"/></g>' + drop(-w - 1, -h * .62, -62, 0) + drop(-w - 4, -h * .4, -80, 1) + drop(w + 1, -h * .72, 55, 2) + '</g>'; };
    var put = function (x, y, c, body, r, over) { return '<g transform="translate(' + x + ' ' + y + ')' + (r ? ' rotate(' + r + ')' : '') + '"><g class="mv ' + c + '"><g class="tr">' + body + '</g>' + (over || '') + '</g></g>'; };
    return '<div class="uw s0" role="img" aria-label="바닷속 조류 그림"><svg viewBox="0 0 360 168"><defs><linearGradient id="uw-w" x2="0" y2="1"><stop stop-color="#1a7078"/><stop offset=".22" stop-color="#11525f"/><stop offset=".62" stop-color="#083345"/><stop offset="1" stop-color="#041823"/></linearGradient><linearGradient id="uw-m" x2="0" y2="1"><stop stop-color="#a6ffec"/><stop offset="1" stop-color="#49cdb4"/></linearGradient><linearGradient id="uw-g" x2="0" y2="1"><stop stop-color="#f7d794"/><stop offset="1" stop-color="#c98f3f"/></linearGradient><linearGradient id="uw-r" x2="0" y2="1"><stop stop-color="#38515a"/><stop offset=".4" stop-color="#1c313a"/><stop offset="1" stop-color="#0a161d"/></linearGradient><radialGradient id="uw-v" cx=".5" cy=".42" r=".72"><stop offset=".55" stop-color="#020b12" stop-opacity="0"/><stop offset="1" stop-color="#020b12" stop-opacity=".62"/></radialGradient><linearGradient id="uw-h" x2="0" y2="1"><stop offset=".45" stop-color="#2c8a8c" stop-opacity="0"/><stop offset=".8" stop-color="#2c8a8c" stop-opacity=".2"/><stop offset="1" stop-color="#2c8a8c" stop-opacity=".04"/></linearGradient><linearGradient id="uw-e"><stop stop-color="#7ff0d8"/><stop offset=".45" stop-color="#d9f2c8"/><stop offset="1" stop-color="#e8c47c"/></linearGradient><linearGradient id="uw-s" x2="0" y2="1"><stop stop-color="#2a4c4c"/><stop offset="1" stop-color="#0b2028"/></linearGradient><linearGradient id="uw-k" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="121" y2="156"><stop stop-color="#e6fff2" stop-opacity=".95"/><stop offset=".55" stop-color="#9ff0dc" stop-opacity=".4"/><stop offset="1" stop-color="#9ff0dc" stop-opacity=".12"/></linearGradient><clipPath id="uw-c"><path d="M48 168Q50 146 64 136 78 124 98 124 126 120 140 134 152 146 158 168ZM220 168Q226 142 246 130 270 118 296 128 318 138 330 168ZM0 168V161Q40 155 80 160T170 160 260 160 360 158V168Z"/></clipPath><linearGradient id="uw-l" x2="0" y2="1"><stop stop-color="#b8fff2" stop-opacity=".2"/><stop offset="1" stop-color="#b8fff2" stop-opacity="0"/></linearGradient></defs>' +
      '<g class="flip"><rect class="water" width="360" height="168"/><g class="dt"><path fill="#0d4450" d="M-5 168V128Q20 112 44 122 62 104 92 112 118 120 134 142 150 128 176 132 196 112 222 116 250 104 280 112 300 108 326 122 346 116 366 126V168Z" opacity=".75"/>' + bk + '<path fill="#0a3340" d="M-5 168V146Q24 136 50 148 96 132 150 150 190 140 226 150 280 134 366 146V168Z"/><rect width="360" height="168" fill="url(#uw-h)"/></g></g></svg><svg viewBox="0 0 360 168"><g class="flip"><g class="dt"><path class="ray" fill="url(#uw-l)" d="M40 0H66L112 130H62ZM262 0H290L340 130H300Z"/><path class="ray r2" fill="url(#uw-l)" d="M150 0H168L222 120H186ZM84 0H92L132 112H116ZM214 0H224L268 118H250Z"/></g><g class="dt">' + st + pt + '</g>' + kelp +
      '</g></svg><svg viewBox="0 0 360 168"><g class="flip"><path class="rock" d="M48 168Q50 146 64 136 78 124 98 124 126 120 140 134 152 146 158 168ZM220 168Q226 142 246 130 270 118 296 128 318 138 330 168Z"/><g class="dt"><path d="M56 154Q74 140 92 146 84 154 88 166M112 128Q104 138 118 146 132 150 134 164M236 150Q250 138 266 146 262 156 268 166M284 128Q278 136 292 142 308 148 312 162" fill="none" stroke="#04121a" stroke-opacity=".55" stroke-width="1.6" stroke-linecap="round"/><path d="M52 158Q58 142 68 135M224 158Q232 140 248 131.5" fill="none" stroke="#5fc9b8" stroke-opacity=".22" stroke-width="4" stroke-linecap="round"/><path d="M60 142Q68 131 82 128 90 125.5 100 125.2 126 121.5 139 135M230 145Q240 134 250 130.5 271 120.5 295 129.5 312 136 319 147" fill="none" stroke="url(#uw-e)" stroke-opacity=".2" stroke-width="4.5" stroke-linecap="round"/><path d="M62 140Q69 130.5 82 127.8 90 125 100 124.8 125 121.2 137 133M232 142.5Q240 133.5 250 129.8 271 119.8 295 128.8 310 134.5 317 144" fill="none" stroke="url(#uw-e)" stroke-opacity=".85" stroke-width="1.1" stroke-linecap="round"/></g>' +
      '<path class="sand" d="M0 168V161Q40 155 80 160T170 160 260 160 360 158V168Z"/><g class="dt"><path d="M0 161Q40 155 80 160T170 160 260 160 360 158" fill="none" stroke="#8fdccb" stroke-opacity=".3" stroke-width=".9"/><path d="' + gr + '" stroke="#e8d3a4" stroke-opacity=".6" stroke-width=".9" stroke-linecap="round"/>' + pb + '<rect width="360" height="168" fill="url(#uw-v)"/></g></g></svg><svg viewBox="0 0 360 168"><g class="flip"><g class="dt">' + cs + ri + '</g>' +
      put(288, 147, 'abalone', abal, 8) + put(82, 130, 'conch', conch, -12, '<g class="fx dt"><g class="sp"><path d="M-13-4Q-13-11-7-15M-16-6Q-16-10-13-13M13-6Q12 0 8 4"/></g></g>') + put(110, 124, 'octo', octo, 0, fx(15, 35)) + put(266, 125, 'squid', squid, 0, fx(13, 49)) + '<g class="dt">' + bb + '</g></g></svg></div>';
  }
  /* 물때 배지와 구간별 조류. 물때로 유속을 추정하지 않습니다.
     물때 칸 15개: 서해 7물때식 [조금, 무시, 1물 … 13물], 8물때식 [조금, 1물 … 14물]
     조류(tide_flows)는 국립해양조사원 조류예보 지점이 있는 권역(서해·남해·제주)에만 있어,
     들어온 tide_flows 가 있는 권역은 조류 화면을, 없으면 물때와 간조·만조만 보여 줍니다. 동해는 예보지점이 없습니다. */
  var FC = ['#58c7e8', '#2fd6b4', '#b7dc5a', '#ffc247', '#ff7a45'], DIR8 = ['북', '북동', '동', '남동', '남', '남서', '서', '북서'], seg4 = 0;
  var FLOW_NONE = {
    east: '동해(강릉)는 국립해양조사원 조류예보 지점이 없어 유속·유향 자료를 싣지 않습니다. 물때와 간조·만조 시각만 보여 줍니다.'
  };
  var FLOW_NONE_GENERIC = '조류 관측소 미제공 · 이 권역은 오늘 조류 유속·유향 자료가 없어 수치를 비워 둡니다. 물때와 간조·만조 시각만 보여 줍니다.';
  function stationName(s) { return String(s || '').replace(/\s*\([^)]*\)\s*$/, '').trim(); }
  function stationCode(s) { return String(s || '').replace(/\s*\(([^)]*)\)\s*$/, ' $1').trim(); }
  /* 채비 시뮬레이터로 지금 화면 값을 넘깁니다. 받은 값만 싣고, 없는 값은 빼서 시뮬레이터가 '자료 없음'으로 보여 주게 합니다. */
  var simLv = null;
  function simLink(r, f) {
    var a = $('simgo'), q = ['sea', r.id], say = [r.short ? r.short.split('·')[0] : ''], P = function (k, v, d) { v = num(v); if (v !== null && v >= 0) { q.push(k + Math.round(v * d)); } };
    /* 해루질 화면에서는 지금 바람·파고·기온을 해루질 게임으로 넘깁니다. 바람 값이 없으면 버튼을 감춥니다. */
    var hw = num(r.wind_ms), hae = mode === 'hae'; a.hidden = hae && hw === null;
    a.querySelector('b').textContent = hae ? '이 날씨에 해루질 나가 보기' : '이 바다에 채비 내려 보기';
    if (hae) {
      if (hw === null) { return; }
      var hq = new URLSearchParams({ w: hw }), hs = ['바람 ' + hw.toFixed(1) + 'm/s'];
      [['a', r.wind_deg], ['h', r.wave_m], ['c', r.air_temp_c], ['f', r.feels_like_c]].forEach(function (x) { if (num(x[1]) !== null) { hq.set(x[0], num(x[1])); } });
      if (r.time) { hq.set('t', String(r.time).replace(/\D/g, '').slice(0, 12)); }
      if (num(r.wave_m) !== null) { hs.push('파고 ' + num(r.wave_m).toFixed(1) + 'm'); }
      if (num(r.feels_like_c) !== null) { hs.push('체감 ' + Math.round(num(r.feels_like_c)) + '도'); }
      a.href = 'haerujil.html#' + hq.toString(); $('simgo-t').textContent = hs.join(' · ') + ' 그대로 (게임)'; return;
    }
    P('h', r.wave_m, 10); P('w', r.wind_ms, 10); P('a', r.wind_deg, 1);
    if (f && num(f.kn) !== null && num(f.deg) !== null) { P('k', f.kn, 10); P('b', f.deg, 1); q.push('s' + seg4); say.push(['들물1', '썰물1', '들물2', '썰물2'][seg4]); }
    if (r.tide_name === '조금') { q.push('m0'); } else if (r.tide_name === '무시') { q.push('m16'); } else { P('m', r.tide_no, 1); }
    if (simLv !== null) { q.push('v' + simLv); }
    if (r.time) { q.push('t' + String(r.time).replace(/\D/g, '').slice(0, 12)); }
    if (num(r.wave_m) !== null) { say.push('파고 ' + num(r.wave_m).toFixed(1) + 'm'); }
    if (num(r.wind_ms) !== null) { say.push('바람 ' + num(r.wind_ms).toFixed(1) + 'm/s'); }
    a.href = 'rig-sim.html#' + q.join('-'); $('simgo-t').textContent = say.filter(Boolean).join(' · ') + ' 그대로';
  }

  function drawTide() {
    var id = here(), r = region(id), tn = num(r.tide_no), nm = r.tide_name || '', sys7 = r.tide_system !== '8물때식', pos, dots = '';
    if (nm === '조금') { pos = 0; } else if (nm === '무시') { pos = 1; } else if (tn !== null && tn % 1 === 0 && tn >= 1 && tn <= (sys7 ? 13 : 14)) { pos = sys7 ? tn + 1 : tn; } else { pos = -1; }
    for (var i = 0; i < 15; i++) { dots += '<u' + (i === pos ? ' class="on"' : '') + '></u>'; }
    var label = r.tide_label || (nm === '조금' || nm === '무시' ? nm : tn !== null ? tn + '물' : '');
    $('mul').className = 'mul' + (pos < 0 ? ' none' : ''); $('mul-v').innerHTML = pos < 0 ? '물때 미확인' : esc(label); $('mul-d').innerHTML = dots;

    var flows = Array.isArray(r.tide_flows) && r.tide_flows.some(function (x) { return x && num(x.kn) !== null; }) ? r.tide_flows : null;
    // 구간(들물2·썰물2)이 없는 권역은 빈 탭을 감추고, 빈 값에 머물던 선택은 첫 유효 구간으로 옮깁니다
    if (flows && !(flows[seg4] && num(flows[seg4].kn) !== null)) {
      seg4 = 0;
      for (var fi = 0; fi < flows.length; fi++) { if (flows[fi] && num(flows[fi].kn) !== null) { seg4 = fi; break; } }
    }
    $('tabs').querySelectorAll('button').forEach(function (b, i) { var has = !flows || (!!flows[i] && num(flows[i].kn) !== null); b.hidden = !has; b.disabled = !has; });
    var ts = stationName(r.tide_station), fs = stationName(r.flow_station);
    $('tide-basis').textContent = flows
      ? (ts || '조석') + ' 조석' + (fs ? ' · ' + fs + ' 조류 기준' : ' · 조류 기준')
      : (ts || '조석') + ' 조석 기준';

    // 조류 자료가 있는 권역만 구간 탭·단계·유속 칸을 보여 주고, 없으면 간조·만조 시각으로 바꿔 답니다
    var hf = r.obs_flow || {}, hv = num(hf.speed_kn), hd = num(hf.dir_deg);
    $('tabs').hidden = !flows; $('steps').hidden = !flows; $('vals-flow').hidden = !flows;
    $('vals-tide').hidden = !!flows; $('flow-note').hidden = !!flows; $('hf-obs').hidden = !(flows && hv !== null);
    document.querySelectorAll('.only-flow').forEach(function (e) { e.hidden = !flows; });
    document.querySelectorAll('.only-west').forEach(function (e) { e.hidden = !(flows && id === 'west'); });
    document.querySelectorAll('.only-region').forEach(function (e) { e.hidden = !!flows; });

    var f = (flows ? flows[seg4] : null) || {}, v = num(f.kn), deg = num(f.deg), st;
    if (v !== null && v < 0) { v = null; }
    st = v === null ? 0 : Math.min(5, Math.floor(v / 0.5 + 1e-6) + 1);
    $('fl-v').innerHTML = v === null ? BLANK : v.toFixed(1) + '노트'; $('fl-t').innerHTML = f.peak ? esc(f.peak) : '미확인';
    $('fl-d').innerHTML = deg === null ? BLANK : DIR8[Math.round(((deg % 360) + 360) % 360 / 45) % 8] + '쪽<svg viewBox="0 0 16 16" aria-hidden="true" style="transform:rotate(' + deg + 'deg)"><path d="M8 1l5 13-5-3-5 3z"/></svg>';
    var sv = $('uwbox').firstChild; sv.setAttribute('class', 'uw s' + st + (flows && seg4 % 2 ? ' ebb' : '')); sv.setAttribute('aria-label', st ? '조류 ' + st + '단계 바닷속 그림' : '조류 자료 없음');
    $('steps').querySelectorAll('li').forEach(function (e, i) { var on = !!flows; e.className = on && i + 1 === st ? 'on now' : on && i + 1 < st ? 'on' : ''; if (on) { e.style.setProperty('--k', FC[Math.max(0, st - 1)]); } else { e.style.removeProperty('--k'); } if (on && i + 1 === st) { e.setAttribute('aria-current', 'true'); } else { e.removeAttribute('aria-current'); } });
    $('hf-obs').innerHTML = hv === null ? '' : esc((hf.name || 'HF레이더') + ' ' + (hf.time || '') + ' 관측') + ' · 실측 표층 흐름 ' + hv.toFixed(1) + '노트 · ' + (hd === null ? '방향 미확인' : DIR8[Math.round(((hd % 360) + 360) % 360 / 45) % 8] + '쪽');

    var joinTide = function (a) { return Array.isArray(a) && a.length ? a.map(esc).join(' · ') : '<span class="na" title="조석예보 자료를 불러오지 못했습니다">확인 불가</span>'; };
    var tideNa = !(Array.isArray(r.low_tide) && r.low_tide.length) && !(Array.isArray(r.high_tide) && r.high_tide.length);
    $('tt-low').innerHTML = joinTide(r.low_tide); $('tt-high').innerHTML = joinTide(r.high_tide);
    $('flow-note').textContent = flows ? '' : (FLOW_NONE[id] || FLOW_NONE_GENERIC) + (tideNa ? ' 오늘은 조석예보 연결이 되지 않아 간조·만조 시각을 확인하지 못했습니다. 국립해양조사원 조석예보에서 직접 확인하세요.' : '');
    $('rule-tide-src').innerHTML = flows
      ? '자료: 물때·간조·만조는 국립해양조사원 조석예보(' + esc(stationCode(r.tide_station)) + '), 유속·유향·최강유속 시각은 조류예보 최강창낙조 및 전류(' + esc(stationCode(r.flow_station)) + ')' + (hv === null ? '' : ', 실측 표층 흐름은 ' + esc(hf.name || 'HF레이더') + ' 최신 관측') + '입니다.'
      : '자료: 물때·간조·만조는 국립해양조사원 조석예보(' + esc(stationCode(r.tide_station)) + ')입니다. ' + esc(FLOW_NONE[id] || FLOW_NONE_GENERIC);
    press($('tabs'), String(seg4));
    simLink(r, f);
  }
  $('uwbox').innerHTML = underwater();
  // 화면 밖에서는 멈춰 배터리를 아낍니다
  if (window.IntersectionObserver) { new IntersectionObserver(function (e) { $('uwbox').classList.toggle('rest', !e[0].isIntersecting); }).observe($('uwbox')); }

  var data = JSON.parse($('sea-now-fallback').textContent);
  var cur = 'west', mode = 'fish', cat = 'ceph';
  function here() { return mode === 'hae' ? 'west' : cur; }
  try { cur = localStorage.getItem('seaRegion') || cur; } catch (e) {}
  // 메인 요약 카드에서 넘어온 권역(sea-live.html?r=east)을 우선 적용합니다
  try {
    var qr = new URLSearchParams(location.search).get('r');
    if (qr) { cur = qr; }
  } catch (e) {}
  if (!/^(west|east|south|jeju)$/.test(cur)) { cur = 'west'; }
  try { localStorage.setItem('seaRegion', cur); } catch (e) {}

  function region(id) { return data.regions.filter(function (r) { return r.id === id; })[0] || { id: id, name: '' }; }
  // 자료 날짜가 오늘(KST)에서 며칠 전인지. 시각을 모르면 null
  function age(r) {
    var k = kst(r.time) || kst(data.updated_at);
    return k ? Math.floor((Date.now() + 324e5) / 864e5) - Math.floor(k.getTime() / 864e5) : null;
  }

  function judge(s, r) {
    var t = num(r.sst_c), w = num(r.wind_ms), h = num(r.wave_m), n = age(r), f = [];
    function add(l, why) { f.push([l, why]); }
    if (r.alert) { add(0, '특보 발효: ' + esc(r.alert)); }
    if (h === null) { add(0, '파고 자료 없음'); }
    else if (h >= 1.5) { add(0, '파고 ' + wave(h) + ', 1.5m 이상'); }
    if (w === null) { add(0, '바람 자료 없음'); }
    else if (w >= 8) { add(0, '바람 ' + w.toFixed(1) + 'm/s, 8m/s 이상 강풍'); }
    if (s.a) {
      if (t === null) { add(0, '수온 자료 없음'); }
      else if (!within(t, s.a)) { add(0, '수온 ' + t.toFixed(1) + '℃, 활성 ' + rng(s.a, '℃') + '보다 ' + (t < s.a[0] ? '낮음' : '높음')); }
    }
    if (h > 1 && h < 1.5) { add(1, '파고 ' + wave(h) + ', 1m 넘어 불편'); }
    if (w > 5 && w < 8) { add(1, '바람 ' + w.toFixed(1) + 'm/s, 5m/s 넘어 주의'); }
    if (s.a && t !== null && within(t, s.a) && !within(t, s.o)) { add(1, '수온 ' + t.toFixed(1) + '℃, 최적 ' + rng(s.o, '℃') + ' 밖'); }
    var tn = num(r.tide_no);
    if (s.t && tn !== null && !within(tn, s.t)) { add(1, tn + '물, 좋은 물때 ' + rng(s.t, '물') + ' 밖'); }
    f.sort(function (a, b) { return a[0] - b[0]; });
    if (f.length && f[0][0] === 0) { return f[0]; }
    if (!s.a) { return [1, '수온 기준 없음' + (f.length ? ' · ' + f[0][1].split(',')[0] + ' 주의' : ' · 바람·파고는 무난')]; }
    if (f.length) { return f[0]; }
    if (n !== 0) { return [1, '수온 ' + t.toFixed(1) + '℃ 최적이나 오늘 자료 아님']; }
    return [2, '수온 ' + t.toFixed(1) + '℃ 최적 · 바람·파고 무난'];
  }

  function judgeHae(s, r) {
    var w = num(r.wind_ms), h = num(r.wave_m), tn = num(r.tide_no), k = new Date(Date.now() + 324e5), d = (k.getUTCMonth() + 1) * 100 + k.getUTCDate();
    if (r.alert) { return [0, '특보 발효: ' + esc(r.alert)]; }
    if (s.ban && within(d, s.ban)) { return [0, '금어기 기간, 지역별 날짜 확인']; }
    if (h === null || w === null) { return [0, (h === null ? '파고' : '바람') + ' 자료 없음']; }
    if (h >= 1.5) { return [0, '파고 ' + wave(h) + ', 1.5m 이상']; }
    if (w >= 8) { return [0, '바람 ' + w.toFixed(1) + 'm/s, 8m/s 이상 강풍']; }
    if (!Array.isArray(r.low_tide) || !r.low_tide.length) { return [0, (s.ban ? '금어기는 아님 · ' : '') + '간조 시각 미확인']; }
    if (age(r) !== 0) { return [1, '오늘 자료가 아님']; }
    if (h > 1) { return [1, '파고 ' + wave(h) + ', 1m 넘어 주의']; }
    if (w > 5) { return [1, '바람 ' + w.toFixed(1) + 'm/s, 5m/s 넘어 주의']; }
    if (!s.w || tn === null) { return [1, '바람·파고 무난 · ' + (s.w ? '오늘 물때 미확인' : '권장 물때 기준 없음')]; }
    return within(tn, s.w) ? [2, tn + '물, 권장 물때 · 바람·파고 무난'] : [1, tn + '물, 권장 ' + rng(s.w, '물') + ' 밖'];
  }

  function drawSummary() {
    var r = region(here()), n = age(r), best = 0, names = [], html = '';
    if (mode === 'hae') {
      HAE.forEach(function (s) {
        var j = judgeHae(s, r);
        if (j[0] > best) { best = j[0]; names = []; }
        if (j[0] === best) { names.push(s.n); }
        html += '<tr class="hr lv-' + LV[j[0]][0] + '"><th scope="row">' + pic(s.k) + '<b>' + s.n + '</b>' + (s.s ? '<small>' + s.s + '</small>' : '') + '<span class="why">' + j[1] + '</span></th><td>' + lamp(j[0]) + LV[j[0]][1] + '</td></tr>' +
          '<tr class="hd"><td colspan="2"><dl><dt>금어기</dt><dd>' + (s.c || '확인 필요') + '</dd><dt>금지체장</dt><dd>' + (s.z || '확인 필요') + '</dd><dt>권장 물때</dt><dd>' + (s.m || s.l ? '사리/조금 ' + (s.m || '미설정') + ' · 간조 전후 ' + (s.l || '미설정') : '정해진 기준 없음') + '</dd></dl></td></tr>';
      });
    } else { (cat === 'ceph' ? ['gap', 'jju', 'nak', 'oct', 'muni'] : ['ureok', 'gwang', 'gamseong', 'bengeo', 'chamdom']).forEach(function (key) {
      var oct = key === 'oct', s = oct ? (cur === 'east' ? SP.pi : SP.dol) : SP[key], j = judge(s, r), label = oct ? '문어' : s.n;
      if (j[0] > best) { best = j[0]; names = []; }
      if (j[0] === best) { names.push(label); }
      html += '<tr class="lv-' + LV[j[0]][0] + '"><th scope="row">' + pic(key) + '<b>' + label + '</b>' + (oct ? '<small>' + s.n + ' 기준</small>' : (cat === 'fin' || key === 'muni') ? '<small>지역 적합도 확인 중</small>' : '') +
        '<span class="why">' + j[1] + '</span></th><td class="fx"><span class="tl">' + therm(s, num(r.sst_c)) + '<span class="lt">' + lamp(j[0]) + '<span>' + LV[j[0]][1] + '</span></span></span></td></tr>';
    }); }
    $('sum').innerHTML = html;

    var head, k = kst(r.time) || kst(data.updated_at), t = num(r.sst_c), w = num(r.wind_ms), h = num(r.wave_m);
    if (n !== 0) { best = 0; head = '오늘 판단 보류'; }
    else if (best === 2) { head = names.join('·') + ' 좋음'; }
    else if (best === 1) { head = '무리하지 말 것'; }
    else { head = '오늘은 보류'; }
    var when = !k ? '자료 시각 미확인' : n === 0 ? '오늘 ' + k.getUTCHours() + '시 자료' + (r.alert === '' || r.alert ? '' : ' · 특보 미확인 (기상청 공식 확인)') : '아래는 ' + md(k) + ' ' + k.getUTCHours() + '시' + (n > 0 ? '(' + n + '일 전)' : '') + ' 자료로 본 결과입니다';
    $('verdict').className = 'lv-' + LV[best][0]; simLv = best;
    $('verdict').innerHTML = '<strong>' + signal(best) + '<span>' + head + '</span></strong><span class="w">' + when + '</span>';
    var dg = num(r.wind_deg);
    $('bigt').innerHTML = bigTherm(t);
    $('dials').innerHTML = '<div><dt>수온</dt><dd>' + (t === null ? BLANK : t.toFixed(1) + '<small>℃</small>') + '</dd></div><div><dt>파고</dt><dd>' + (h === null ? BLANK : wave(h).slice(0, -1) + '<small>m</small>') +
      '</dd></div><div><dt>바람 ' + esc(r.wind_dir || '') + (dg === null ? '' : '<svg viewBox="0 0 16 16" aria-hidden="true" style="transform:rotate(' + (dg + 180) + 'deg)"><path d="M8 1l5 13-5-3-5 3z"/></svg>') + '</dt><dd>' + (w === null ? BLANK : w.toFixed(1) + '<small>m/s</small>') + '</dd></div>';
    // 현재 기온·체감온도 (모르는 값은 자료 없음)
    var at = num(r.air_temp_c), fl = num(r.feels_like_c);
    $('air-t').innerHTML = at === null ? BLANK : at.toFixed(1) + '<small>℃</small>';
    $('air-f').innerHTML = fl === null ? BLANK : fl.toFixed(1) + '<small>℃</small>';
    drawSea(h); drawFlag(w);

    $('d-alert').innerHTML = r.alert === '' ? '없음' : r.alert ? esc(r.alert) : '<span class="alert-na"><b>특보 미확인</b><a class="link" href="https://www.weather.go.kr/w/wnuri-fct/weather/warning.do" target="_blank" rel="noopener">기상청 공식 확인</a></span>';
    $('d-tide').innerHTML = r.tide_label ? esc(r.tide_label) : r.tide_name === '조금' || r.tide_name === '무시' ? esc(r.tide_name) : num(r.tide_no) === null ? '미확인' : num(r.tide_no) + '물';
    $('d-low').innerHTML = Array.isArray(r.low_tide) && r.low_tide.length ? r.low_tide.map(esc).join('<br>') : '<span class="na" title="조석예보 자료를 불러오지 못했습니다">확인 불가</span>';
  }

  // 8일 전망(수온·파고 예보 한계) + 9~16일째 바람: 날짜별 하루 최대 파고·바람과 평균 수온을 같은 신호등 기준에 넣습니다. 물때·특보·간조는 예보에 없어 빠집니다
  function drawWeek() {
    var r = region(here()), list = Array.isArray(r.daily) ? r.daily : [], base = new Date(Date.now() + 324e5), hae = mode === 'hae', days = [], i, any = false;
    for (i = 0; i < 16; i++) {
      var d = new Date(base.getTime() + i * 864e5), iso = d.toISOString().slice(0, 10), v = list.filter(function (x) { return x && x.date === iso; })[0] || {};
      var o = { d: d, w: d.getUTCDay(), t: num(v.sst_c), h: num(v.wave_max_m), b: num(v.wind_max_ms) }; o.has = o.t !== null || o.h !== null || o.b !== null; any = any || (i < 8 && o.has); days.push(o);
    }
    var far = days.splice(8), farAny = far.some(function (o) { return o.b !== null; });
    var td = function (i) { return i ? '' : ' class="td"'; }, W = '일월화수목금토', good = [];
    var headRow = function (list, k0) { return '<tr><th scope="col"><span class="sr-only">항목</span></th>' + list.map(function (o, i) { i += k0; return '<th scope="col"' + td(i) + '><span class="' + (o.w === 6 ? 'sat' : o.w === 0 ? 'sun' : '') + '">' + (i ? W[o.w] : '오늘') + '</span><b>' + o.d.getUTCDate() + '</b></th>'; }).join('') + '</tr>'; };
    $('wk-h').innerHTML = headRow(days, 0); $('wk-h2').innerHTML = headRow(far, 8);
    $('wk-b2').innerHTML = '<tr class="nm first"><th scope="row">바람 m/s</th>' + (farAny ? far.map(function (o) { return '<td' + (o.b >= 8 ? ' class="hot"' : '') + '>' + (o.b === null ? BLANK_S : o.b.toFixed(1)) + '</td>'; }).join('') : '<td colspan="8">' + BLANK_S + '</td>') + '</tr>';
    var rows = hae ? '' : (cat === 'ceph' ? ['gap', 'jju', 'nak', 'oct', 'muni'] : ['ureok', 'gwang', 'gamseong', 'bengeo', 'chamdom']).map(function (key) {
      var oct = key === 'oct', s = oct ? (cur === 'east' ? SP.pi : SP.dol) : SP[key], nm = oct ? s.n : s.n;
      return '<tr><th scope="row">' + nm + '</th>' + days.map(function (o, i) {
        if (o.h === null || o.b === null || (s.a && o.t === null)) { return '<td' + td(i) + '><i class="gone"></i><span class="sr-only">자료 없음</span></td>'; }
        var l = judge(s, { sst_c: o.t, wave_m: o.h, wind_ms: o.b, time: data.updated_at })[0];
        if (l === 2) { good.push([i, nm]); }
        return '<td' + td(i) + '>' + lamp(l) + '<span class="sr-only">' + LV[l][1] + '</span></td>';
      }).join('') + '</tr>';
    }).join('');
    [['수온 ℃', 't', function (v) { return v.toFixed(1); }], ['파고 m', 'h', function (v) { return v.toFixed(1); }], ['바람 m/s', 'b', function (v) { return v.toFixed(1); }]].forEach(function (n, k) {
      rows += '<tr class="nm' + (k ? '' : ' first') + '"><th scope="row">' + n[0] + '</th>' + (any ? days.map(function (o, i) { return '<td class="' + (i ? '' : 'td ') + (n[1] === 'b' && o.b >= 8 ? 'hot' : '') + '">' + (o[n[1]] === null ? BLANK_S : n[2](o[n[1]])) + '</td>'; }).join('') : '<td colspan="8">' + BLANK_S + '</td>') + '</tr>';
    });
    $('wk-b').innerHTML = rows;
    var by = {}; good.forEach(function (g) { (by[g[0]] = by[g[0]] || []).push(g[1]); });
    var k = kst(data.updated_at), txt = Object.keys(by).map(function (i) { return days[i].d.getUTCDate() + '일(' + W[days[i].w] + ') ' + by[i].join('·'); }).join(', ');
    $('wk-sum').innerHTML = esc(r.name) + ' · ' + (!any ? '8일 예보 없음' : hae ? '8일치 간조 시각이 없어 어종별 전망은 비워 둡니다' : txt ? '좋음: ' + txt : '8일 안에 좋음인 어종이 없습니다');
    $('wk-note').innerHTML = '예보모델 값입니다. 파고와 바람은 하루 중 가장 큰 값이라 위의 지금 판정보다 엄격합니다. 뒤로 갈수록 빗나가기 쉽고 특보·물때는 들어 있지 않습니다. 수온과 파고 예보는 8일까지만 나와서 그 뒤는 바람만 보여 줍니다. 빨간 숫자는 바람 8m/s 이상입니다.' + (any && k ? ' ' + md(k) + ' ' + p2(k.getUTCHours()) + ':' + p2(k.getUTCMinutes()) + ' 갱신.' : '');
  }

  function drawTrend() {
    var r = region(here()), hist = Array.isArray(r.sst_history) ? r.sst_history.slice(-3) : [];
    var pts = hist.map(function (x) { var k = kst(x.date); return { d: k ? md(k) : '', v: num(x.sst_c) }; });
    var real = pts.some(function (x) { return x.v !== null; }), sample = !real && SHOW_SAMPLE && !Array.isArray(r.sst_history);
    if (!real) { pts = sample ? SAMPLE : [{ d: '그제', v: null }, { d: '어제', v: null }, { d: '오늘', v: null }]; }
    while (pts.length < 3) { pts.unshift({ d: '', v: null }); }

    $('tr-name').textContent = r.name + ' 표층수온';
    $('tr-tag').textContent = real ? '모델값' : sample ? '[샘플]' : '자료 없음';
    $('tr-note').textContent = real ? '' : sample ? '화면 예시용 숫자입니다. 실제 수온이 아니며 신호등에도 쓰지 않습니다.' : '최근 3일 자료가 아직 없습니다.';
    $('tr-note').hidden = real;

    var W = Math.max(240, $('chart').clientWidth + (innerWidth < 760 ? 36 : 0)), H = 196, top = 50, bot = 118;
    var vs = pts.map(function (x) { return x.v; }).filter(function (v) { return v !== null; });
    var lo = Math.min.apply(0, vs), hi = Math.max.apply(0, vs), mid = (lo + hi) / 2, half = Math.max((hi - lo) / 2, 0.5);
    var X = function (i) { return W * (i * 2 + 1) / 6; }, Y = function (v) { return bot - (v - mid + half) / (2 * half) * (bot - top); };
    var fill = '', line = '', dots = '', say = [];
    pts.forEach(function (q, i) {
      var x = X(i);
      dots += '<text x="' + x + '" y="184" text-anchor="middle">' + q.d + '</text>';
      if (q.v === null) { dots += '<text x="' + x + '" y="96" text-anchor="middle">자료 없음</text>'; say.push(q.d + ' 자료 없음'); return; }
      if (i && pts[i - 1].v !== null) { fill += '<path d="M' + (i === 1 ? 0 : X(i - 1)) + ' 160V' + Y(pts[i - 1].v) + 'H' + X(i - 1) + 'L' + x + ' ' + Y(q.v) + 'H' + (i === 2 ? W : x) + 'V160Z"/>'; line += '<line x1="' + X(i - 1) + '" y1="' + Y(pts[i - 1].v) + '" x2="' + x + '" y2="' + Y(q.v) + '"/>'; }
      dots += '<circle cx="' + x + '" cy="' + Y(q.v) + '" r="6" fill="#ffd36b" stroke="#090c12" stroke-width="2"/><text class="v" x="' + x + '" y="' + (Y(q.v) - 14) + '" text-anchor="middle">' + q.v.toFixed(1) + '℃</text>';
      say.push(q.d + ' ' + q.v.toFixed(1) + '도');
    });
    $('chart').innerHTML = '<svg height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + (sample ? '샘플. ' : '') + say.join(', ') + '"><line x1="0" x2="' + W + '" y1="160" y2="160" stroke="rgba(216,185,121,.3)"/><defs><linearGradient id="tg" x2="0" y2="160" gradientUnits="userSpaceOnUse"><stop offset=".25" stop-color="#2fd6c0" stop-opacity=".6"/><stop offset="1" stop-color="#1779b8" stop-opacity="0"/></linearGradient></defs><g fill="url(#tg)">' + fill + '</g><g stroke="#ffd36b" stroke-width="3"' + (sample ? ' stroke-dasharray="5 5"' : '') + '>' + line + '</g>' + dots + '</svg>';

    var card = function (l, a, b) {
      var none = a.v === null || b.v === null, d = none ? 0 : Math.round((b.v - a.v) * 10) / 10;
      return '<div><dt>' + l + '</dt><dd>' + (none ? BLANK : (d > 0 ? '▲ ' : d < 0 ? '▼ ' : '') + Math.abs(d).toFixed(1) + '℃') + (sample ? '<span class="s">[샘플]</span>' : '') + '</dd></div>';
    };
    $('cmp').innerHTML = card(real ? '첫날→둘째' : '그제→어제', pts[0], pts[1]) + card(real ? '둘째→셋째' : '어제→오늘', pts[1], pts[2]) + card('3일 전체', pts[0], pts[2]);
  }

  function drawRegions() {
    var k = kst(data.updated_at);
    $('stamp').innerHTML = k ? k.getUTCFullYear() + '.' + p2(k.getUTCMonth() + 1) + '.' + p2(k.getUTCDate()) + ' ' + p2(k.getUTCHours()) + ':' + p2(k.getUTCMinutes()) + ' 갱신' : '갱신 시각 미확인';
    $('regs').innerHTML = data.regions.map(function (r) {
      var t = num(r.sst_c), h = num(r.wave_m), w = num(r.wind_ms);
      var nm = String(r.name || '').split('·');
      return '<li><div class="col"><div class="t">' + (t === null ? BLANK : t.toFixed(1) + '<span>℃</span>') + '</div>' + (t === null ? '' : '<i style="--k:' + (t < 8 ? '#2f8fe8' : t < 13 ? '#1fb8c9' : t < 18 ? '#2fd69f' : '#ffb347') + ';height:' + Math.max(2, Math.min(100, t / 30 * 100)) * (innerWidth < 760 ? 1 : 1.6) + 'px"></i>') + '</div><h3>' + esc(nm[0]) + '</h3><p class="pl">' + (esc(nm[1] || '') || '&nbsp;') + '</p><p>파고 ' + (h === null ? BLANK : wave(h)) + '</p><p>' + (w === null ? '바람 ' + BLANK : esc(r.wind_dir || '바람') + '<br>' + w.toFixed(1) + 'm/s') + '</p></li>';
    }).join('');
  }

  function press(box, id) { box.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.id === id)); }); }
  function draw() { press($('seg'), here()); press($('cat'), mode === 'hae' ? 'hae' : cat); $('rule-fish').hidden = mode === 'hae'; $('rule-hae').hidden = mode !== 'hae';
    // 해루질은 서해 자료만 있어 다른 권역은 잠급니다
    $('seg').querySelectorAll('button').forEach(function (b) { b.disabled = mode === 'hae' && b.dataset.id !== 'west'; }); $('key').hidden = mode === 'hae'; drawSummary(); drawTide(); drawWeek(); drawTrend(); drawRegions(); }

  $('guide').innerHTML = ['gap', 'jju', 'nak', 'dol', 'pi', 'muni', 'ureok', 'gwang', 'gamseong', 'bengeo', 'chamdom'].map(function (key) {
    var s = SP[key], row = function (l, v, c) { return '<div' + (c ? ' class="w"' : '') + '><dt>' + l + '</dt><dd>' + v + '</dd></div>'; };
    return '<li><h3>' + s.n + '</h3>' + therm(s, null) + '<dl>' + row('최적', rng(s.o, '℃')) + row('활성', rng(s.a, '℃')) + row('물때', rng(s.t, '물')) + row('금지체장', s.z || '확인 필요') + row('금어기', s.c || '확인 필요', true) + '</dl>' + (s.d ? '<p>' + s.d + '</p>' : '') + '</li>';
  }).join('');

  $('tabs').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { seg4 = +b.dataset.id; drawTide(); } });
  $('cat').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { mode = b.dataset.id === 'hae' ? 'hae' : 'fish'; if (mode === 'fish') { cat = b.dataset.id; } draw(); } });
  $('seg').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) { return; }
    cur = b.dataset.id;
    try { localStorage.setItem('seaRegion', cur); } catch (x) {}
    draw();
  });
  draw();
  var rw = innerWidth;
  addEventListener('resize', function () { if (innerWidth !== rw) { rw = innerWidth; draw(); } });
  if (window.fetch) {
    fetch('static/data/sea-now.json', { cache: 'no-store' })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (d) { if (d && Array.isArray(d.regions) && d.regions.length) { data = d; draw(); } })
      .catch(function () {});
  }

  /* 윈디 */
  var OV = { wind: ['wind', 'ecmwf'], waves: ['waves', 'ecmwfWaves'], swell: ['swell1', 'ecmwfWaves'], sst: ['sst', 'ecmwf'] };
  var RG = { all: [36.3, 127.8, 6], west: [37.45, 126.45, 7], east: [37.78, 129.0, 7], south: [34.75, 128.35, 7], jeju: [33.5, 126.53, 7] };
  var st = { ov: 'wind', rg: 'all' };
  function windy(reload) {
    var o = OV[st.ov], r = RG[st.rg];
    press($('ov'), st.ov); press($('rg'), st.rg);
    $('windy-open').href = 'https://www.windy.com/?' + o[0] + ',' + r.join(',');
    if (reload) {
      $('windy-frame').src = 'https://embed.windy.com/embed2.html?' + new URLSearchParams({
        lat: r[0], lon: r[1], detailLat: r[0], detailLon: r[1], width: '1200', height: '560', zoom: r[2], level: 'surface', overlay: o[0], product: o[1],
        menu: 'true', message: 'true', marker: 'true', calendar: 'now', pressure: 'true', type: 'map', location: 'coordinates', detail: '', metricWind: 'm/s', metricTemp: '\u00b0C', radarRange: '-1'
      });
    }
  }
  ['ov', 'rg'].forEach(function (id) {
    $(id).addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { st[id] = b.dataset.id; windy(true); } });
  });
  windy(false);

  /* 모바일 메뉴 */
  var tg = document.querySelector('.nav-toggle'), nav = $('site-nav');
  function menu(open) { nav.classList.toggle('is-open', open); tg.setAttribute('aria-expanded', String(open)); tg.setAttribute('aria-label', open ? '메뉴 닫기' : '메뉴 열기'); }
  tg.addEventListener('click', function () { menu(!nav.classList.contains('is-open')); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { menu(false); } });
  document.addEventListener('click', function (e) { if (!e.target.closest('#site-nav,.nav-toggle')) { menu(false); } });
})();
