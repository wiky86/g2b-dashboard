'use strict';
/* E 마감 타임라인.
   막대 구간과 클릭 필터가 반드시 같은 건수를 내도록, 구간을 달력 날짜 기준
   (오늘 기준 마감일 차이 0–3일 / 4–7일 / 8일 이상)으로 정의하고
   ./data/businesses.json을 직접 읽어 최신 차수·마감 전 공고만으로 센다.
   latest/status 판정은 app.js와 같은 기준을 쓴다(취소 제외, 마감일 KST 파싱).
   데이터 fetch에 실패하면 기존 #metrics 수치 기반 표시로 폴백한다. */
(function () {
  var fmt = function (n) { return n.toLocaleString('ko-KR'); };
  var dataCounts = null; /* {counts:[n,n,n], total:n} — fetch 성공 시에만 채워진다 */

  /* ---- app.js와 동일한 판정 기준 ---- */
  function parseDate(v) {
    if (!v) return NaN;
    var s = String(v).trim().replace(' ', 'T');
    return Date.parse(/^\d{4}-\d{2}-\d{2}$/.test(s)
      ? s + 'T23:59:59+09:00'
      : (/([+-]\d{2}:\d{2}|Z)$/.test(s) ? s : s + '+09:00'));
  }
  function dayOf(v) {
    return /^\d{4}-\d{2}-\d{2}/.test(String(v == null ? '' : v)) ? String(v).slice(0, 10) : '';
  }
  function statusOf(r, now) {
    if (String(r['공고상태']).indexOf('취소') !== -1) return 'cancelled';
    var t = parseDate(r['마감일']);
    if (!Number.isFinite(t)) return 'unknown';
    return t >= now ? 'open' : 'closed';
  }
  function latestOnly(rows) {
    var m = new Map();
    rows.forEach(function (r) {
      var prev = m.get(r['번호']);
      if (!prev || Number(r['차수']) > Number(prev['차수']) ||
          (Number(r['차수']) === Number(prev['차수']) &&
           String(r['내용변경']) > String(prev['내용변경']))) {
        m.set(r['번호'], r);
      }
    });
    return Array.from(m.values());
  }

  /* ---- 날짜 유틸 (Asia/Seoul 달력 날짜 기준) ---- */
  function kstToday() {
    return new Intl.DateTimeFormat('en-CA', {
      timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit'
    }).format(new Date());
  }
  function addDays(ymd, days) {
    var p = ymd.split('-').map(Number);
    return new Date(Date.UTC(p[0], p[1] - 1, p[2] + days)).toISOString().slice(0, 10);
  }
  function diffDays(fromYmd, toYmd) {
    var a = fromYmd.split('-').map(Number);
    var b = toYmd.split('-').map(Number);
    return Math.round((Date.UTC(b[0], b[1] - 1, b[2]) - Date.UTC(a[0], a[1] - 1, a[2])) / 86400000);
  }

  /* ---- 표시 ---- */
  function setText(id, text) {
    var el = document.getElementById(id);
    if (el) el.textContent = text;
  }
  function metricValue(label) {
    var nodes = document.querySelectorAll('#metrics .metric');
    for (var i = 0; i < nodes.length; i++) {
      var span = nodes[i].querySelector('span');
      var b = nodes[i].querySelector('b');
      if (span && b && span.textContent.trim() === label) {
        var v = Number(b.textContent.replace(/[^0-9.-]/g, ''));
        return Number.isFinite(v) ? v : null;
      }
    }
    return null;
  }

  function renderSegments(counts, total) {
    var suffix = ['건 · 지금 검토', '건', '건 · 여유 있음'];
    var segs = document.querySelectorAll('.tl-seg');
    counts.forEach(function (count, i) {
      setText('tl-count-' + i, fmt(count) + suffix[i]);
      if (segs[i]) {
        /* 0건 구간도 라벨이 보이도록 최소 비중을 주되, 비율 왜곡은 작게 유지한다. */
        segs[i].style.flexGrow = String(Math.max(count, total * 0.06, 1));
      }
    });
    setText('tl-total', '마감 전 ' + fmt(total) + '건 분포');
    setText('tl-big', fmt(counts[0]));
  }

  function update() {
    /* 검토 순서 수치는 기존 metrics(맞춤 평가 반영)를 그대로 쓴다. */
    var cumulative = metricValue('누적 사업');
    var fresh = metricValue('최근 7일 신규 발견');
    var priority = metricValue('최우선 검토');
    if (priority !== null) setText('tl-priority', fmt(priority) + '건');
    if (fresh !== null) setText('tl-fresh', fmt(fresh) + '건');
    if (cumulative !== null) setText('tl-cumulative', fmt(cumulative) + '건');

    if (dataCounts) {
      renderSegments(dataCounts.counts, dataCounts.total);
      return;
    }
    /* 폴백: fetch 전/실패 시 기존 metrics의 시간 기준 수치로 표시한다. */
    var open = metricValue('마감 전 공고');
    var within7 = metricValue('마감 7일 이내');
    var within3 = metricValue('마감 3일 이내');
    if (open === null || within7 === null || within3 === null) return;
    renderSegments(
      [within3, Math.max(0, within7 - within3), Math.max(0, open - within7)],
      open
    );
  }

  /* ---- 데이터 직접 계산 ---- */
  function computeCounts(rows) {
    var now = Date.now();
    var today = kstToday();
    var counts = [0, 0, 0];
    latestOnly(rows).forEach(function (r) {
      if (statusOf(r, now) !== 'open') return;
      var deadlineDay = dayOf(r['마감일']);
      if (!deadlineDay) return; /* app.js 날짜 범위 필터에서도 제외되는 공고 */
      var diff = diffDays(today, deadlineDay);
      if (diff < 0) return; /* 마감일 날짜가 오늘보다 앞이면 클릭 구간에도 안 들어간다 */
      if (diff <= 3) counts[0]++;
      else if (diff <= 7) counts[1]++;
      else counts[2]++;
    });
    return { counts: counts, total: counts[0] + counts[1] + counts[2] };
  }

  var fetching = false;
  function loadCounts() {
    if (fetching || !window.fetch) return;
    fetching = true;
    fetch('./data/businesses.json', { cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (data) {
        if (!data || data.schema_version !== 1 || !Array.isArray(data.data)) {
          throw new Error('데이터 형식 오류');
        }
        dataCounts = computeCounts(data.data);
        update();
      })
      .catch(function () {
        dataCounts = null; /* metrics 폴백으로 표시 유지 */
        update();
      })
      .then(function () { fetching = false; });
  }

  /* ---- 구간 클릭: 막대와 같은 날짜 구간 + 관련성 전체 ---- */
  function setFilter(id, value) {
    var el = document.getElementById(id);
    if (!el) return;
    el.value = value;
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }
  function clearCheck(id) {
    var el = document.getElementById(id);
    if (!el || !el.checked) return;
    el.checked = false;
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function applyRange(range) {
    var today = kstToday();
    var from, to;
    if (range === 0) { from = today; to = addDays(today, 3); }
    else if (range === 1) { from = addDays(today, 4); to = addDays(today, 7); }
    else { from = addDays(today, 8); to = ''; }
    /* 막대 총합과 맞도록 관련성은 전체(0), 다른 필터도 비워 구간 건수 그대로 보이게 한다. */
    setFilter('q', '');
    setFilter('score', '0');
    setFilter('status', 'open');
    setFilter('min', '');
    setFilter('max', '');
    setFilter('from', '');
    setFilter('to', '');
    clearCheck('recent');
    clearCheck('history');
    setFilter('deadlineFrom', from);
    setFilter('deadlineTo', to);
    setFilter('sort', 'deadline');
    var panel = document.getElementById('search-panel');
    if (panel) panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  document.querySelectorAll('.tl-seg').forEach(function (seg) {
    seg.addEventListener('click', function () {
      applyRange(Number(seg.getAttribute('data-range')));
    });
  });

  var metrics = document.getElementById('metrics');
  if (metrics && 'MutationObserver' in window) {
    new MutationObserver(update).observe(metrics, { childList: true, subtree: true, characterData: true });
  }
  var refresh = document.getElementById('refresh');
  if (refresh) refresh.addEventListener('click', loadCounts);
  update();
  loadCounts();
})();
