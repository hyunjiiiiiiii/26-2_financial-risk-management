/* =====================================================================
   통계적 위험 관리 보조교재 · 통합본 라우터 (dist/textbook.html 전용)
   - location.hash 기반 화면 전환: #home, #ch04, #ch04-s1(하위 절), #ap-glossary ...
   - 목차/홈 카드/검색/이전·다음/상태 표시는 모두 chapters.json(빌드 시 내장)에서 생성
   - 선택한 장만 <template id="tpl-chXX"> 에서 복제해 DOM 에 붙인 뒤
     Textbook.mountChapter 로 init 실행, 장을 떠날 때 cleanup 실행
   - 이 파일은 통합 에디터만 수정합니다.
   ===================================================================== */
(function () {
  'use strict';
  var TB = window.Textbook, esc = TB.ui.esc;
  var DATA = JSON.parse(document.getElementById('tb-data').textContent);
  var CH = DATA.chapters, AP = DATA.appendices, LABEL = DATA.status_labels;
  var byId = {};
  CH.forEach(function (c) { byId[c.id] = c; });
  AP.forEach(function (a) { byId[a.id] = a; });
  var ORDER = CH.map(function (c) { return c.id; }).concat(AP.map(function (a) { return a.id; }));
  var MEMBER = {};
  DATA.members.forEach(function (m) { MEMBER[m.slot] = m; });

  var $ = function (id) { return document.getElementById(id); };
  var nav = $('tb-nav'), main = $('tb-main'), search = $('tb-search');
  var current = null;

  function ownerLabel(slot) {
    var m = MEMBER[slot];
    return m && m.name ? slot + ' · ' + m.name : slot + ' (이름 미입력)';
  }
  function statusBadge(s) {
    var cls = s === 'done' ? 'ok' : 'warn';
    return '<span class="badge ' + cls + '">' + esc(LABEL[s] || s) + '</span>';
  }
  function dotClass(s) { return s === 'done' ? 'done' : (s === 'planned' ? '' : 'sample'); }

  // hash → 화면 ID ('home', 'ch04', 'ap-glossary') 또는 null(잘못된 hash)
  function viewOf(h) {
    if (!h || h === 'home') return 'home';
    var m = h.match(/^(ch\d{2})(?:-|$)/);
    if (m) return byId[m[1]] ? m[1] : null;
    for (var i = 0; i < AP.length; i++) {
      if (h === AP[i].id || h.indexOf(AP[i].id + '-') === 0) return AP[i].id;
    }
    return null;
  }

  /* ----------------------------- 목차 ----------------------------- */
  function navHTML(cur, filter) {
    var f = filter.trim().toLowerCase();
    var match = function (c) {
      if (!f) return true;
      var hay = [c.number, c.title, c.title_ko || '', c.owner || '', (c.scope || []).join(' ')]
        .concat((c.sections || []).map(function (s) { return s.title; })).join(' ').toLowerCase();
      return hay.indexOf(f) !== -1;
    };
    var subs = function (x) {
      if (cur !== x.id || !x.sections || !x.sections.length) return '';
      return '<div class="subs">' + x.sections.map(function (s) {
        return '<a href="#' + s.id + '">' + esc(s.title) + '</a>';
      }).join('') + '</div>';
    };
    var item = function (c) {
      return '<a href="#' + c.id + '" class="' + (cur === c.id ? 'on' : '') + '"' + (cur === c.id ? ' aria-current="page"' : '') + '>' +
        '<span class="n">' + c.number + '</span><span>' + esc(c.title) + '</span>' +
        '<span class="dot ' + dotClass(c.status) + '" title="' + esc(LABEL[c.status] || c.status) + '"></span></a>' + subs(c);
    };
    var h = '<a href="#home" class="' + (cur === 'home' ? 'on' : '') + '"><span class="n"></span><span>처음 화면</span></a>';
    var any = false;
    DATA.parts.forEach(function (p) {
      var l = CH.filter(function (c) { return c.part === p.id && match(c); });
      if (l.length) { any = true; h += '<div class="grp">' + esc(p.title) + '</div>' + l.map(item).join(''); }
    });
    var a = AP.filter(match);
    if (a.length) {
      any = true;
      h += '<div class="grp">부록</div>' + a.map(function (x) {
        return '<a href="#' + x.id + '" class="' + (cur === x.id ? 'on' : '') + '"><span class="n">' + x.number + '</span><span>' + esc(x.title) + '</span>' +
          '<span class="dot ' + dotClass(x.status) + '" title="' + esc(LABEL[x.status] || x.status) + '"></span></a>' + subs(x);
      }).join('');
    }
    if (!any) h += '<p class="empty">맞는 항목이 없습니다.</p>';
    nav.innerHTML = h;
  }

  /* ----------------------------- 화면 ----------------------------- */
  function titleOf(id) {
    var x = byId[id];
    return x.kind === 'chapter' ? x.number + '장 ' + x.title : '부록 ' + x.number + '. ' + x.title;
  }
  function pager(id) {
    var i = ORDER.indexOf(id), pv = ORDER[i - 1], nx = ORDER[i + 1];
    return '<nav class="pager" aria-label="이전·다음">' +
      (pv ? '<a href="#' + pv + '">← ' + esc(titleOf(pv)) + '</a>' : '<a href="#home">← 처음 화면</a>') +
      (nx ? '<a href="#' + nx + '">' + esc(titleOf(nx)) + ' →</a>' : '<span></span>') + '</nav>';
  }

  function homeHTML() {
    var cnt = {};
    CH.forEach(function (c) { cnt[c.status] = (cnt[c.status] || 0) + 1; });
    var summary = Object.keys(LABEL).filter(function (k) { return cnt[k]; })
      .map(function (k) { return LABEL[k] + ' ' + cnt[k] + '개'; }).join(' · ');
    var h = '<span class="badge">' + esc(DATA.subtitle) + '</span>' +
      '<h1>' + esc(DATA.title) + '</h1>' +
      '<p>강의노트를 옆에 펴고 함께 보는 보조교재입니다. 강의노트만으로 감이 잘 오지 않는 부분을 골라, 직접 움직여 보는 그림과 단계별 예제로 보충합니다.</p>' +
      '<div class="note">작성 현황: ' + esc(summary) + '. 왼쪽 목차의 초록 점은 완료, 주황 점은 작성 중·검토 필요 장입니다.</div>' +
      '<h2>모든 장이 따르는 틀</h2><div class="frame">' +
      '<div><b>학습 목표·핵심 개념</b>강의노트 쪽수와 직관적 설명</div><div><b>수식과 기호</b>강의노트와 같은 기호</div>' +
      '<div><b>인터랙티브 시각화</b>직접 조작하는 그림</div><div><b>계산 예제</b>단계별 풀이 펼치기</div>' +
      '<div><b>확인 퀴즈</b>즉시 채점과 해설</div><div><b>AI 활용 및 검증</b>AI 출력과 직접 계산 비교</div></div>';
    DATA.parts.forEach(function (p) {
      h += '<h2>' + esc(p.title) + '</h2><div class="cards">' + CH.filter(function (c) { return c.part === p.id; }).map(function (c) {
        return '<a class="card" href="#' + c.id + '"><span class="num">Chapter ' + c.number + ' · ' + esc(LABEL[c.status] || c.status) + '</span>' +
          '<b>' + esc(c.title) + '</b><small>' + esc(c.title_ko) + ' · ' + esc(c.range) + '</small></a>';
      }).join('') + '</div>';
    });
    h += '<h2>부록</h2><div class="cards">' + AP.map(function (a) {
      return '<a class="card" href="#' + a.id + '"><span class="num">부록 ' + a.number + ' · ' + esc(LABEL[a.status] || a.status) + '</span><b>' + esc(a.title) + '</b></a>';
    }).join('') + '</div>';
    h += '<h2>분담표</h2><div class="scroll"><table><tr><th>팀원</th><th>담당 Chapter</th><th>작업 브랜치</th></tr>' +
      DATA.members.map(function (m) {
        var mine = CH.filter(function (c) { return c.owner === m.slot; }).map(function (c) { return c.number + '장 ' + c.title; });
        return '<tr><td>' + esc(ownerLabel(m.slot)) + '</td><td>' + esc(mine.join(', ')) + '</td><td><code>' + esc(m.branch) + '</code></td></tr>';
      }).join('') + '</table></div>';
    return h;
  }

  function showView(v) {
    if (current && byId[current] && byId[current].kind === 'chapter') TB.unmountChapter(current);
    main.innerHTML = '';
    if (v === 'home') {
      main.innerHTML = homeHTML();
      document.title = DATA.title;
    } else {
      var x = byId[v], tpl = $('tpl-' + v);
      var isCh = x.kind === 'chapter';
      var bar = document.createElement('div');
      bar.className = 'meta';
      bar.innerHTML = statusBadge(x.status) + (isCh ? '<span class="badge">담당: ' + esc(ownerLabel(x.owner)) + '</span>' : '');
      main.appendChild(bar);
      main.appendChild(tpl.content.cloneNode(true));
      main.insertAdjacentHTML('beforeend', pager(v));
      document.title = titleOf(v) + ' · ' + DATA.title;
      if (isCh) TB.mountChapter(v, main.querySelector('.chapter-' + v));
    }
    current = v;
  }

  function render() {
    var h = decodeURIComponent((location.hash || '#home').slice(1));
    var v = viewOf(h);
    if (v === null) { location.replace('#home'); return; } // 잘못된 hash 는 홈으로
    var changed = v !== current;
    if (changed) showView(v);
    navHTML(v, search.value);
    var target = h !== v ? document.getElementById(h) : null;
    if (target && main.contains(target)) target.scrollIntoView();
    else if (changed) { window.scrollTo(0, 0); main.focus({ preventScroll: true }); }
  }

  /* ----------------------------- 테마 ----------------------------- */
  var THEMES = ['auto', 'light', 'dark'], THEME_LABEL = { auto: '테마: 자동', light: '테마: 밝게', dark: '테마: 어둡게' };
  function applyTheme(t) {
    if (t === 'auto') delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = t;
    $('tb-theme').textContent = THEME_LABEL[t];
    try { localStorage.setItem('tb-theme', t); } catch (e) { /* file:// 등 저장 불가 환경 무시 */ }
  }
  var theme = 'auto';
  try { theme = localStorage.getItem('tb-theme') || 'auto'; } catch (e) { /* 무시 */ }
  if (THEMES.indexOf(theme) === -1) theme = 'auto';
  applyTheme(theme);
  $('tb-theme').addEventListener('click', function () {
    theme = THEMES[(THEMES.indexOf(theme) + 1) % THEMES.length];
    applyTheme(theme);
  });

  /* ----------------------------- 이벤트 ----------------------------- */
  search.addEventListener('input', function () { navHTML(current || 'home', search.value); });
  $('tb-tog').addEventListener('click', function () {
    var closed = $('tb-side').classList.toggle('closed');
    $('tb-tog').textContent = closed ? '목차 펼치기' : '목차 접기';
    $('tb-tog').setAttribute('aria-expanded', String(!closed));
  });
  window.addEventListener('hashchange', render);
  render();
})();
