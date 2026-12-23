'use strict';
/* E 마감 타임라인: 기존 app.js가 렌더링한 #metrics 수치를 읽어 분포 막대를 채운다.
   새 데이터 소스를 만들지 않으므로 표시 숫자는 항상 실제 수집 결과와 일치한다. */
(function () {
  var fmt = function (n) { return n.toLocaleString('ko-KR'); };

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

  function setText(id, text) {
    var el = document.getElementById(id);
    if (el) el.textContent = text;
  }

  function update() {
    var cumulative = metricValue('누적 사업');
    var fresh = metricValue('최근 7일 신규 발견');
    var priority = metricValue('최우선 검토');
    var open = metricValue('마감 전 공고');
    var within7 = metricValue('마감 7일 이내');
    var within3 = metricValue('마감 3일 이내');
    if (open === null || within7 === null || within3 === null) return;

    var soon = Math.max(0, within7 - within3);
    var later = Math.max(0, open - within7);
    var counts = [within3, soon, later];
    var suffix = ['건 · 지금 검토', '건', '건 · 여유 있음'];
    var segs = document.querySelectorAll('.tl-seg');
    counts.forEach(function (count, i) {
      setText('tl-count-' + i, fmt(count) + suffix[i]);
      if (segs[i]) {
        /* 0건 구간도 라벨이 보이도록 최소 비중을 주되, 비율 왜곡은 작게 유지한다. */
        segs[i].style.flexGrow = String(Math.max(count, open * 0.06, 1));
      }
    });
    setText('tl-total', '마감 전 ' + fmt(open) + '건 분포');
    if (priority !== null) setText('tl-priority', fmt(priority) + '건');
    if (fresh !== null) setText('tl-fresh', fmt(fresh) + '건');
    if (cumulative !== null) setText('tl-cumulative', fmt(cumulative) + '건');
    setText('tl-big', fmt(within3));
  }

  function kstToday() {
    /* Asia/Seoul 기준 오늘 날짜(YYYY-MM-DD) */
    return new Intl.DateTimeFormat('en-CA', {
      timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit'
    }).format(new Date());
  }

  function addDays(ymd, days) {
    var parts = ymd.split('-').map(Number);
    var d = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2] + days));
    return d.toISOString().slice(0, 10);
  }

  function setFilter(id, value) {
    var el = document.getElementById(id);
    if (!el) return;
    el.value = value;
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function applyRange(range) {
    var today = kstToday();
    var from, to;
    if (range === 0) { from = today; to = addDays(today, 3); }
    else if (range === 1) { from = addDays(today, 4); to = addDays(today, 7); }
    else { from = addDays(today, 8); to = ''; }
    setFilter('status', 'open');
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
  update();
})();
