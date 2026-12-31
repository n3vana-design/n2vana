/* 홈 히어로 — 오늘 바다 상황 요약 카드 + 홈 화면에 추가(PWA) 버튼
   · 카드: static/data/sea-now.json 을 읽어 4권역(서해·동해·남해·제주)을 갈아 끼웁니다.
     빌드 시점 값이 HTML 에 먼저 그려져 있고, 파일을 못 읽으면 그 값을 그대로 둡니다.
   · 설치 버튼: standalone(이미 홈 화면 앱)이면 숨김. Chromium 은 beforeinstallprompt 가
     잡히면 네이티브 설치 창을 바로 띄우고, 그 밖(iOS 사파리 등)은 바텀시트로 2단계 안내를 보여 줍니다. */
(function () {
  'use strict';
  var hero = document.querySelector('.home-hero');
  var card = document.getElementById('hero-sea');
  if (!hero || !card) { return; }
  var $ = function (id) { return document.getElementById(id); };
  var BLANK = '<span class="blank">자료 없음</span>';
  var DATA = null, cur = 'west';

  function num(v) {
    if (typeof v === 'number') { return isFinite(v) ? v : null; }
    if (v === null || v === undefined || v === '') { return null; }
    var n = parseFloat(v);
    return isFinite(n) ? n : null;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function region(id) {
    var list = (DATA && Array.isArray(DATA.regions)) ? DATA.regions : [];
    for (var i = 0; i < list.length; i++) { if (list[i] && list[i].id === id) { return list[i]; } }
    return null;
  }
  function tideLabel(r) {
    if (r.tide_label) { return String(r.tide_label); }
    if (r.tide_name) { return String(r.tide_name); }
    var tn = num(r.tide_no);
    return tn !== null ? Math.round(tn) + '물' : '';
  }
  // sea-live 신호등과 같은 기준(파고·바람)으로 카드의 대표 배지만 굵게 나눕니다
  function signal(r) {
    var h = num(r.wave_m), w = num(r.wind_ms);
    if (r.alert) { return ['0', '특보 발효']; }
    if (h === null && w === null) { return ['na', '자료 없음']; }
    if ((h !== null && h >= 1.5) || (w !== null && w >= 8)) { return ['0', '출조 보류']; }
    if ((h !== null && h > 1) || (w !== null && w > 5)) { return ['1', '출조 보통']; }
    if (h === null || w === null) { return ['na', '자료 없음']; }
    return ['2', '출조 좋음'];
  }
  function stamp(iso) {
    var m = /^\d{4}-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(String(iso || ''));
    return m ? (m[1] + '.' + m[2] + ' ' + m[3] + ':' + m[4] + ' 기준') : '갱신 시각 확인 중';
  }
  function val(v, unit) {
    var n = num(v);
    return n === null ? BLANK : n.toFixed(1) + '<small>' + unit + '</small>';
  }

  function render() {
    var r = region(cur);
    if (!r) { return false; }
    var lv = signal(r);
    var lows = Array.isArray(r.low_tide) ? r.low_tide.filter(function (x) { return !!x; }) : [];
    var tabs = document.querySelectorAll('#hs-tabs button'), i;
    $('hs-name').textContent = r.name || ({ west: '서해·인천/영종', east: '동해·강릉', south: '남해·거제/여수', jeju: '제주' })[cur] || '';
    var b = $('hs-badge'); b.className = 'hs-badge hs-lv-' + lv[0]; b.textContent = lv[1];
    var tl = tideLabel(r); $('hs-tide').innerHTML = tl ? esc(tl) : BLANK;
    $('hs-sst').innerHTML = val(r.sst_c, '℃');
    $('hs-wave').innerHTML = val(r.wave_m, 'm');
    $('hs-wind').innerHTML = val(r.wind_ms, 'm/s');
    $('hs-low').innerHTML = lows.length ? esc(lows.join(' · ')) : BLANK;
    $('hs-winddir').textContent = r.wind_dir ? ('풍향 ' + r.wind_dir) : '';
    // 기온·체감온도: 값이 없으면 빈칸 글자 없이 줄에서 숨깁니다
    var at = num(r.air_temp_c), fl = num(r.feels_like_c), airTxt = '';
    if (at !== null && fl !== null) { airTxt = '기온 ' + at.toFixed(1) + '℃ (체감 ' + fl.toFixed(1) + '℃)'; }
    else if (at !== null) { airTxt = '기온 ' + at.toFixed(1) + '℃'; }
    else if (fl !== null) { airTxt = '체감 ' + fl.toFixed(1) + '℃'; }
    var airEl = $('hs-air');
    if (airEl) { airEl.textContent = airTxt; airEl.hidden = !airTxt; }
    $('hs-cta').setAttribute('href', 'sea-live.html?r=' + cur);
    $('hs-stamp').textContent = stamp(DATA && DATA.updated_at) + ' · Open-Meteo · 해양조사원';
    for (i = 0; i < tabs.length; i++) { tabs[i].setAttribute('aria-pressed', String(tabs[i].getAttribute('data-r') === cur)); }
    card.setAttribute('data-region', cur);
    return true;
  }

  // 1) 빌드 시점 스냅샷으로 먼저 그립니다(없으면 카드를 숨기고 기존 금색 버튼만 남김)
  var raw = $('hero-sea-data');
  if (raw) { try { DATA = JSON.parse(raw.textContent); } catch (e) { DATA = null; } }
  if (DATA && Array.isArray(DATA.regions) && DATA.regions.length) {
    render();
  } else {
    hero.classList.add('hero-sea-off');
  }

  var tabsBox = $('hs-tabs');
  if (tabsBox) {
    tabsBox.addEventListener('click', function (e) {
      var btn = e.target && e.target.closest ? e.target.closest('button') : null;
      if (!btn) { return; }
      var id = btn.getAttribute('data-r');
      if (!id || !region(id)) { return; }
      cur = id;
      render();
    });
  }

  // 2) sea-now.json 을 다시 읽어 최신 값으로 바꾸고, 성공했을 때만 기존 금색 버튼을 접습니다
  //    (못 읽거나 늦으면 스냅샷 카드와 금색 버튼이 그대로 보입니다)
  if (window.fetch) {
    fetch('static/data/sea-now.json', { cache: 'no-store' })
      .then(function (res) { return res && res.ok ? res.json() : null; })
      .then(function (d) {
        if (d && Array.isArray(d.regions) && d.regions.length) {
          DATA = d;
          hero.classList.remove('hero-sea-off');
          render();
          hero.classList.add('hero-has-sea');
        }
      })
      .catch(function () {});
  }

  // 3) 홈 화면에 추가
  var installBtn = $('hs-install');
  var sheet = $('install-sheet');
  var deferred = null;

  function isStandalone() {
    try {
      if (window.matchMedia && (matchMedia('(display-mode: standalone)').matches || matchMedia('(display-mode: minimal-ui)').matches)) { return true; }
    } catch (e) {}
    return window.navigator.standalone === true;
  }
  function openSheet() {
    if (!sheet) { return; }
    if (typeof sheet.showModal === 'function') {
      if (!sheet.open) { sheet.showModal(); }
    } else {
      sheet.setAttribute('open', '');
    }
    var ok = $('install-ok');
    if (ok && ok.focus) { ok.focus(); }
  }
  function closeSheet() {
    if (!sheet) { return; }
    if (typeof sheet.close === 'function' && sheet.open) { sheet.close(); }
    else { sheet.removeAttribute('open'); }
  }

  if (installBtn) {
    if (isStandalone()) {
      installBtn.hidden = true;
    } else {
      installBtn.hidden = false;
      window.addEventListener('beforeinstallprompt', function (e) {
        e.preventDefault();
        deferred = e;
        installBtn.classList.add('is-ready');
      });
      window.addEventListener('appinstalled', function () {
        deferred = null;
        installBtn.hidden = true;
        closeSheet();
      });
      installBtn.addEventListener('click', function () {
        if (deferred && typeof deferred.prompt === 'function') {
          var ev = deferred;
          deferred = null;
          try {
            var res = ev.prompt();
            if (res && typeof res.then === 'function') {
              res.then(function () { return ev.userChoice; }).then(function (choice) {
                if (choice && choice.outcome === 'accepted') { installBtn.hidden = true; }
              }, function () {});
            }
          } catch (err) { openSheet(); }
          return;
        }
        openSheet();
      });

      // iOS 사파리 밖(안드로이드·데스크톱)에서는 공유(↑) 대신 브라우저 메뉴 안내로 바꿔 둡니다
      var ua = navigator.userAgent || '';
      var isIOS = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
      var steps = $('install-steps');
      if (steps && !isIOS) {
        steps.innerHTML =
          '<li><span class="is-ico" aria-hidden="true"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><circle cx="12" cy="5" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="12" cy="19" r="1.6"/></svg></span><span><b>브라우저 메뉴(⋮)</b>를 누르고<small>주소창 옆 메뉴 또는 공유 버튼</small></span></li>' +
          '<li><span class="is-ico" aria-hidden="true"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M12 5v14M5 12h14"/><rect x="4" y="4" width="16" height="16" rx="3.5"/></svg></span><span><b>홈 화면에 추가</b>를 누르면 끝<small>목록에서 \'홈 화면에 추가\' 또는 \'앱 설치\' 선택</small></span></li>';
      }
    }
  }

  if (sheet) {
    var closeBtn = $('install-close'), okBtn = $('install-ok');
    if (closeBtn) { closeBtn.addEventListener('click', closeSheet); }
    if (okBtn) { okBtn.addEventListener('click', closeSheet); }
    sheet.addEventListener('click', function (e) { if (e.target === sheet) { closeSheet(); } });
  }
})();
