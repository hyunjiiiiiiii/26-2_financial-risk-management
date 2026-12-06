/* =====================================================================
   통계적 위험 관리 보조교재 · 공통 JavaScript (window.Textbook)
   - 이 파일은 통합 에디터만 수정합니다.
   - 개별 미리보기(chapters/chXX.html)와 통합본(dist/textbook.html)에서 동일하게 사용됩니다.

   공통 API
     Textbook.registerChapter(id, init)   장 초기화 함수 등록. id 는 'ch01' ~ 'ch10' 형식.
                                          init(root) 는 장 DOM 이 화면에 붙은 뒤 실행되며,
                                          정리(cleanup) 함수를 반환할 수 있습니다.
     Textbook.mountChapter(id, root)      등록된 init(root) 실행. 같은 장이 이미 마운트돼 있으면
                                          먼저 정리 후 다시 실행합니다.
     Textbook.unmountChapter(id)          cleanup 실행.
     Textbook.ui.*                        퀴즈, 단계별 예제, 숫자 표시, 크기 변화 감지 도우미.
   ===================================================================== */
(function () {
  'use strict';
  if (window.Textbook) return; // 통합본에서 중복 로드 방지

  var CHAPTER_ID = /^ch(\d{2}|XX)$/; // 'chXX' 는 templates/chapter_template.html 미리보기 전용
  var registry = Object.create(null);
  var mounted = Object.create(null);

  function registerChapter(id, init) {
    if (!CHAPTER_ID.test(id)) throw new Error('[Textbook] 잘못된 장 ID: ' + id + " ('ch01' 형식이어야 합니다)");
    if (typeof init !== 'function') throw new Error('[Textbook] ' + id + ': init 은 함수여야 합니다');
    if (registry[id]) throw new Error('[Textbook] ' + id + ' 가 두 번 등록되었습니다');
    registry[id] = init;
  }

  function unmountChapter(id) {
    var m = mounted[id];
    if (!m) return;
    delete mounted[id];
    if (m.cleanup) {
      try { m.cleanup(); } catch (e) { console.error('[Textbook] ' + id + ' cleanup 오류', e); }
    }
  }

  function unmountAll() { Object.keys(mounted).forEach(unmountChapter); }

  function mountChapter(id, root) {
    if (!root) { console.error('[Textbook] ' + id + ': root 요소를 찾지 못했습니다'); return false; }
    unmountChapter(id);
    var init = registry[id];
    if (!init) { console.warn('[Textbook] ' + id + ': 등록된 init 이 없습니다'); return false; }
    var cleanup = null;
    try {
      var r = init(root);
      if (typeof r === 'function') cleanup = r;
    } catch (e) {
      console.error('[Textbook] ' + id + ' init 오류', e);
      var n = document.createElement('div');
      n.className = 'note ai';
      n.textContent = '이 장의 스크립트에서 오류가 발생했습니다. 브라우저 개발자 도구(Console)를 확인하세요.';
      root.insertBefore(n, root.firstChild);
    }
    mounted[id] = { root: root, cleanup: cleanup };
    return true;
  }

  /* ------------------------- UI 도우미 ------------------------- */

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; });
  }

  // 숫자 표시: NaN/Infinity 는 '–' 로 표시. 음수는 수학 기호 '−' 사용.
  function fmt(v, digits) {
    if (typeof v !== 'number' || !isFinite(v)) return '–';
    var s = Math.abs(v).toFixed(digits == null ? 2 : digits);
    return (v < 0 && Number(s) !== 0 ? '−' : '') + s;
  }
  // 부호를 항상 붙이는 표시 (+1.23, −1.23)
  function signed(v, digits) {
    if (typeof v !== 'number' || !isFinite(v)) return '–';
    var s = Math.abs(v).toFixed(digits == null ? 2 : digits);
    return (v < 0 && Number(s) !== 0 ? '−' : '+') + s;
  }
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

  // 요소 크기 변화 감지. 반환된 함수를 cleanup 에서 호출하세요.
  function observeResize(elements, fn) {
    var els = [].concat(elements).filter(Boolean);
    if (typeof ResizeObserver === 'function') {
      var ro = new ResizeObserver(function () { fn(); });
      els.forEach(function (el) { ro.observe(el); });
      return function () { ro.disconnect(); };
    }
    window.addEventListener('resize', fn);
    return function () { window.removeEventListener('resize', fn); };
  }

  // 단계별 예제: steps 는 .step 요소 목록. '다음 단계'와 '처음부터' 버튼을 연결.
  function setupSteps(opts) {
    var steps = [].slice.call(opts.steps || []);
    var next = opts.next, reset = opts.reset, shown = 0;
    var label = opts.nextLabel || '다음 단계 보기', doneLabel = opts.doneLabel || '모든 단계를 봤습니다';
    function onNext() {
      if (shown < steps.length) steps[shown++].classList.add('show');
      next.textContent = shown < steps.length ? label : doneLabel;
    }
    function onReset() {
      shown = 0;
      steps.forEach(function (s) { s.classList.remove('show'); });
      next.textContent = label;
    }
    if (next) next.addEventListener('click', onNext);
    if (reset) reset.addEventListener('click', onReset);
    return function () {
      if (next) next.removeEventListener('click', onNext);
      if (reset) reset.removeEventListener('click', onReset);
    };
  }

  // 즉시 채점 퀴즈. questions = [{q:'문제', o:['보기1','보기2'], a:정답 인덱스, x:'해설'}]
  // prefix 는 장 ID 로 시작해야 합니다 (예: 'ch04-quiz'). radio name / id 에 사용됩니다.
  function setupQuiz(container, questions, prefix) {
    if (!container) return function () {};
    if (!/^ch(\d{2}|XX)-|^ap-[a-z]+-/.test(prefix || '')) throw new Error('[Textbook] setupQuiz: prefix 는 장 ID 로 시작해야 합니다 (예: ch04-quiz)');
    container.innerHTML = questions.map(function (z, i) {
      return '<div class="q"><fieldset style="border:0;margin:0;padding:0"><legend><b>Q' + (i + 1) + '. ' + z.q + '</b></legend>' +
        z.o.map(function (o, k) {
          return '<label><input type="radio" name="' + prefix + '-q' + i + '" value="' + k + '"> ' + o + '</label>';
        }).join('') +
        '</fieldset><button type="button" data-q="' + i + '">채점</button>' +
        '<div class="fb" id="' + prefix + '-fb' + i + '" aria-live="polite"></div></div>';
    }).join('');
    function fbOf(i) { return container.querySelector('#' + prefix + '-fb' + i); }
    function onClick(e) {
      var b = e.target.closest('button[data-q]');
      if (!b || !container.contains(b)) return;
      var i = +b.dataset.q, fb = fbOf(i);
      var sel = container.querySelector('input[name="' + prefix + '-q' + i + '"]:checked');
      if (!sel) { fb.className = 'fb no'; fb.textContent = '답을 먼저 고르세요.'; return; }
      var ok = +sel.value === questions[i].a;
      fb.className = 'fb ' + (ok ? 'ok' : 'no');
      fb.textContent = (ok ? '정답입니다. ' : '다시 생각해 보세요. ') + questions[i].x;
    }
    function onChange(e) {
      var name = e.target.name || '';
      if (name.indexOf(prefix + '-q') !== 0) return;
      var fb = fbOf(name.slice((prefix + '-q').length));
      if (fb) { fb.textContent = ''; fb.className = 'fb'; }
    }
    container.addEventListener('click', onClick);
    container.addEventListener('change', onChange);
    return function () {
      container.removeEventListener('click', onClick);
      container.removeEventListener('change', onChange);
    };
  }

  window.Textbook = {
    version: '1.0',
    registerChapter: registerChapter,
    mountChapter: mountChapter,
    unmountChapter: unmountChapter,
    unmountAll: unmountAll,
    isRegistered: function (id) { return !!registry[id]; },
    registeredIds: function () { return Object.keys(registry).sort(); },
    ui: {
      esc: esc, fmt: fmt, signed: signed, clamp: clamp,
      observeResize: observeResize, setupSteps: setupSteps, setupQuiz: setupQuiz
    }
  };

  // 개별 미리보기 표시줄 (통합본에는 #preview-main 이 없으므로 표시되지 않음)
  var pm = document.getElementById('preview-main');
  if (pm && !document.querySelector('.preview-bar')) {
    var bar = document.createElement('div');
    bar.className = 'preview-bar';
    bar.textContent = '개별 미리보기 · 전체 교재는 python build.py 실행 후 dist/textbook.html 에서 확인';
    document.body.insertBefore(bar, document.body.firstChild);
  }
})();
