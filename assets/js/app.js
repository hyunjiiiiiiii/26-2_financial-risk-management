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

  var ROMAN = ['', 'I', 'II', 'III', 'IV', 'V'];
  var PART = {};
  DATA.parts.forEach(function (p) { PART[p.id] = p; });
  function partName(p) { return p.title.replace(/^제\s*\d+\s*부\.?\s*/, ''); }  // '제1부. 이자론 및 채권' → '이자론 및 채권'
  function two(n) { return (n < 10 ? '0' : '') + n; }

  function ownerLabel(slot) {
    var m = MEMBER[slot];
    return m && m.name ? slot + ' · ' + m.name : slot;
  }
  function chip(s) {
    return '<span class="chip ' + esc(s) + '">' + esc(LABEL[s] || s) + '</span>';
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
        '<span class="n">' + two(c.number) + '</span><span>' + esc(c.title) + '</span>' +
        '<span class="dot ' + dotClass(c.status) + '" title="' + esc(LABEL[c.status] || c.status) + '"></span></a>' + subs(c);
    };
    var h = '<a href="#home" class="home-link ' + (cur === 'home' ? 'on' : '') + '"><span class="n">⌂</span><span>처음 화면</span></a>';
    var any = false;
    DATA.parts.forEach(function (p) {
      var l = CH.filter(function (c) { return c.part === p.id && match(c); });
      if (l.length) { any = true; h += '<div class="grp"><span>Part ' + ROMAN[p.id] + '</span>' + esc(partName(p)) + '</div>' + l.map(item).join(''); }
    });
    var a = AP.filter(match);
    if (a.length) {
      any = true;
      h += '<div class="grp"><span>Appendix</span>부록</div>' + a.map(function (x) {
        return '<a href="#' + x.id + '" class="' + (cur === x.id ? 'on' : '') + '"><span class="n">' + 'A' + x.number + '</span><span>' + esc(x.title) + '</span>' +
          '<span class="dot ' + dotClass(x.status) + '" title="' + esc(LABEL[x.status] || x.status) + '"></span></a>' + subs(x);
      }).join('');
    }
    if (!any) h += '<p class="empty">맞는 항목이 없습니다.</p>';
    nav.innerHTML = h;
  }

  /* ----------------------------- 화면 ----------------------------- */
  function titleOf(id) {
    var x = byId[id];
    return x.kind === 'chapter' ? 'Chapter ' + x.number + '. ' + x.title : '부록 ' + x.number + '. ' + x.title;
  }
  function pager(id) {
    var i = ORDER.indexOf(id), pv = ORDER[i - 1], nx = ORDER[i + 1];
    return '<nav class="pager" aria-label="이전·다음">' +
      (pv ? '<a href="#' + pv + '"><small>← 이전</small>' + esc(titleOf(pv)) + '</a>' : '<a href="#home"><small>← 처음으로</small>처음 화면</a>') +
      (nx ? '<a class="next" href="#' + nx + '"><small>다음 →</small>' + esc(titleOf(nx)) + '</a>' : '') + '</nav>';
  }
  function crumbs(x) {
    var path = '<a href="#home">처음 화면</a><i>/</i>' + (x.kind === 'chapter'
      ? esc('Part ' + ROMAN[x.part] + ' · ' + partName(PART[x.part])) + '<i>/</i>Chapter ' + x.number
      : '부록<i>/</i>' + esc(x.title));
    var who = (x.kind === 'chapter' ? '<span>담당 ' + esc(ownerLabel(x.owner)) + '</span>' : '') + chip(x.status);
    return '<div class="crumbs"><nav aria-label="현재 위치">' + path + '</nav><div class="who">' + who + '</div></div>';
  }

  function homeHTML() {
    var cnt = {};
    CH.forEach(function (c) { cnt[c.status] = (cnt[c.status] || 0) + 1; });
    var h = '<section class="hero"><div class="eyebrow">' + esc(DATA.subtitle) + '</div>' +
      '<h1>' + esc(DATA.title) + '</h1>' +
      '<p class="lead">강의노트와 함께 읽는 학습 보조교재. 강의노트만으로 이해하기 어려운 개념을 선별하여 직관적 설명, 조작 가능한 시각화, 단계별 계산 예제로 보완한다.</p>' +
      '<div class="stats"><div><b>' + DATA.parts.length + '</b>Parts</div><div><b>' + CH.length + '</b>Chapters</div><div><b>' + AP.length + '</b>Appendices</div>' +
      '<div><b>' + (cnt.done || 0) + '<span style="font-size:1rem;color:var(--faint)"> / ' + CH.length + '</span></b>완료된 장</div></div></section>';
    h += '<h2><span class="eyebrow">Structure</span>각 장의 구성</h2><div class="frame">' +
      [['학습 목표·핵심 개념', '강의노트 페이지와 직관적 설명'], ['수식과 기호', '강의노트와 동일한 정의·기호'], ['인터랙티브 시각화', '입력에 따라 갱신되는 그림'],
       ['계산 예제', '가정, 단계별 풀이, 해석'], ['확인 퀴즈', '즉시 채점과 해설'], ['AI 활용 및 검증', 'AI 출력의 검증 기록']]
        .map(function (f, k) { return '<div><i>' + two(k + 1) + '</i><b>' + f[0] + '</b>' + f[1] + '</div>'; }).join('') + '</div>';
    DATA.parts.forEach(function (p) {
      h += '<h2><span class="eyebrow">Part ' + ROMAN[p.id] + '</span>' + esc(partName(p)) + '</h2><div class="cards">' +
        CH.filter(function (c) { return c.part === p.id; }).map(function (c) {
          return '<a class="card" href="#' + c.id + '"><span class="num">' + two(c.number) + '</span><b>' + esc(c.title) + '</b>' +
            '<small>' + esc(c.title_ko) + ' · 강의노트 ' + esc(c.range) + '</small>' + chip(c.status) + '</a>';
        }).join('') + '</div>';
    });
    h += '<h2><span class="eyebrow">Appendix</span>부록</h2><div class="cards">' + AP.map(function (a) {
      return '<a class="card" href="#' + a.id + '"><span class="num">A' + a.number + '</span><b>' + esc(a.title) + '</b>' + chip(a.status) + '</a>';
    }).join('') + '</div>';
    h += '<h2><span class="eyebrow">Team</span>분담</h2><div class="scroll"><table><tr><th>팀원</th><th>담당 Chapter</th><th>브랜치</th></tr>' +
      DATA.members.map(function (m) {
        var mine = CH.filter(function (c) { return c.owner === m.slot; }).map(function (c) { return c.number + '. ' + c.title; });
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
      main.insertAdjacentHTML('beforeend', crumbs(x));
      main.appendChild(tpl.content.cloneNode(true));
      main.insertAdjacentHTML('beforeend', pager(v));
      document.title = titleOf(v) + ' · ' + DATA.title;
      if (x.kind === 'chapter') TB.mountChapter(v, main.querySelector('.chapter-' + v));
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

  /* ----------------------------- 표시 설정 ----------------------------- */
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* file:// 등 저장 불가 환경 무시 */ } }
  var root = document.documentElement, themeBtn = $('tb-theme'), fsBox = $('tb-fs');
  var setBtn = $('tb-settings-btn'), panel = $('tb-settings');
  function syncSettings() {
    themeBtn.setAttribute('aria-checked', String(root.dataset.theme === 'dark'));
    var fs = root.dataset.fs || 'm';
    [].forEach.call(fsBox.querySelectorAll('button'), function (b) { b.setAttribute('aria-checked', String(b.dataset.fs === fs)); });
  }
  themeBtn.addEventListener('click', function () {
    var dark = root.dataset.theme !== 'dark';
    if (dark) root.dataset.theme = 'dark'; else delete root.dataset.theme;
    store('tb-theme', dark ? 'dark' : 'light');
    syncSettings();
  });
  fsBox.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-fs]');
    if (!b) return;
    if (b.dataset.fs === 'm') delete root.dataset.fs; else root.dataset.fs = b.dataset.fs;
    store('tb-fs', b.dataset.fs);
    syncSettings();
  });
  function openSettings(open) {
    panel.hidden = !open;
    setBtn.setAttribute('aria-expanded', String(open));
    if (open) themeBtn.focus();
  }
  setBtn.addEventListener('click', function () { openSettings(panel.hidden); });
  document.addEventListener('click', function (e) {
    if (!panel.hidden && !panel.contains(e.target) && !setBtn.contains(e.target)) openSettings(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !panel.hidden) { openSettings(false); setBtn.focus(); }
  });
  syncSettings();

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
