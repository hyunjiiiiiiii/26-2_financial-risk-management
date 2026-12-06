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
        self.assertEqual(len(meta["appendices"]), 6)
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
        m = re.search(r'<script type="application/json" id="tb-data">(.*?)</script>', self.html, re.S)
        data = json.loads(m.group(1))
        ch04 = next(c for c in data["chapters"] if c["id"] == "ch04")
        self.assertEqual([s["id"] for s in ch04["sections"]], ["ch04-s1", "ch04-s2", "ch04-s3", "ch04-s4", "ch04-s5"])
        self.assertEqual(ch04["status"], "sample")
        others = [c for c in data["chapters"] if c["id"] != "ch04"]
        self.assertTrue(all(c["status"] == "planned" for c in others))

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
        self.assertIn("이름(name)이 비어 있습니다", log)


class TestBuildFailures(unittest.TestCase):
    """구조 오류가 있으면 실패 코드와 파일명·원인을 출력하고 기존 결과물을 보존해야 한다."""

    def assertFails(self, mutate, expect):
        with ProjectCopy() as pc:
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
        self.assertFails(lambda pc: pc.edit("chapters/ch02.html", "<!-- CHAPTER_JS_END -->", ""), "필수 마커 누락")

    def test_duplicate_marker(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch02.html", "<!-- CHAPTER_CSS_END -->",
                                            "<!-- CHAPTER_CSS_END --><!-- CHAPTER_CSS_END -->"), "마커 중복")

    def test_id_prefix(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch01.html", 'id="ch01-s1"', 'id="s1"'), "로 시작해야 합니다")

    def test_radio_name_prefix(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch01.html", '<p class="todo">직관적',
                                            '<input type="radio" name="q1"><p class="todo">직관적'), 'name="q1"')

    def test_duplicate_id_across_files(self):
        # 다른 장의 ID 를 그대로 복사한 경우 (접두사 오류 + 중복)
        self.assertFails(lambda pc: pc.edit("chapters/ch02.html", 'id="ch02-s1"', 'id="ch01-s1"'), "ch01-s1")

    def test_wrong_register_key(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch03.html", "registerChapter('ch03'", "registerChapter('ch01'"),
                         "잘못된 장 등록 키")

    def test_unscoped_css(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch06.html", "/* 필요할 때만 추가",
                                            "h2{color:red}\n/* 필요할 때만 추가"), "CSS 선택자 'h2'")

    def test_keyframes_prefix(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch06.html", "/* 필요할 때만 추가",
                                            "@keyframes spin{to{opacity:0}}\n/* 필요할 때만 추가"), "@keyframes")

    def test_h2_without_anchor(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch07.html", "</header>", "</header><h2>id 없는 제목</h2>"),
                         "<h2> 에 id 가 없고")

    def test_broken_internal_link(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch08.html", '<p class="todo">직관적',
                                            '<a href="#ch08-nowhere">x</a><p class="todo">직관적'), "가리키는")

    def test_nested_document_tags(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch09.html", "</header>", "</header><body></body>"), "<body>")

    def test_script_inside_content(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch09.html", "</header>", "</header><script>1</script>"), "<script>")

    def test_external_image(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch10.html", "</header>",
                                            '</header><img src="https://example.com/a.png" alt="">'), "외부 리소스")

    def test_fetch_forbidden(self):
        self.assertFails(lambda pc: pc.edit("chapters/ch10.html", "'use strict';", "'use strict'; fetch('data.json');"),
                         "fetch()")

    def test_invalid_json(self):
        self.assertFails(lambda pc: pc.path("chapters.json").write_text("{", encoding="utf-8"), "JSON 형식 오류")

    def test_unknown_owner(self):
        self.assertFails(lambda pc: pc.edit("chapters.json", '"owner": "팀원 6"', '"owner": "팀원 9"'), "members 에 없습니다")

    def test_appendix_id_prefix(self):
        self.assertFails(lambda pc: pc.edit("appendix/review.html", 'id="ap-review-part1"', 'id="part1"'), "ap-review-")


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
