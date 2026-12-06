# Chapter 작성 지침 (AI 작업용)

## 0. 작업 시작 전에 읽을 것

1. `docs/Notice.md`: 교수님 공지사항 (과제 요구사항, 평가 기준). **여기 적힌 요구사항이 이 문서보다 우선한다.**
2. 이 문서 (`docs/GUIDELINES.md`) 전체
3. `templates/chapter_template.html`: 공통 템플릿과 예시 코드 (슬라이더, 그래프, 단계별 예제, 퀴즈)
4. `chapters/ch04.html`: 실제로 동작하는 예시 장. 구조와 코드 작성 방식만 참고하고, 내용은 참고하지 않는다.
5. 담당 강의노트 PDF (사용자가 첨부하거나 경로를 알려 줌). 없으면 내용을 지어내지 말고 사용자에게 요청한다.

담당 파일·강의노트 범위는 아래 표에서 확인한다.

| 파일 | 주제 | 강의노트 범위 |
|---|---|---|
| `chapters/ch01.html` | Theory of Interest | 1번 전체 (p.1–14) |
| `chapters/ch02.html` | Bond Pricing | 2번 p.1–20 |
| `chapters/ch03.html` | Term Structure of Interest Rates | 2번 p.21–38 + 3번 전체 |
| `chapters/ch04.html` | Duration & Convexity | 4번 전체 |
| `chapters/ch05.html` | Theory of Immunization | 5번 전체 |
| `chapters/ch06.html` | Properties of Financial Data | 6번 전체 (Lognormal Model 포함) |
| `chapters/ch07.html` | Options & Futures Basics | 7번 전체 (Forward/Futures 포함) |
| `chapters/ch08.html` | Binomial Option Pricing Model | 8번 전체 (연속시간 확장, BSM 포함) |
| `chapters/ch09.html` | Brownian Motion & GBM | 9번 전체 |
| `chapters/ch10.html` | Portfolio Selection | 10번 Section 1–5 (p.11 Section 6 CAPM 이전까지) |

담당 범위 밖의 내용(예: 10장의 CAPM)은 넣지 않는다.

---

## 1. 수정해도 되는 파일

- **담당 `chapters/chXX.html`만 수정한다.**
- 수정 금지: `assets/`, `index.html`, `build.py`, `chapters.json`, `appendix/`, `templates/`, `docs/`, 다른 장 파일.
- 공통 파일 수정이 필요하면 수정하지 말고, 완료 보고의 "통합 에디터 요청 사항"에 적는다.

## 2. 파일 구조와 마커

담당 파일에는 마커 주석 6개가 있다. **마커는 지우거나 바꾸지 않는다.** 빌드 스크립트가 마커 사이만 잘라서 최종 교재에 넣는다.

| 마커 | 안에 넣는 것 |
|---|---|
| `<!-- CHAPTER_CSS_START -->` ~ `<!-- CHAPTER_CSS_END -->` | 이 장 전용 `<style>` 하나 (필요할 때만) |
| `<!-- CHAPTER_CONTENT_START -->` ~ `<!-- CHAPTER_CONTENT_END -->` | `<article class="chapter chapter-chXX" data-chapter="chXX">` 하나 |
| `<!-- CHAPTER_JS_START -->` ~ `<!-- CHAPTER_JS_END -->` | `window.Textbook.registerChapter('chXX', ...)` 를 담은 `<script>` |

마커 밖(`<head>`, `<link>`, 맨 아래 `window.Textbook.mountChapter(...)` 줄)은 개별 미리보기용이므로 그대로 둔다.

## 3. 반드시 지킬 규칙 (어기면 빌드 실패)

1. **ID 접두사**: 모든 `id`와 `name`(radio 등)은 `chXX-`로 시작한다. SVG 내부 id도 포함.
   - O `id="ch02-ytm-slider"`, `name="ch02-quiz-q1"` / X `id="slider"`, `name="q1"`
2. **목차**: `<h2>`가 하위 목차가 된다. `<h2>`는 `<section id="chXX-...">`의 첫 제목이거나 `<h2 id="chXX-...">`처럼 id를 가져야 한다.
3. **CSS**: 모든 선택자는 `.chapter-chXX`로 시작한다. `@keyframes` 이름은 `chXX-`로 시작한다. 외부 스타일시트, 외부 폰트, `@import` 금지.
4. **JavaScript**: 모든 코드는 `registerChapter`의 `init(root)` 안에 작성한다.
   - 요소는 `root.querySelector('#chXX-...')`로 찾는다.
   - 금지: `window.onload =`, `document.write`, `fetch()`, `XMLHttpRequest`, 인라인 `onclick="..."` 같은 속성.
   - `addEventListener`, `ResizeObserver`, `setInterval`, `requestAnimationFrame`을 썼다면 `return function cleanup() {...}`에서 모두 정리한다. 통합본에서는 다른 장으로 이동할 때 cleanup이 호출되고, 다시 돌아오면 init이 새로 실행된다.
5. **본문(article) 안 금지 태그**: `<html>`, `<head>`, `<body>`, `<script>`, `<style>`, `<link>`, `<iframe>`.
6. **오프라인 동작**: CDN, 외부 API, 외부 이미지(`src="https://..."`), 로컬 이미지 파일 금지. 그림은 SVG를 직접 그리거나 Canvas를 사용한다. 데이터는 JS 안에 작은 배열로 넣는다.
7. **기술 스택**: 순수 HTML/CSS/Vanilla JavaScript만 사용한다. 프레임워크·npm 금지. 수식은 MathML로 쓴다.

## 4. 공통 API (`assets/js/common.js`, 읽기만 할 것)

```js
window.Textbook.registerChapter('ch02', function init(root) {
  'use strict';
  var ui = window.Textbook.ui;
  var $ = function (name) { return root.querySelector('#ch02-' + name); };

  var slider = $('rate');
  function update() { $('rate-out').textContent = ui.fmt(+slider.value, 1) + '%'; }
  slider.addEventListener('input', update);
  update();

  return function cleanup() { slider.removeEventListener('input', update); };
});
```

| 함수 | 설명 |
|---|---|
| `Textbook.registerChapter(id, init)` | 장 초기화 함수 등록. 파일당 한 번, id는 파일 이름과 같게 |
| `Textbook.mountChapter(id, root)` | init 실행. 마커 밖 미리보기 줄과 통합본 라우터만 호출하므로 직접 쓰지 않는다 |
| `ui.fmt(v, 자릿수)` | 숫자 표시. NaN/Infinity는 `–`, 음수는 `−` |
| `ui.signed(v, 자릿수)` | 부호 붙여 표시 (`+1.23`, `−1.23`) |
| `ui.clamp(v, min, max)` | 범위 제한 |
| `ui.esc(문자열)` | HTML 이스케이프 |
| `ui.observeResize(요소 또는 [요소들], fn)` | 크기 변화 시 fn 실행(그래프 다시 그리기). 정리 함수 반환 |
| `ui.setupSteps({steps, next, reset})` | 단계별 예제 펼치기·처음부터. 정리 함수 반환 |
| `ui.setupQuiz(상자, 문제배열, 'chXX-quiz')` | 즉시 채점 퀴즈. 문제 형식 `{q, o:[보기], a:정답번호(0부터), x:해설}`. 정리 함수 반환 |

## 5. 공통 디자인 클래스 (`assets/css/common.css`, 읽기만 할 것)

새 컴포넌트를 만들기 전에 아래 클래스를 먼저 쓴다.

| 클래스 | 용도 |
|---|---|
| `.meta` + `.badge` | 장 상단 배지 |
| `.note` / `.note.ai` | 강조 상자 / AI 관련 메모 상자 |
| `.hint` | 작은 회색 안내 문구 |
| `.todo` | 작성 예정 표시. 완성한 부분에서는 지운다 (제출용 빌드에서 남아 있으면 실패) |
| `.scroll` + `table` | 가로 스크롤 표. 숫자 칸은 `td.r` |
| `.ctrl` | 슬라이더 묶음. `<label for="...">이름 (범위·단위) <b id="...">값</b></label>` |
| `.kpi` | 큰 숫자 결과 카드 |
| `.fig` + `<svg>` | 그래프 영역 (기본 높이 300px) |
| `.leg` | 그래프 범례 |
| `button.pri` / `button` | 주 버튼 / 보조 버튼 |
| `.step` | 단계별 예제 (`ui.setupSteps`) |
| `.q`, `.fb`, `.ok`, `.no` | 퀴즈 (`ui.setupQuiz`가 생성) |
| `.cards`, `.frame` | 카드 목록, 점선 틀 |

색 변수: `--cob`(코발트), `--org`(주황), `--grn`(초록), `--ink`(본문), `--sub`(보조), `--line`(선), `--pale`(옅은 배경), `--bg`(배경).
SVG 색은 `style="stroke:var(--cob)"`, `style="fill:var(--sub)"`처럼 지정한다 (다크 테마 자동 대응).

## 6. 콘텐츠 작성 규칙

- 강의노트를 그대로 복사·요약하지 말고, **학생이 어려워할 개념을 골라** 직관적 설명·그림·예제로 보충하는 보조교재로 쓴다.
- 강의노트의 **정의·가정·수식·기호를 그대로 유지**하고, 개념마다 강의노트 페이지를 표시한다.
- 절 개수와 순서는 자유다. 개념·수식·그림을 한 절에 함께 넣어도 된다. 다만 장 전체에 아래 요소가 모두 있어야 한다.

| 요소 | 규격 |
|---|---|
| 학습 목표 및 소개 | 이 장이 강의노트의 어떤 부분을 보완하는지 |
| 핵심 개념 | 직관적 설명 + 강의노트 페이지 |
| 수식 및 기호 | MathML + 기호표 |
| 인터랙티브 시각화 | 입력을 바꾸면 계산과 그래프가 실제로 갱신. 축·범례·단위 표시 |
| 계산 예제 | 문제, 가정, 단계별 풀이, 결과 해석 |
| 확인 퀴즈 | 즉시 채점, 정답, 해설 |
| AI 활용 및 검증 | 실제 사용한 AI 도구, 맡긴 작업, 검증 방법, 수정 사항 |
| 참고자료 | 강의노트 페이지, 외부 자료 출처 |

- 입력 UI 라벨에 단위(%, bp, 년 등)와 범위를 적는다. 최소·최대·0 같은 경계값에서 `NaN`, `Infinity`가 보이지 않게 한다 (`ui.fmt` 사용).
- 예제 수치는 직접 계산해 확인한다 (가능하면 Python으로 재계산).
- **지어낸 검증 기록이나 존재하지 않는 참고자료를 쓰지 않는다.** 확인하지 못한 부분은 "확인 필요"로 남긴다.
- MathML에서 괄호가 지나치게 커지면 `<mo stretchy="false">(</mo>`를 쓴다.
- 부록용 내용(핵심 수식, 복습 문제, 참고자료, AI 검증·기여 기록)은 **자기 장 안에** 적는다. 통합 에디터가 부록으로 옮긴다.
- 완성한 부분의 `class="todo"`는 지우고, 못 한 부분은 남긴다.

## 7. 끝내기 전 확인

- [ ] 담당 파일을 브라우저로 열었을 때 콘솔 오류가 없다
- [ ] 모든 `id`/`name`이 `chXX-`로 시작하고, 마커 6개가 그대로 있다
- [ ] 슬라이더·버튼·퀴즈가 실제로 동작하고, 경계값에서 `NaN`이 보이지 않는다
- [ ] 수식·기호가 강의노트와 일치한다
- [ ] `python3 build.py`(Windows: `python build.py`)가 성공한다. 결과물 `dist/textbook.html`은 commit하지 않는다.
- [ ] 담당 파일 외에는 아무것도 수정하지 않았다

## 8. 완료 보고

작업을 마치면 구현한 내용(절 구성, 시각화, 예제, 퀴즈 등)을 몇 줄로 요약한다. 확인이 더 필요한 부분이 있으면 함께 적는다.

사용자가 요청하면 담당 파일만 `git add` → `git commit` → `git push` 한다. 브랜치는 `docs/GIT_GUIDE.md`의 표를 따르고, `dist/`와 다른 파일은 올리지 않는다.
