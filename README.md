# 통계적 위험 관리 인터랙티브 보조교재

[26-2] 통계적 위험 관리 기말 팀 과제. 강의노트 1–10번을 바탕으로 개념 설명, 수식, 조작 가능한 시각화, 계산 예제, 확인 퀴즈, AI 검증 기록을 담은 **단일 HTML 보조교재**를 만듭니다.

- 각 팀원은 담당 Chapter 파일만 수정하고 Pull Request를 보냅니다.
- 통합 에디터가 병합한 뒤 `python3 build.py` 한 번으로 최종 교재 **`dist/textbook.html`** 을 만듭니다. 이 파일이 제출 파일이며, 설치나 인터넷 연결 없이 브라우저에서 열립니다.

## 문서 안내

| 문서 | 누가 보나 | 내용 |
|---|---|---|
| [docs/Notice.md](docs/Notice.md) | 모두 | 교수님 공지사항 |
| [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md) | 모두 | **Git으로 작업 올리는 방법** (팀원용 + 통합 에디터용) |
| [docs/AI_GUIDE.md](docs/AI_GUIDE.md) | 모두 | **AI로 작업할 때 지킬 것** (결과 확인, 기록) |
| [docs/GUIDELINES.md](docs/GUIDELINES.md) | 팀원의 AI | Chapter 작성 규칙. AI에게 이 파일을 읽게 하고 작업시키세요 |

## 팀원: 이렇게 작업하세요

1. [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md)대로 저장소를 내려받고 내 브랜치를 만듭니다.
2. 내 파일(`chapters/chXX.html`)을 AI에게 맡깁니다. 강의노트 PDF를 첨부하고 이렇게 말하세요:
   > "docs/GUIDELINES.md를 읽고 그대로 따라서 `chapters/ch03.html`을 작성해줘. 강의노트는 첨부한 PDF야."
3. 내 파일을 더블클릭해서 브라우저로 결과를 확인합니다. 서버나 별도 설치는 필요 없습니다.
4. [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md)대로 올리고 Pull Request를 만듭니다.

참고: `templates/chapter_template.html`(예시 코드), `chapters/ch04.html`(동작 예시 장). 강의노트 PDF를 프로젝트 안에 두려면 `lecture_notes/` 폴더에 넣으세요. 이 폴더는 Git에 올라가지 않습니다.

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

부록 (통합 에디터가 취합): 금융 용어 및 기호 정리 · 핵심 수식 정리 · 종합 복습 문제 · AI 활용 및 결과 검증 · 팀원별 역할 및 기여 내용 · 참고자료 및 출처

## 하지 말 것

- 내 파일 외의 파일 수정 (`assets/`, `index.html`, `build.py`, `chapters.json`, `appendix/`, `templates/`, `docs/`). 수정이 필요하면 통합 에디터에게 요청합니다.
- `main` 브랜치에 직접 push, `git add .`
- 강의노트 PDF, 개인정보, 비밀번호·API 키, 출처가 불분명한 외부 이미지나 데이터를 저장소에 올리기

## 통합 에디터용 명령

Python 3.8 이상, 추가 설치 없음. 맥은 `python3`, 윈도우는 `python` 또는 `py`를 씁니다.

```bash
python3 build.py                              # 개발용 빌드 → dist/textbook.html
python3 build.py --check                      # 검사만 (파일 쓰지 않음)
python3 build.py --release                    # 제출용: 작성 예정 표시, 빈 팀원 이름이 남으면 실패
python3 -m unittest discover -s tests -v      # 자동 테스트
```

- 파일·마커 누락, ID 접두사, 장 등록 키, CSS 범위, 목차 링크 같은 구조 오류가 있으면 빌드가 실패하고 원인을 출력합니다. 실패해도 기존 `dist/textbook.html`은 그대로 남습니다.
- 빌드 검사는 구조만 확인합니다. 내용과 수식은 사람이 검토해야 합니다.
- 장 상태와 팀원 이름은 `chapters.json`에서 관리합니다 (`status`: `planned`, `draft`, `sample`, `review`, `done`).
- `index.html`은 빌드 입력용이라 직접 열면 교재가 보이지 않습니다.

## 파일 구조

```text
├── index.html              통합 교재 shell (빌드 입력)
├── build.py                검사 + 단일 HTML 생성
├── chapters.json           목차, 범위, 담당, 상태
├── assets/css/common.css   공통 디자인
├── assets/js/common.js     공통 API (window.Textbook)
├── assets/js/app.js        통합본 목차, 검색, 이동, 테마
├── chapters/ch01–ch10.html 장별 작업 파일 (팀원 수정)
├── appendix/*.html         부록 6개 (통합 에디터 수정)
├── templates/              공통 템플릿, 예시 코드
├── docs/                   공지, Git 가이드, 작성 지침, 변경 내역
├── tests/test_build.py     자동 검증
└── dist/textbook.html      생성 결과 (Git 제외, 직접 수정 금지)
```

## 브라우저 호환성

최신 Chrome, Edge, Safari, Firefox를 권장합니다. 수식은 MathML(Chrome/Edge 109+)을, 테마는 CSS `light-dark()`(Chrome/Edge 123+, Safari 17.5+, Firefox 120+)를 사용합니다. 외부 웹폰트는 불러오지 않고 시스템 글꼴로 표시합니다.
