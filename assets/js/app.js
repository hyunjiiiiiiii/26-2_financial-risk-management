/* =====================================================================
   통계적 위험 관리 보조교재 · 통합본 라우터 (dist/textbook.html 전용)
   - location.hash 기반 화면 전환: #home, #ch04, #ch04-s1(하위 절), #ap-glossary ...
   - 목차/홈 카드/검색/이전·다음은 모두 chapters.json(빌드 시 내장)에서 생성
   - 팀원 이름·역할은 로컬 전용 plan/인적사항.md 가 있을 때만 빌드 데이터에 들어온다
   - 선택한 장만 <template id="tpl-chXX"> 에서 복제해 DOM 에 붙인 뒤
     Textbook.mountChapter 로 init 실행, 장을 떠날 때 cleanup 실행
   - 이 파일은 통합 에디터만 수정합니다.
   ===================================================================== */
(function () {
  'use strict';
  var TB = window.Textbook, esc = TB.ui.esc;
  var DATA = JSON.parse(document.getElementById('tb-data').textContent);
  var CH = DATA.chapters, AP = DATA.appendices;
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
  // 기능별 역할(로컬 파일의 'member/N, 역할') 뒤에 공통 역할을 붙인다
  function roleOf(m) {
    return (m.role ? m.role.split(/\s*,\s*/) : []).concat(['담당 장 집필·구현']).join(', ');
  }
  // 학번 열은 로컬 파일(plan/인적사항.md)에 학번이 있을 때만 그린다
  function teamTable() {
    var withId = DATA.members.some(function (m) { return m.student_id; });
    return '<table class="team"><tr><th>팀원</th>' + (withId ? '<th>학번</th>' : '') + '<th>담당 Chapter</th><th>역할</th></tr>' +
      DATA.members.map(function (m) {
        var mine = CH.filter(function (c) { return c.owner === m.slot; }).map(function (c) { return c.number + '. ' + c.title; });
        return '<tr><td>' + esc(ownerLabel(m.slot)) + '</td>' + (withId ? '<td class="sid">' + esc(m.student_id || '') + '</td>' : '') +
          '<td>' + esc(mine.join(', ')) + '</td><td>' + esc(roleOf(m)) + '</td></tr>';
      }).join('') + '</table>';
  }
  // 부록 본문의 자리표시: <span data-member="팀원 N"> → 이름, <div data-team> → 분담표
  function fillMembers(root) {
    Array.prototype.forEach.call(root.querySelectorAll('[data-member]'), function (el) {
      el.textContent = ownerLabel(el.getAttribute('data-member'));
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-team]'), function (el) { el.innerHTML = teamTable(); });
  }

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
    var here = function (id) { return cur === id ? '<span class="dot" aria-hidden="true"></span>' : ''; };  // 현재 보고 있는 장 표시
    var item = function (c) {
      return '<a href="#' + c.id + '" class="' + (cur === c.id ? 'on' : '') + '"' + (cur === c.id ? ' aria-current="page"' : '') + '>' +
        '<span class="n">' + two(c.number) + '</span><span>' + esc(c.title) + '</span>' +
        here(c.id) + '</a>' + subs(c);
    };
    var h = '<a href="#home" class="home-link ' + (cur === 'home' ? 'on' : '') + '"><span class="n">⌂</span><span>Introduction</span></a>';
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
          here(x.id) + '</a>' + subs(x);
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
      (pv ? '<a href="#' + pv + '"><small>← 이전</small>' + esc(titleOf(pv)) + '</a>' : '<a href="#home"><small>← 처음으로</small>Introduction</a>') +
      (nx ? '<a class="next" href="#' + nx + '"><small>다음 →</small>' + esc(titleOf(nx)) + '</a>' : '') + '</nav>';
  }
  function crumbs(x) {
    var path = (x.kind === 'chapter'
      ? esc('Part ' + ROMAN[x.part] + ' · ' + partName(PART[x.part])) + '<i>/</i>Chapter ' + x.number
      : '부록<i>/</i>' + esc(x.title));
    var who = x.kind === 'chapter' ? '<span>담당 ' + esc(ownerLabel(x.owner)) + '</span>' : '';
    return '<div class="crumbs"><nav aria-label="현재 위치">' + path + '</nav><div class="who">' + who + '</div></div>';
  }

  function homeHTML() {
    var h = '<section class="hero"><div class="eyebrow">' + esc(DATA.subtitle) + '</div>' +
      '<h1>' + esc(DATA.title) + '</h1>' +
      (DATA.affiliation ? '<p class="affil">' + esc(DATA.affiliation) + '</p>' : '') +
      (DATA.repository ? '<p class="repo"><a href="' + esc(DATA.repository) + '" target="_blank" rel="noopener noreferrer">' + esc(DATA.repository) + '</a></p>' : '') +
      '<div class="stats"><div><b>' + DATA.parts.length + '</b>Parts</div><div><b>' + CH.length + '</b>Chapters</div><div><b>' + AP.length + '</b>Appendices</div></div></section>';
    h += '<h2><span class="eyebrow">Structure</span>각 장의 구성</h2><div class="frame">' +
      [['학습 목표·핵심 개념', '강의노트 범위와 직관적 설명'], ['수식과 기호', '강의노트와 동일한 정의·기호'], ['인터랙티브 시각화', '입력에 따라 갱신되는 그림'],
       ['계산 예제', '가정, 단계별 풀이, 해석'], ['확인 퀴즈', '즉시 채점과 해설'], ['참고자료', '강의노트 연결과 출처']]
        .map(function (f, k) { return '<div><i>' + two(k + 1) + '</i><b>' + f[0] + '</b>' + f[1] + '</div>'; }).join('') + '</div>';
    DATA.parts.forEach(function (p) {
      h += '<h2><span class="eyebrow">Part ' + ROMAN[p.id] + '</span>' + esc(partName(p)) + '</h2><div class="cards">' +
        CH.filter(function (c) { return c.part === p.id; }).map(function (c) {
          return '<a class="card" href="#' + c.id + '"><span class="num">' + two(c.number) + '</span><b>' + esc(c.title) + '</b>' +
            '<small>' + esc(c.title_ko) + '</small></a>';
        }).join('') + '</div>';
    });
    h += '<h2><span class="eyebrow">Appendix</span>부록</h2><div class="cards">' + AP.map(function (a) {
      return '<a class="card" href="#' + a.id + '"><span class="num">A' + a.number + '</span><b>' + esc(a.title) + '</b></a>';
    }).join('') + '</div>';
    h += '<h2><span class="eyebrow">Team</span>분담</h2><div class="scroll">' + teamTable() + '</div>';
    return h;
  }

  // 외부 링크는 새 탭으로 연다: 누르더라도 교재 화면은 그대로 남는다
  function newTab(a) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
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
      fillMembers(main);
      main.insertAdjacentHTML('beforeend', pager(v));
      document.title = titleOf(v) + ' · ' + DATA.title;
      if (x.kind === 'chapter') TB.mountChapter(v, main.querySelector('.chapter-' + v));
    }
    [].forEach.call(main.querySelectorAll('a[href^="http"]'), newTab);
    current = v;
  }

  /* --------------- 현재 읽는 절 표시 (스크롤 위치 → 목차 하위 절) --------------- */
  var spyEls = [], spyId = null, spyRaf = 0, spyLock = 0;
  function setupSpy(v) {
    var x = byId[v];
    spyEls = ((x && x.sections) || []).map(function (s) { return document.getElementById(s.id); })
      .filter(function (el) { return el && main.contains(el); });
    spyId = null;
  }
  function markSpy() {
    var active = null;
    [].forEach.call(nav.querySelectorAll('.subs a'), function (a) {
      var on = spyId !== null && a.getAttribute('href') === '#' + spyId;
      a.classList.toggle('on', on);
      if (on) { a.setAttribute('aria-current', 'location'); active = a; } else a.removeAttribute('aria-current');
    });
    var side = $('tb-side');                      // 표시된 항목이 목차 영역 밖이면 목차만 스크롤
    if (active && side.scrollHeight > side.clientHeight) {
      var r = active.getBoundingClientRect(), sr = side.getBoundingClientRect();
      if (r.top < sr.top + 8) side.scrollTop -= sr.top + 8 - r.top;
      else if (r.bottom > sr.bottom - 8) side.scrollTop += r.bottom - sr.bottom + 8;
    }
  }
  function updateSpy() {
    spyRaf = 0;
    if (!spyEls.length || Date.now() < spyLock) return;
    var id = null, off = Math.min(160, window.innerHeight * 0.25);
    for (var i = 0; i < spyEls.length; i++) {
      if (spyEls[i].getBoundingClientRect().top - off <= 0) id = spyEls[i].id; else break;
    }
    var doc = document.documentElement;          // 맨 아래까지 내리면 마지막 절
    if (window.scrollY > 0 && window.innerHeight + window.scrollY >= doc.scrollHeight - 2) id = spyEls[spyEls.length - 1].id;
    if (id !== spyId) { spyId = id; markSpy(); }
  }
  window.addEventListener('scroll', function () { if (!spyRaf) spyRaf = requestAnimationFrame(updateSpy); }, { passive: true });

  function render() {
    var h = decodeURIComponent((location.hash || '#home').slice(1));
    var v = viewOf(h);
    if (v === null) { location.replace('#home'); return; } // 잘못된 hash 는 홈으로
    var changed = v !== current;
    if (changed) { showView(v); setupSpy(v); }
    navHTML(v, search.value);
    var target = h !== v ? document.getElementById(h) : null;
    if (target && main.contains(target)) {
      target.scrollIntoView();
      if (spyEls.indexOf(target) !== -1) { spyId = h; spyLock = Date.now() + 400; markSpy(); return; } // 클릭한 절을 그대로 표시
    } else if (changed) { window.scrollTo(0, 0); main.focus({ preventScroll: true }); }
    spyId = null; spyLock = 0; updateSpy(); markSpy();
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
  main.addEventListener('click', function (e) {   // 장 스크립트가 나중에 만든 외부 링크도 같은 방식으로
    var a = e.target.closest && e.target.closest('a[href^="http"]');
    if (a && a.target !== '_blank') newTab(a);
  }, true);
  search.addEventListener('input', function () { navHTML(current || 'home', search.value); markSpy(); });
  $('tb-tog').addEventListener('click', function () {
    var closed = $('tb-side').classList.toggle('closed');
    $('tb-tog').textContent = closed ? '목차 펼치기' : '목차 접기';
    $('tb-tog').setAttribute('aria-expanded', String(!closed));
  });
  window.addEventListener('hashchange', render);
  render();
})();
