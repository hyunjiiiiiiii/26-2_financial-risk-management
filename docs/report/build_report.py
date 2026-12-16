#!/usr/bin/env python3
"""보고서 원고(docs/report/report.md)를 제출용 HTML로 만든다.

    python3 docs/report/build_report.py         # → dist/report.html
    python3 docs/report/build_report.py --pdf   # → dist/report.pdf 도 함께 (Chrome 필요)

원고에는 이름·학번 없이 '팀원 N'만 쓴다(공개 저장소).
plan/인적사항.md(Git 제외)가 있으면 결과물의 팀원 표와 '#### 팀원 N' 제목에 이름·학번을 넣는다.
결과물은 dist/ 에 만들어지므로 commit 되지 않는다.
"""
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "report" / "report.md"
OUT = ROOT / "dist" / "report.html"
sys.path.insert(0, str(ROOT))
import build  # noqa: E402  (plan/인적사항.md 읽는 함수를 교재 빌드와 같이 쓴다)

CSS = """
@page{size:A4;margin:18mm 17mm}
body{font-family:"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;font-size:10.5pt;line-height:1.65;color:#1b1e28;max-width:46rem;margin:2rem auto;padding:0 1rem}
h1{font-size:19pt;margin:0 0 .3rem}
h1+p{margin-top:0;color:#334}
h2{font-size:13.5pt;margin:1.6rem 0 .5rem;padding-bottom:.2rem;border-bottom:1.5px solid #1b1e28;break-after:avoid}
h3{font-size:11.5pt;margin:1.1rem 0 .4rem;break-after:avoid}
h4{font-size:10.5pt;margin:.9rem 0 .2rem;break-after:avoid}
table{border-collapse:collapse;width:100%;margin:.5rem 0 .9rem;font-size:9.5pt;break-inside:auto}
th,td{border:1px solid #c9cdd6;padding:.3rem .45rem;vertical-align:top;text-align:left}
th{background:#f1f3f7}
tr{break-inside:avoid}
td:first-child{white-space:nowrap}
ul,ol{padding-left:1.3rem}
li{margin:.15rem 0}
code{font-family:Menlo,Consolas,monospace;font-size:.9em}
a{color:inherit}
@media print{body{margin:0;max-width:none;padding:0}}
"""


def add_names(md, people):
    """팀원 표(team:start~end)에 학번 열을 붙이고, 이름을 '팀원 N · 이름'으로 넣는다."""
    if not people:
        return md

    def table(m):
        lines = m.group(1).strip("\n").split("\n")
        out = []
        for i, line in enumerate(lines):
            cells = line.strip().strip("|").split("|")
            first = cells[0].strip()
            if i == 0:
                cells = [" 팀원 ", " 학번 "] + cells[1:]
            elif i == 1:
                cells = ["---", "---"] + cells[1:]
            else:
                p = people.get(first, {})
                cells = [" {} · {} ".format(first, p["name"]) if p else cells[0], " {} ".format(p.get("student_id", ""))] + cells[1:]
            out.append("|" + "|".join(cells) + "|")
        return "\n".join(out)

    md = re.sub(r"<!-- team:start -->\n(.*?)<!-- team:end -->", table, md, flags=re.S)
    return re.sub(r"^(#### (팀원 \d+))\s*$",
                  lambda m: m.group(1) + (" · " + people[m.group(2)]["name"] if m.group(2) in people else ""),
                  md, flags=re.M)


def to_html(md):
    try:
        import markdown
        return markdown.markdown(md, extensions=["tables"])
    except ImportError:
        if not shutil.which("pandoc"):
            sys.exit("Markdown 변환기가 없습니다: pip install markdown 또는 pandoc 설치")
        return subprocess.run(["pandoc", "-f", "gfm", "-t", "html"], input=md, capture_output=True, text=True, check=True).stdout


def main():
    probs = build.Problems()
    people = build.load_people(ROOT, probs)
    md = SRC.read_text(encoding="utf-8")
    body = to_html(re.sub(r"<!-- team:(start|end) -->\n?", "", add_names(md, people)))
    title = re.search(r"^# (.+)$", md, re.M).group(1)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text('<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><title>{}</title><style>{}</style></head>\n<body>\n{}\n</body></html>\n'
                   .format(title, CSS, body), encoding="utf-8")
    print("보고서: {}{}".format(OUT, "" if people else " (plan/인적사항.md 없음: 이름 없이 '팀원 N'으로만 표시)"))
    left = re.findall(r"\[작성 필요[^\]]*\]", md)
    if left:
        print("아직 채울 곳 {}개: {}".format(len(left), ", ".join(left)))

    if "--pdf" in sys.argv:
        chrome = next((c for c in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                                   shutil.which("google-chrome") or "", shutil.which("chromium") or ""] if c and pathlib.Path(c).exists()), None)
        if not chrome:
            sys.exit("Chrome을 찾지 못했습니다. dist/report.html 을 브라우저로 열어 PDF로 인쇄하세요.")
        pdf = OUT.with_suffix(".pdf")
        subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        "--print-to-pdf=" + str(pdf), OUT.as_uri()], check=True, capture_output=True)
        print("PDF: {}".format(pdf))


if __name__ == "__main__":
    main()
