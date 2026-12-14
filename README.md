# 통계적 위험 관리 · Interactive Lecture Supplement

연세대학교 통계데이터사이언스학과 2026학년도 2학기 「통계적 위험 관리」 기말 팀 과제 저장소이다. 강의노트 1–10번을 따라가는 **단일 HTML 인터랙티브 보조교재**를 만든다.

- 결과물 `dist/textbook.html` 하나로 실행된다. 설치, 서버, 인터넷 연결이 필요 없다.
- 이 저장소는 수업 과제물이며 교육 목적으로만 작성되었다. 상업적 이용이나 투자 판단을 의도하지 않는다.

## 공개 범위

과제 제출(2026년 12월 16일) 후 **2027년 1월까지만 공개**하고, 이후 비공개(private)로 전환한다. 공개 기간에도 아래 자료는 저장소에 포함하지 않는다.

- 강의노트 원본 PDF (교수자 저작물)
- 팀원 이름·학번 등 개인정보 (제출본 빌드 시 로컬 파일에서만 읽음)
- 비밀번호, API 키 등 비밀값

## 자료 및 데이터 이용 안내

- 본문은 강의노트의 정의와 기호를 따르되, 팀원이 학습용으로 직접 재구성한 설명과 예제이다. 강의노트 위치는 각 장에서 `강의노트 N번 p.x` 형식으로 표시한다.
- 일부 장은 공개 시장 데이터를 교육용 예시로 내장한다. 원 출처와 조회 날짜는 각 장의 참고자료 절에 적는다.

  | 장 | 데이터 | 출처 |
  |---|---|---|
  | 3, 4장 | 미국 국채 수익률 곡선 | U.S. Department of the Treasury, Daily Treasury Par Yield Curve Rates |
  | 6, 9장 | 주가지수 일별 종가 | R 패키지 `qrmdata` (원자료 Yahoo Finance) |
  | 8장 | MSFT 일별 수정종가, 6개월 국채 금리 | Yahoo Finance, multpl.com (원자료 U.S. Treasury) |

- 데이터는 개념 설명을 위한 표본이며 정확성이나 최신성을 보증하지 않는다. 투자 조언이 아니다.
- 각 데이터의 권리는 원 제공자에게 있으며, 이 저장소는 교육 목적의 인용 범위에서만 사용한다.
- AI 도구 활용 내역과 결과 검증 기록은 교재의 부록 「AI 활용 및 결과 검증」에 정리한다.

## 구성

| 부 | Chapter | 주제 | 강의노트 범위 | 담당 |
|---|---|---|---|---|
| 제1부 이자론 및 채권 | 1 | Theory of Interest | 1번 전체 | 팀원 1 |
| | 2 | Bond Pricing | 2번 p.1–20 | 팀원 1 |
| | 3 | Term Structure of Interest Rates | 2번 p.21–38 + 3번 전체 | 팀원 2 |
| | 4 | Duration & Convexity | 4번 전체 | 팀원 3 |
| | 5 | Theory of Immunization | 5번 전체 | 팀원 4 |
| 제2부 금융 데이터 및 파생상품 | 6 | Properties of Financial Data | 6번 전체 | 팀원 7 |
| | 7 | Options & Futures Basics | 7번 전체 | 팀원 5 |
| | 8 | Binomial Option Pricing Model | 8번 전체 | 팀원 6 |
| | 9 | Brownian Motion & GBM | 9번 전체 | 팀원 7 |
| 제3부 포트폴리오 이론 및 최적화 | 10 | Portfolio Selection | 10번 Section 1–5 (CAPM 이전) | 팀원 5 |

부록: 금융 용어 및 기호 정리 · 핵심 수식 정리 · AI 활용 및 결과 검증 · 팀원별 역할 및 기여 내용

## 빌드 및 테스트

Python 3.8 이상 (표준 라이브러리만 사용). 저장소 최상위 폴더에서 실행한다. Windows는 `python3` 대신 `python` 또는 `py`를 쓴다.

```bash
python3 build.py                              # 빌드 → dist/textbook.html
python3 build.py --check                      # 검사만 수행 (파일 미생성)
python3 build.py --release                    # 제출용 검사: 작성 예정 표시나 팀원 이름 누락이 있으면 실패
python3 -m unittest discover -s tests -v      # 자동 테스트
```

- 파일·마커 누락, ID 접두사, 장 등록 키, CSS 범위, 목차 링크 등 구조 오류가 있으면 빌드가 실패하고 원인을 출력한다. 실패 시 기존 `dist/textbook.html`은 유지된다.
- 빌드 검사는 구조만 확인한다. 내용과 수식의 정확성은 별도로 검토한다.
- 팀원 이름·학번·역할은 Git 제외 파일 `plan/인적사항.md`가 있을 때만 결과물에 들어간다. 한 줄에 한 명씩 `member/N[, 역할]: 이름, 학번` 형식으로 적는다. 파일이 없으면 `팀원 N`으로만 표시된다.
- `index.html`은 빌드 입력용이므로 직접 열면 교재가 표시되지 않는다.
- `dist/`는 Git 제외 대상이다.

## 파일 구조

```text
├── index.html              교재 shell (빌드 입력)
├── build.py                검사 및 단일 HTML 생성
├── chapters.json           목차, 강의노트 범위, 담당
├── assets/css/common.css   공통 디자인
├── assets/js/common.js     공통 API (window.Textbook)
├── assets/js/app.js        목차, 검색, 이동, 테마
├── chapters/ch01–ch10.html 장별 원고
├── appendix/*.html         부록 4개
├── templates/              장 작성 템플릿
├── docs/                   과제 공지, Git·AI 가이드, 작성 규격
├── tests/test_build.py     자동 검증
└── dist/textbook.html      생성 결과 (Git 제외)
```

작업 규칙은 [docs/GUIDELINES.md](docs/GUIDELINES.md)(장 작성 규격), [docs/GIT_GUIDE.md](docs/GIT_GUIDE.md)(Git 절차), [docs/AI_GUIDE.md](docs/AI_GUIDE.md)(AI 활용 기준)에 있다.

## 브라우저 호환성

최신 Chrome, Edge, Safari, Firefox를 권장한다. 수식은 MathML(Chrome/Edge 109+), 테마는 CSS `light-dark()`(Chrome/Edge 123+, Safari 17.5+, Firefox 120+)를 사용한다. 외부 웹폰트는 사용하지 않으며 시스템 글꼴로 표시된다.
