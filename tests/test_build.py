"""build.py 자동 검증 (Python 표준 라이브러리만 사용).

실행: python -m unittest discover -s tests -v

- 정상 빌드, 결정성(같은 입력 → 같은 출력), 외부 의존성 없음
- 실패 사례: 파일 누락, 마커 누락·중복, ID 접두사, 장 등록 키, CSS 범위, 목차 링크 등
- 실패 시 기존 dist 파일을 덮어쓰지 않는지
- (node 가 설치된 경우) 내장 JavaScript 구문 검사
이 테스트는 구조를 검사할 뿐 학습 내용·수식의 정확성을 보증하지 않습니다.
"""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

COPY_ITEMS = ["index.html", "build.py", "chapters.json", "assets", "chapters", "appendix", "templates"]


def run_build(root, *args):
    """build.main 실행. 반환: (종료 코드, 표준출력+표준오류)"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = build.main(["--root", str(root)] + list(args))
    return code, out.getvalue() + err.getvalue()


class ProjectCopy:
    """프로젝트를 임시 폴더에 복사해 파일을 망가뜨려 보는 도우미."""

    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for item in COPY_ITEMS:
            src = ROOT / item
            if src.is_dir():
                shutil.copytree(src, self.root / item)
            else:
                shutil.copy2(src, self.root / item)
        return self

    def __exit__(self, *exc):
        self.tmp.cleanup()

    def path(self, rel):
        return self.root / rel

    def use_template(self, cid):
        """chapters/<cid>.html 을 공통 템플릿으로 교체한다 (실패 테스트가 실제 장 내용에 의존하지 않도록).
        다른 파일(부록 등)이 그 장의 절로 거는 링크 중 템플릿에 없는 id 는 장 첫머리(#cid)로 돌린다."""
        tpl = (ROOT / "templates/chapter_template.html").read_text(encoding="utf-8").replace("chXX", cid)
        self.path("chapters/{}.html".format(cid)).write_text(tpl, encoding="utf-8")
        ids = set(re.findall(r'id="([^"]+)"', tpl))
        link = re.compile(r'href="#({}-[^"]*)"'.format(re.escape(cid)))
        for p in list(self.root.glob("appendix/*.html")) + list(self.root.glob("chapters/*.html")):
            text = p.read_text(encoding="utf-8")
            fixed = link.sub(lambda m: m.group(0) if m.group(1) in ids else 'href="#{}"'.format(cid), text)
            if fixed != text:
                p.write_text(fixed, encoding="utf-8")

    def edit(self, rel, old, new, count=1):
        p = self.path(rel)
        text = p.read_text(encoding="utf-8")
        assert old in text, "테스트 준비 오류: {} 에 '{}' 없음".format(rel, old)
        p.write_text(text.replace(old, new, count), encoding="utf-8")


class TestBuildSuccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pc = ProjectCopy().__enter__()
        cls.code, cls.log = run_build(cls.pc.root)
        cls.out = cls.pc.path("dist/textbook.html")
        cls.html = cls.out.read_text(encoding="utf-8") if cls.out.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls.pc.__exit__(None, None, None)

    def test_build_succeeds(self):
        self.assertEqual(self.code, 0, self.log)
        self.assertTrue(self.out.exists())

    def test_all_templates_present(self):
        meta = json.loads((ROOT / "chapters.json").read_text(encoding="utf-8"))
        self.assertEqual(len(meta["chapters"]), 10)
        self.assertEqual(len(meta["appendices"]), 4)
        self.assertEqual(len(meta["parts"]), 3)
        self.assertEqual(len(meta["members"]), 7)
        for x in meta["chapters"] + meta["appendices"]:
            self.assertEqual(self.html.count('<template id="tpl-{}">'.format(x["id"])), 1, x["id"])
        for c in meta["chapters"]:
            self.assertEqual(self.html.count("registerChapter('{}'".format(c["id"])), 1, c["id"])

    def test_no_external_dependencies(self):
        self.assertNotRegex(self.html, r"<link\b[^>]*stylesheet")
        self.assertNotRegex(self.html, r"<script\b[^>]*\bsrc=")
        self.assertNotIn("../assets/", self.html)
        self.assertNotIn("fonts.googleapis.com", self.html)
        self.assertNotIn("BUILD:", self.html)

    def test_preview_bootstrap_not_included(self):
        # 마커 밖의 미리보기용 mountChapter 호출은 통합본에 없어야 함 (app.js 의 호출만 존재)
        self.assertEqual(len(re.findall(r"mountChapter\('ch\d\d'", self.html)), 0)
        self.assertNotIn('id="preview-main"', self.html)

    def test_common_assets_embedded_once(self):
        self.assertEqual(self.html.count("/* ===== common.js ===== */"), 1)
        self.assertEqual(self.html.count("/* ===== app.js ===== */"), 1)
        self.assertEqual(self.html.count("/* ===== common ===== */"), 1)
        self.assertLess(self.html.index("common.js ====="), self.html.index("registerChapter('ch01'"))
        self.assertLess(self.html.index("registerChapter('ch10'"), self.html.index("app.js ====="))

    def test_toc_data_from_h2(self):
        """목차 데이터가 각 장 본문의 h2 를 그대로 반영하고 개발용 정보는 담지 않는지 (장 내용과 무관한 검사)."""
        m = re.search(r'<script type="application/json" id="tb-data">(.*?)</script>', self.html, re.S)
        data = json.loads(m.group(1))
        self.assertNotIn("status_labels", data)
        for c in data["chapters"]:
            self.assertTrue(c["sections"], c["id"])
            self.assertTrue(all(s["id"].startswith(c["id"] + "-") for s in c["sections"]), c["id"])
            self.assertNotIn("status", c)
            for s in c["sections"]:
                self.assertIn('id="{}"'.format(s["id"]), self.html)

    def test_ids_unique_in_output(self):
        ids = re.findall(r'\bid="([^"]+)"', self.html)
        dup = sorted({i for i in ids if ids.count(i) > 1})
        self.assertEqual(dup, [])

    def test_deterministic(self):
        code, log = run_build(self.pc.root)
        self.assertEqual(code, 0, log)
        self.assertEqual(self.out.read_text(encoding="utf-8"), self.html)

    def test_check_mode_writes_nothing(self):
        with ProjectCopy() as pc:
            code, log = run_build(pc.root, "--check")
            self.assertEqual(code, 0, log)
            self.assertFalse(pc.path("dist/textbook.html").exists())

    def test_release_fails_while_incomplete(self):
        code, log = run_build(self.pc.root, "--check", "--release")
        self.assertEqual(code, 1)
        self.assertIn("[release]", log)
        self.assertIn("이름·학번이 없습니다", log)

    def test_names_only_from_local_file(self):
        """이름은 chapters.json 이 아니라 Git 제외 파일(plan/인적사항.md)에서만 들어온다."""
        meta = json.loads((ROOT / "chapters.json").read_text(encoding="utf-8"))
        self.assertEqual([set(m) for m in meta["members"]], [{"slot"}] * 7)
        m = re.search(r'<script type="application/json" id="tb-data">(.*?)</script>', self.html, re.S)
        self.assertEqual([set(x) for x in json.loads(m.group(1))["members"]], [{"slot"}] * 7)
        with ProjectCopy() as pc:
            pc.path("plan").mkdir()
            lines = ["제목 줄", "member/1, 총괄: 가나다, 2099000001"] + \
                    ["member/{}: 사람{}, 20990000{:02d}".format(i, i, i) for i in range(2, 8)]
            pc.path(build.PEOPLE_FILE).write_text("\n".join(lines), encoding="utf-8")
            code, log = run_build(pc.root)
            self.assertEqual(code, 0, log)
            html = pc.path("dist/textbook.html").read_text(encoding="utf-8")
            data = json.loads(re.search(r'id="tb-data">(.*?)</script>', html, re.S).group(1))
            _, log = run_build(pc.root, "--check", "--release")
        self.assertNotIn("이름·학번이 없습니다", log)
        self.assertEqual(data["members"][0], {"slot": "팀원 1", "name": "가나다", "student_id": "2099000001", "role": "총괄"})
        self.assertEqual(data["members"][6]["name"], "사람7")


class TestBuildFailures(unittest.TestCase):
    """구조 오류가 있으면 실패 코드와 파일명·원인을 출력하고 기존 결과물을 보존해야 한다."""

    def assertFails(self, mutate, expect, template=None):
        """template 에 장 ID 를 주면 그 장을 공통 템플릿으로 바꾼 상태에서 정상 빌드를 확인한 뒤 망가뜨린다."""
        with ProjectCopy() as pc:
            if template:
                pc.use_template(template)
            code, log = run_build(pc.root)
            self.assertEqual(code, 0, log)
            good = pc.path("dist/textbook.html").read_bytes()
            mutate(pc)
            code, log = run_build(pc.root)
            self.assertEqual(code, 1, "실패해야 하는데 성공함:\n" + log)
            self.assertIn(expect, log)
            self.assertEqual(pc.path("dist/textbook.html").read_bytes(), good, "실패 빌드가 기존 결과물을 덮어씀")
            return log

    def test_missing_chapter_file(self):
        log = self.assertFails(lambda pc: pc.path("chapters/ch05.html").unlink(), "파일이 없습니다")
        self.assertIn("chapters/ch05.html", log)

    def test_missing_marker(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch02.html", "<!-- CHAPTER_JS_END -->", ""), "필수 마커 누락", "ch02")

    def test_duplicate_marker(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch02.html", "<!-- CHAPTER_CSS_END -->",
                                            "<!-- CHAPTER_CSS_END --><!-- CHAPTER_CSS_END -->"), "마커 중복", "ch02")

    def test_id_prefix(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch01.html", 'id="ch01-s1"', 'id="s1"'), "로 시작해야 합니다", "ch01")

    def test_radio_name_prefix(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch01.html", "</header>",
                                            '</header><input type="radio" name="q1">'), 'name="q1"', "ch01")

    def test_duplicate_id_across_files(self):
        # 다른 장의 ID 를 그대로 복사한 경우 (접두사 오류 + 중복)
        self.assertFails(lambda pc: (pc.use_template("ch01"), pc.edit("chapters/ch02.html", 'id="ch02-s1"', 'id="ch01-s1"')),
                         "ch01-s1", "ch02")

    def test_wrong_register_key(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch03.html", "registerChapter('ch03'", "registerChapter('ch01'", count=-1),
                         "잘못된 장 등록 키", "ch03")

    def test_unscoped_css(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch06.html", "/* 필요할 때만 추가",
                                            "h2{color:red}\n/* 필요할 때만 추가"), "CSS 선택자 'h2'", "ch06")

    def test_keyframes_prefix(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch06.html", "/* 필요할 때만 추가",
                                            "@keyframes spin{to{opacity:0}}\n/* 필요할 때만 추가"), "@keyframes", "ch06")

    def test_h2_without_anchor(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch07.html", "</header>", "</header><h2>id 없는 제목</h2>"),
                         "<h2> 에 id 가 없고", "ch07")

    def test_broken_internal_link(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch08.html", "</header>",
                                            '</header><a href="#ch08-nowhere">x</a>'), "가리키는", "ch08")

    def test_nested_document_tags(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch09.html", "</header>", "</header><body></body>"), "<body>", "ch09")

    def test_script_inside_content(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch09.html", "</header>", "</header><script>1</script>"), "<script>", "ch09")

    def test_external_image(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch10.html", "</header>",
                                            '</header><img src="https://example.com/a.png" alt="">'), "외부 리소스", "ch10")

    def test_fetch_forbidden(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch10.html", "'use strict';", "'use strict'; fetch('data.json');"),
                         "fetch()", "ch10")

    def test_invalid_json(self):
        self.assertFails(lambda pc: pc.path("chapters.json").write_text("{", encoding="utf-8"), "JSON 형식 오류")

    def test_unknown_owner(self):
        self.assertFails(lambda pc: pc.edit("chapters.json", '"owner": "팀원 6"', '"owner": "팀원 9"'), "members 에 없습니다")

    def test_appendix_id_prefix(self):
        self.assertFails(lambda pc: pc.edit("appendix/glossary.html", 'id="ap-glossary-part1"', 'id="part1"'), "ap-glossary-")


class TestTemplateAndContent(unittest.TestCase):
    def test_template_follows_rules(self):
        """templates/chapter_template.html 의 chXX 를 실제 번호로 바꾸면 모든 검사를 통과해야 한다."""
        text = (ROOT / "templates/chapter_template.html").read_text(encoding="utf-8").replace("chXX", "ch99")
        probs = build.Problems()
        css = build.extract_styles(build.extract_block(text, "CHAPTER_CSS", "t", probs)[0], "t", probs)
        build.check_css(css, "ch99", "t", probs)
        content, pos = build.extract_block(text, "CHAPTER_CONTENT", "t", probs)
        _, sections, _ = build.check_fragment(content, "ch99-", "chapter", "t", probs, "chapter-ch99", "data-chapter", 1)
        build.extract_scripts(build.extract_block(text, "CHAPTER_JS", "t", probs)[0], "ch99", "t", probs)
        self.assertEqual(probs.errors, [])
        self.assertEqual(len(sections), 7)

    def test_markers_documented_identically(self):
        guide = (ROOT / "docs/GUIDELINES.md").read_text(encoding="utf-8")
        tpl = (ROOT / "templates/chapter_template.html").read_text(encoding="utf-8")
        for m in ("CHAPTER_CSS_START", "CHAPTER_CSS_END", "CHAPTER_CONTENT_START", "CHAPTER_CONTENT_END",
                  "CHAPTER_JS_START", "CHAPTER_JS_END", "registerChapter", "mountChapter"):
            self.assertIn(m, guide, m)
            self.assertIn(m, tpl, m)

    @unittest.skipIf(shutil.which("node") is None, "node 가 없어 JavaScript 구문 검사를 건너뜀")
    def test_javascript_syntax(self):
        with ProjectCopy() as pc:
            code, log = run_build(pc.root)
            self.assertEqual(code, 0, log)
            html = pc.path("dist/textbook.html").read_text(encoding="utf-8")
            scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
            self.assertGreaterEqual(len(scripts), 12)
            for i, js in enumerate(scripts):
                f = pc.path("s{}.js".format(i))
                f.write_text(js, encoding="utf-8")
                r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
