# Git 작업 규칙

## 브랜치 / 담당 파일

| 담당 | 브랜치 | 수정 파일 |
|---|---|---|
| 팀원 1 | `member/1` | `chapters/ch01.html`, `chapters/ch02.html` |
| 팀원 2 | `member/2` | `chapters/ch03.html` |
| 팀원 3 | `member/3` | `chapters/ch04.html` |
| 팀원 4 | `member/4` | `chapters/ch05.html` |
| 팀원 5 | `member/5` | `chapters/ch07.html`, `chapters/ch10.html` |
| 팀원 6 | `member/6` | `chapters/ch08.html` |
| 팀원 7 | `member/7` | `chapters/ch06.html`, `chapters/ch09.html` |

- 브랜치는 분담안의 팀원 번호를 따릅니다. 아래 예시의 `member/2`, `ch03.html`은 본인 것으로 바꿔 쓰세요.
- 담당 파일만 수정하고 commit합니다. `git add .` 대신 파일 경로를 지정하세요.
- `main`에 직접 push하지 않습니다. PR로만 반영합니다.
- 공통 파일(`assets/`, `build.py`, `chapters.json`, `index.html`, `appendix/`, `templates/`, `docs/`)을 바꿔야 하면 통합 에디터에게 요청합니다.

## 팀원

### 1. 준비 (최초 1회)

```bash
git clone <repo-url> && cd <repo>
git checkout -b member/2            # 이후에는 git checkout member/2
```

### 2. 브라우저로 확인

| 확인할 것 | 방법 |
|---|---|
| 내 장만 | `chapters/ch03.html`을 더블클릭해 브라우저로 엽니다. 저장한 뒤 새로고침하면 반영됩니다. |
| 전체 교재 | `python3 build.py`(Windows: `python build.py`)를 실행한 뒤 `dist/textbook.html`을 엽니다. 목차, 장 이동, 이전·다음 버튼까지 제출본과 똑같이 보입니다. |

- 빌드 명령은 저장소 최상위 폴더(`build.py`가 있는 clone한 폴더)에서 실행합니다. Python 3.8 이상만 있으면 되고 추가 설치는 없습니다.
- 빌드가 실패하면 `[오류]` 줄에 파일과 원인이 나옵니다.
- **`dist/`는 `.gitignore`에 들어 있어서 git에 올라가지 않습니다.** 각자 빌드해도 저장소에는 영향이 없습니다.
- 다른 팀원이 main에 병합한 장까지 함께 보려면 `git pull origin main`을 먼저 실행합니다.

### 3. 올리기

```bash
git add chapters/ch03.html
git commit -m "ch03: <요약>"
git push -u origin member/2
```

- GitHub에서 PR을 `member/2 → main`으로 만듭니다. 설명은 구현한 내용을 한두 줄로 적으면 충분합니다.
- commit과 push는 AI에게 맡겨도 됩니다. 담당 파일만 포함됐는지 확인하세요.
- PR을 연 뒤 다시 push하면 같은 PR에 반영됩니다.
- 각자 자기 브랜치에만 push하므로 push 전에 매번 pull할 필요는 없습니다. push가 `rejected`로 거부되면(다른 컴퓨터에서 같은 브랜치에 push한 경우 등) `git pull` 후 다시 push합니다.

## 통합 에디터

초기 배포:

```bash
git add . && git commit -m "Initial project setup"     # plan/, dist/, *.pdf 는 .gitignore로 제외됨
git remote add origin https://github.com/<id>/<repo>.git
git push -u origin main
```

그다음 Settings → Collaborators에서 팀원을 초대합니다. Private 저장소에서 `main` 보호 규칙(PR 필수)을 쓰려면 GitHub Pro가 필요하고, 학생은 GitHub Education으로 무료로 받을 수 있습니다.

PR 검토:

```bash
git fetch && git checkout member/2
python3 build.py                        # 실패하면 [오류] 내용을 PR 코멘트로 전달
open dist/textbook.html                 # 해당 장과 다른 장 사이 이동 확인
```

PR 페이지에서 Files changed가 담당 파일뿐인지 확인한 뒤 Merge합니다.

최종 제출:

```bash
git checkout main && git pull
python3 build.py --release              # 작성 예정(.todo), 빈 팀원 이름, done이 아닌 상태가 남으면 실패
```

결과물 `dist/textbook.html` 하나를 제출합니다. 팀원 이름·학번은 Git에 올리지 않는 `plan/인적사항.md`에서 빌드 시에만 읽습니다.
