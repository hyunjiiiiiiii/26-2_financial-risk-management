# 통계적 위험 관리 인터랙티브 보조교재

[26-2] 통계적 위험 관리 기말 팀 과제 저장소. 강의노트 1–10번을 바탕으로 개념 설명, 수식, 조작 가능한 시각화, 계산 예제, 확인 퀴즈, AI 검증 기록을 포함한 **단일 HTML 보조교재**를 제작한다.

- 각 팀원은 담당 Chapter 파일만 수정하고 Pull Request로 제출한다.
- 통합 에디터가 병합 후 `python3 build.py`로 최종 교재 **`dist/textbook.html`** 을 생성한다. 이 파일이 제출물이며, 별도 설치나 인터넷 연결 없이 브라우저에서 실행된다.

## 문서

| 문서 | 대상 | 내용 |
|---|---|---|
| [docs/Notice.md](docs/Notice.md) | 전체 | 교수님 공지사항 (과제 요구사항, 평가 기준) |
| [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md) | 전체 | Git 작업 및 통합 절차 |
| [docs/AI_GUIDE.md](docs/AI_GUIDE.md) | 전체 | AI 활용 시 준수 사항 (결과 검증, 기록) |
| [docs/GUIDELINES.md](docs/GUIDELINES.md) | AI 읽기용 | Chapter 작성 규격 |

## 작업 절차

1. [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md)에 따라 저장소를 clone하고 담당 브랜치를 생성한다.
2. 담당 파일(`chapters/chXX.html`)을 [docs/GUIDELINES.md](docs/GUIDELINES.md)와 담당 강의노트를 기준으로 작성한다.
3. 담당 파일을 브라우저로 열어 결과를 확인한다. 별도 서버나 설치는 필요하지 않다.
4. [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md)에 따라 push 후 Pull Request를 생성한다.

참고 파일: `templates/chapter_template.html`(예시 코드), `chapters/ch04.html`(동작 예시). 강의노트 PDF는 `lecture_notes/` 폴더에 둔다 (Git 제외 대상).

## 분담표

| 부 | Chapter | 주제 | 강의노트 범위 | 담당 | 파일 | 브랜치 |
|---|---|---|---|---|---|---|
| 제1부 이자론 및 채권 | 1 | Theory of Interest | 1번 전체 (p.1–14) | 팀원 1 | `ch01.html` | `member/1` |
| | 2 | Bond Pricing | 2번 p.1–20 | 팀원 1 | `ch02.html` | `member/1` |
| | 3 | Term Structure of Interest Rates | 2번 p.21–38 + 3번 전체 | 팀원 2 | `ch03.html` | `member/2` |
| | 4 | Duration & Convexity | 4번 전체 | 팀원 3 | `ch04.html` | `member/3` |
| | 5 | Theory of Immunization | 5번 전체 | 팀원 4 | `ch05.html` | `member/4` |
| 제2부 금융 데이터 및 파생상품 | 6 | Properties of Financial Data | 6번 전체 | 팀원 7 | `ch06.html` | `member/7` |
| | 7 | Options & Futures Basics | 7번 전체 | 팀원 5 | `ch07.html` | `member/5` |
| | 8 | Binomial Option Pricing Model | 8번 전체 | 팀원 6 | `ch08.html` | `member/6` |
| | 9 | Brownian Motion & GBM | 9번 전체 | 팀원 7 | `ch09.html` | `member/7` |
| 제3부 포트폴리오 이론 및 최적화 | 10 | Portfolio Selection | 10번 Section 1–5 (CAPM 이전) | 팀원 5 | `ch10.html` | `member/5` |

부록 (통합 에디터 취합): 금융 용어 및 기호 정리 · 핵심 수식 정리 · 종합 복습 문제 · AI 활용 및 결과 검증 · 팀원별 역할 및 기여 내용 · 참고자료 및 출처

## 금지 사항

- 담당 파일 외 수정 (`assets/`, `index.html`, `build.py`, `chapters.json`, `appendix/`, `templates/`, `docs/`). 수정이 필요한 경우 통합 에디터에게 요청한다.
- `main` 브랜치 직접 push, `git add .` 사용
- 강의노트 PDF, 개인정보, 비밀번호·API 키, 출처가 불분명한 외부 이미지·데이터 업로드

## 빌드 및 테스트

Python 3.8 이상 (표준 라이브러리만 사용). macOS는 `python3`, Windows는 `python` 또는 `py`를 사용한다.

아래 명령은 저장소 최상위 폴더(`build.py`가 있는 위치, clone한 폴더)에서 실행한다. VS Code에서 저장소 폴더를 열고 터미널을 띄우면 해당 위치에서 시작한다. 다른 위치에서는 `python3 <저장소 경로>/build.py`로 실행할 수 있다.

```bash
python3 build.py                              # 개발용 빌드 → dist/textbook.html
python3 build.py --check                      # 검사만 수행 (파일 미생성)
python3 build.py --release                    # 제출용 검사: 작성 예정 표시, 빈 팀원 이름이 남으면 실패
python3 -m unittest discover -s tests -v      # 자동 테스트
```

- 파일·마커 누락, ID 접두사, 장 등록 키, CSS 범위, 목차 링크 등 구조 오류가 있으면 빌드가 실패하고 원인을 출력한다. 실패 시 기존 `dist/textbook.html`은 유지된다.
- 빌드 검사는 구조만 확인한다. 내용과 수식의 정확성은 별도로 검토해야 한다.
- 장 상태와 팀원 이름은 `chapters.json`에서 관리한다 (`status`: `planned`, `draft`, `sample`, `review`, `done`).
- `index.html`은 빌드 입력용이므로 직접 열면 교재가 표시되지 않는다.
- `dist/`는 `.gitignore` 대상이며 저장소에 올라가지 않는다.

## 파일 구조

```text
├── index.html              통합 교재 shell (빌드 입력)
├── build.py                검사 및 단일 HTML 생성
├── chapters.json           목차, 범위, 담당, 상태
├── assets/css/common.css   공통 디자인
├── assets/js/common.js     공통 API (window.Textbook)
├── assets/js/app.js        통합본 목차, 검색, 이동, 테마
├── chapters/ch01–ch10.html 장별 작업 파일 (팀원 수정)
├── appendix/*.html         부록 6개 (통합 에디터 수정)
├── templates/              공통 템플릿, 예시 코드
├── docs/                   공지, Git·AI 가이드, 작성 규격
├── tests/test_build.py     자동 검증
└── dist/textbook.html      생성 결과 (Git 제외, 직접 수정 금지)
```

## 브라우저 호환성

최신 Chrome, Edge, Safari, Firefox를 권장한다. 수식은 MathML(Chrome/Edge 109+), 테마는 CSS `light-dark()`(Chrome/Edge 123+, Safari 17.5+, Firefox 120+)를 사용한다. 외부 웹폰트는 사용하지 않으며 시스템 글꼴로 표시된다.
