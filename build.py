#!/usr/bin/env python3
"""통계적 위험 관리 보조교재 빌드 스크립트 (Python 표준 라이브러리만 사용).

사용법
    python build.py              개발용 빌드 → dist/textbook.html
    python build.py --release    제출용 검사 포함 (작성 예정 표시나 팀원 이름 누락이 있으면 실패)
    python build.py --check      검사만 하고 파일은 쓰지 않음

동작
    1. chapters.json 과 chapters/chXX.html, appendix/*.html 을 읽는다.
       팀원 이름·학번·역할은 plan/인적사항.md (Git 제외, 로컬 전용) 가 있을 때만 결과물에 넣는다.
    2. 마커(CHAPTER_CSS / CHAPTER_CONTENT / CHAPTER_JS, APPENDIX_CONTENT) 사이를 추출하고
       ID 접두사, CSS 범위, 장 등록 키, 목차 링크 등 구조를 검사한다.
    3. index.html shell 에 공통 CSS + 장별 CSS, 장별 <template>, 목차 데이터,
       공통 JS → 장별 등록 JS → 라우터 순으로 내장해 단일 HTML 을 만든다.
    4. 오류가 하나라도 있으면 기존 dist 파일을 건드리지 않고 종료 코드 1 로 끝낸다.

주의: 이 스크립트는 구조만 검사한다. 수식의 정확성이나 학습 품질은 보증하지 않는다.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parent
CHAPTER_ID_RE = re.compile(r"^ch\d{2}$")
APPENDIX_ID_RE = re.compile(r"^ap-[a-z]+$")
PEOPLE_FILE = "plan/인적사항.md"
PEOPLE_RE = re.compile(r"^\s*[-*]?\s*member/(\d+)\s*(?:,\s*([^:：]+?))?\s*[:：]\s*([^,，]+?)\s*[,，]\s*(\d{6,})\s*$")
CHAPTER_MARKERS = ("CHAPTER_CSS", "CHAPTER_CONTENT", "CHAPTER_JS")
APPENDIX_MARKERS = ("APPENDIX_CONTENT",)
SHELL_SLOTS = ("BUILD:STYLE", "BUILD:TEMPLATES", "BUILD:DATA", "BUILD:SCRIPTS")
FORBIDDEN_CONTENT_TAGS = {"html", "head", "body", "script", "style", "link", "meta", "base", "iframe"}
FORBIDDEN_JS = [
    (re.compile(r"window\.onload\s*="), "window.onload 덮어쓰기 금지 (init 안에서 처리)"),
    (re.compile(r"document\.write\s*\("), "document.write 사용 금지"),
    (re.compile(r"\bfetch\s*\("), "fetch() 금지: file:// 와 오프라인에서 실패합니다 (데이터는 JS 안에 내장)"),
    (re.compile(r"XMLHttpRequest"), "XMLHttpRequest 금지: file:// 와 오프라인에서 실패합니다"),
    (re.compile(r"\bimport\s*\("), "동적 import() 금지"),
    (re.compile(r"mountChapter\s*\("), "mountChapter 는 마커 밖의 미리보기 코드에서만 호출합니다"),
]


class Problems:
    """오류(빌드 실패)와 경고(빌드 계속)를 파일 단위로 모은다."""

    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, where, msg):
        self.errors.append("{}: {}".format(where, msg))

    def warn(self, where, msg):
        self.warnings.append("{}: {}".format(where, msg))


# --------------------------------------------------------------------------- 마커

def marker_re(name):
    return re.compile(r"<!--\s*" + re.escape(name) + r"\s*-->")


def extract_block(text, name, where, probs):
    """<!-- NAME_START --> ... <!-- NAME_END --> 사이 텍스트. 오류 시 None."""
    start_name, end_name = name + "_START", name + "_END"
    starts = list(marker_re(start_name).finditer(text))
    ends = list(marker_re(end_name).finditer(text))
    loose_s = len(re.findall(re.escape(start_name), text))
    loose_e = len(re.findall(re.escape(end_name), text))
    if not starts or not ends:
        missing = [n for n, l in ((start_name, starts), (end_name, ends)) if not l]
        probs.error(where, "필수 마커 누락: " + ", ".join("<!-- {} -->".format(m) for m in missing))
        return None
    if len(starts) > 1 or len(ends) > 1 or loose_s > 1 or loose_e > 1:
        probs.error(where, "마커 중복: {} / {} 는 각각 한 번만 있어야 합니다".format(start_name, end_name))
        return None
    if starts[0].end() > ends[0].start():
        probs.error(where, "마커 순서 오류: {} 가 {} 보다 뒤에 있습니다".format(start_name, end_name))
        return None
    return text[starts[0].end():ends[0].start()], starts[0].start()


# --------------------------------------------------------------------------- HTML 검사

class ContentParser(HTMLParser):
    """본문 fragment 의 태그·속성·h2 목차를 수집한다."""

    VOID = {"area", "br", "col", "embed", "hr", "img", "input", "source", "track", "wbr",
            "link", "meta", "base", "param"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.top_level = []          # (tag, attrs)
        self.depth = 0
        self.ids = []                # (id, line)
        self.names = []              # (name, line)
        self.label_fors = []         # (for, line)
        self.hrefs = []              # (href, line)
        self.srcs = []               # (attr, value, line)
        self.url_refs = []           # (#id inside url(...), line)
        self.handlers = []           # (attr, line)
        self.forbidden = []          # (tag, line)
        self.headings = []           # dict(id, text, line)
        self.stack = []              # [(tag, id)]
        self._h2 = None
        self.used_section_ids = set()
        self.text_outside = False

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        a = dict(attrs)
        if self.depth == 0:
            self.top_level.append((tag, a))
        if tag in FORBIDDEN_CONTENT_TAGS:
            self.forbidden.append((tag, line))
        for k, v in attrs:
            v = v or ""
            if k == "id":
                self.ids.append((v, line))
            elif k == "name" and tag in ("input", "select", "textarea", "button"):
                self.names.append((v, line))
            elif k == "for" and tag == "label":
                self.label_fors.append((v, line))
            elif k in ("href", "xlink:href"):
                self.hrefs.append((v, line))
            elif k in ("src", "srcset", "poster", "data"):
                self.srcs.append((k, v, line))
            if k.startswith("on"):
                self.handlers.append((k, line))
            for ref in re.findall(r"url\(\s*['\"]?#([^)'\"\s]+)", v):
                self.url_refs.append((ref, line))
        if tag == "h2":
            self._h2 = {"id": a.get("id"), "text": "", "line": line,
                        "section": next((sid for t, sid in reversed(self.stack) if t == "section" and sid), None)}
        if tag not in self.VOID:
            self.stack.append((tag, a.get("id")))
            self.depth += 1

    def handle_startendtag(self, tag, attrs):
        # <rect ... /> 같은 self-closing 은 깊이를 바꾸지 않는다
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.stack.pop()
            self.depth -= 1

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if tag == "h2" and self._h2 is not None:
            self.headings.append(self._h2)
            self._h2 = None
        # 짝이 맞는 가장 가까운 태그까지 닫는다 (느슨한 HTML 허용)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                self.depth = len(self.stack)
                return

    def handle_data(self, data):
        if self._h2 is not None:
            self._h2["text"] += data
        if self.depth == 0 and data.strip():
            self.text_outside = True


def check_fragment(fragment, prefix, kind, where, probs, root_class, data_attr, offset_line):
    """본문 fragment 검사. 반환: (ids, sections)"""
    p = ContentParser()
    p.feed(fragment)
    p.close()
    L = lambda n: n + offset_line - 1  # 원본 파일 기준 줄 번호

    if len(p.top_level) != 1 or p.top_level[0][0] != "article" or p.text_outside:
        probs.error(where, "마커 안에는 <article> 하나만 있어야 합니다 (현재 최상위 요소: {})".format(
            ", ".join(t for t, _ in p.top_level) or "없음"))
    else:
        a = p.top_level[0][1]
        classes = (a.get("class") or "").split()
        if kind not in classes or root_class not in classes:
            probs.error(where, '<article> 에 class="{} {}" 가 필요합니다'.format(kind, root_class))
        if a.get(data_attr) != prefix.rstrip("-"):
            probs.error(where, '<article> 에 {}="{}" 가 필요합니다'.format(data_attr, prefix.rstrip("-")))

    for tag, line in p.forbidden:
        probs.error(where, "{}행: 본문 마커 안에 <{}> 를 넣을 수 없습니다".format(L(line), tag))
    for attr, line in p.handlers:
        probs.error(where, "{}행: 인라인 이벤트 속성 {} 금지 (init 함수에서 addEventListener 사용)".format(L(line), attr))

    ids = []
    for v, line in p.ids:
        if not v.startswith(prefix):
            probs.error(where, '{}행: id="{}" 는 "{}" 로 시작해야 합니다'.format(L(line), v, prefix))
        ids.append((v, L(line)))
    seen = {}
    for v, line in ids:
        if v in seen:
            probs.error(where, '{}행: id="{}" 중복 (처음: {}행)'.format(line, v, seen[v]))
        seen.setdefault(v, line)
    for v, line in p.names:
        if not v.startswith(prefix):
            probs.error(where, '{}행: name="{}" 는 "{}" 로 시작해야 합니다'.format(L(line), v, prefix))
    for v, line in p.label_fors:
        if v not in seen:
            probs.error(where, '{}행: <label for="{}"> 가 가리키는 id 가 없습니다'.format(L(line), v))
    for v, line in p.url_refs:
        if not v.startswith(prefix):
            probs.error(where, '{}행: url(#{}) 참조 id 는 "{}" 로 시작해야 합니다'.format(L(line), v, prefix))
    for attr, v, line in p.srcs:
        if v.startswith("data:"):
            continue
        if re.match(r"^(https?:)?//", v):
            probs.error(where, '{}행: 외부 리소스 {}="{}" 금지 (오프라인에서 동작해야 합니다)'.format(L(line), attr, v))
        else:
            probs.error(where, '{}행: 로컬 파일 {}="{}" 는 단일 HTML 에 포함되지 않습니다. SVG 를 직접 작성하거나 data: URI 를 사용하세요'.format(L(line), attr, v))

    sections = []
    for h in p.headings:
        anchor = h["id"]
        if not anchor and h["section"] and h["section"] not in p.used_section_ids:
            anchor = h["section"]
        if not anchor:
            probs.error(where, "{}행: <h2> 에 id 가 없고, id 있는 <section> 의 첫 h2 도 아닙니다 (목차를 만들 수 없음)".format(L(h["line"])))
            continue
        p.used_section_ids.add(anchor)
        sections.append({"id": anchor, "title": " ".join(h["text"].split())})
    return ids, sections, [(h, L(line)) for h, line in p.hrefs]


# --------------------------------------------------------------------------- CSS 검사

def split_css_blocks(css):
    """최상위 (prelude, body) 목록. 블록 없는 문장은 (stmt, None)."""
    out, i, n, start = [], 0, len(css), 0
    while i < n:
        ch = css[i]
        if ch in "\"'":
            j = css.find(ch, i + 1)
            i = n if j == -1 else j + 1
            continue
        if ch == ";":
            stmt = css[start:i].strip()
            if stmt:
                out.append((stmt, None))
            start = i + 1
        elif ch == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                if css[j] == "{":
                    depth += 1
                elif css[j] == "}":
                    depth -= 1
                j += 1
            if depth:
                raise ValueError("중괄호 { } 짝이 맞지 않습니다")
            out.append((css[start:i].strip(), css[i + 1:j - 1]))
            i = start = j
            continue
        elif ch == "}":
            raise ValueError("닫는 중괄호 } 가 남습니다")
        i += 1
    if css[start:].strip():
        out.append((css[start:].strip(), None))
    return out


def check_css(css, cid, where, probs):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    scope = ".chapter-" + cid
    try:
        blocks = split_css_blocks(css)
    except ValueError as e:
        probs.error(where, "CSS 구문 오류: {}".format(e))
        return

    def walk(items):
        for prelude, body in items:
            low = prelude.lower()
            if body is None:
                probs.error(where, "CSS 문장 '{}' 금지 (@import, 외부 스타일시트 등)".format(prelude[:60]))
                continue
            if low.startswith(("@media", "@supports", "@container")):
                try:
                    walk(split_css_blocks(body))
                except ValueError as e:
                    probs.error(where, "CSS 구문 오류: {}".format(e))
                continue
            m = re.match(r"@(-webkit-)?keyframes\s+([\w-]+)", prelude)
            if m:
                if not m.group(2).startswith(cid + "-"):
                    probs.error(where, "@keyframes 이름 '{}' 는 '{}-' 로 시작해야 합니다".format(m.group(2), cid))
                continue
            if low.startswith("@"):
                probs.error(where, "CSS 규칙 '{}' 는 장별 CSS 에서 사용할 수 없습니다".format(prelude[:40]))
                continue
            for sel in prelude.split(","):
                sel = sel.strip()
                if not re.match(re.escape(scope) + r"(?![\w-])", sel):
                    probs.error(where, "CSS 선택자 '{}' 는 '{}' 로 시작해야 합니다".format(sel, scope))
    walk(blocks)


def extract_styles(block, where, probs):
    if re.search(r"<link\b", block, re.I):
        probs.error(where, "CHAPTER_CSS 안에 <link> (외부 스타일시트) 금지")
    rest = re.sub(r"<style[^>]*>.*?</style\s*>", "", block, flags=re.S | re.I)
    rest = re.sub(r"<!--.*?-->", "", rest, flags=re.S)
    if rest.strip():
        probs.error(where, "CHAPTER_CSS 마커 안에는 <style> 요소만 둘 수 있습니다")
    return "\n".join(re.findall(r"<style[^>]*>(.*?)</style\s*>", block, flags=re.S | re.I))


def extract_scripts(block, cid, where, probs):
    if re.search(r"<script\b[^>]*\bsrc\s*=", block, re.I):
        probs.error(where, "CHAPTER_JS 안에 <script src> 금지 (코드를 직접 작성)")
    rest = re.sub(r"<script[^>]*>.*?</script\s*>", "", block, flags=re.S | re.I)
    rest = re.sub(r"<!--.*?-->", "", rest, flags=re.S)
    if rest.strip():
        probs.error(where, "CHAPTER_JS 마커 안에는 <script> 요소만 둘 수 있습니다")
    code = "\n".join(re.findall(r"<script[^>]*>(.*?)</script\s*>", block, flags=re.S | re.I))
    keys = re.findall(r"registerChapter\s*\(\s*['\"]([^'\"]*)['\"]", code)
    if not keys:
        probs.error(where, "window.Textbook.registerChapter('{}', function init(root) {{...}}) 가 없습니다".format(cid))
    for k in keys:
        if k != cid:
            probs.error(where, "잘못된 장 등록 키 '{}' (이 파일은 '{}' 로 등록해야 합니다)".format(k, cid))
    if len(keys) > 1:
        probs.error(where, "registerChapter 는 한 번만 호출해야 합니다 ({}회)".format(len(keys)))
    for rx, msg in FORBIDDEN_JS:
        if rx.search(code):
            probs.error(where, msg)
    if re.search(r"document\.(getElementById|querySelector(All)?)\s*\(", code):
        probs.warn(where, "document.getElementById/querySelector 대신 root.querySelector 사용을 권장합니다")
    return block.strip()


# --------------------------------------------------------------------------- 메타데이터

def load_meta(root, probs):
    path = root / "chapters.json"
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        probs.error("chapters.json", "파일이 없습니다")
        return None
    except json.JSONDecodeError as e:
        probs.error("chapters.json", "JSON 형식 오류: {}행 {}열 {}".format(e.lineno, e.colno, e.msg))
        return None
    for key in ("title", "subtitle", "members", "parts", "chapters", "appendices"):
        if key not in meta:
            probs.error("chapters.json", "필수 항목 '{}' 누락".format(key))
    if probs.errors:
        return None
    slots = [m.get("slot") for m in meta["members"]]
    parts = {p.get("id") for p in meta["parts"]}
    seen = set()
    for i, c in enumerate(meta["chapters"]):
        where = "chapters.json chapters[{}]".format(i)
        for key in ("id", "number", "part", "title", "title_ko", "lecture", "owner"):
            if key not in c:
                probs.error(where, "필수 항목 '{}' 누락".format(key))
        cid = c.get("id", "")
        if not CHAPTER_ID_RE.match(cid):
            probs.error(where, "id '{}' 는 ch01 형식이어야 합니다".format(cid))
        elif c.get("number") != int(cid[2:]):
            probs.error(where, "number {} 와 id {} 가 맞지 않습니다".format(c.get("number"), cid))
        if cid in seen:
            probs.error(where, "id '{}' 중복".format(cid))
        seen.add(cid)
        if c.get("part") not in parts:
            probs.error(where, "part {} 가 parts 에 없습니다".format(c.get("part")))
        if c.get("owner") not in slots:
            probs.error(where, "owner '{}' 가 members 에 없습니다".format(c.get("owner")))
    for i, a in enumerate(meta["appendices"]):
        where = "chapters.json appendices[{}]".format(i)
        for key in ("id", "number", "title", "file"):
            if key not in a:
                probs.error(where, "필수 항목 '{}' 누락".format(key))
        if not APPENDIX_ID_RE.match(a.get("id", "")):
            probs.error(where, "id '{}' 는 ap-소문자 형식이어야 합니다".format(a.get("id")))
        if a.get("id") in seen:
            probs.error(where, "id '{}' 중복".format(a.get("id")))
        seen.add(a.get("id"))
    return meta


def load_people(root, probs):
    """plan/인적사항.md 의 'member/N[, 역할]: 이름, 학번' 줄을 읽어 {'팀원 N': {...}} 로 돌려준다.

    이 파일은 Git 에 올리지 않는 로컬 전용 파일이다. 없으면 빈 dict (결과물에는 '팀원 N' 만 표시).
    """
    path = root / PEOPLE_FILE
    if not path.is_file():
        return {}
    text = read_text(path, PEOPLE_FILE, probs)
    people = {}
    for i, line in enumerate((text or "").splitlines(), 1):
        if "member/" not in line:
            continue
        m = PEOPLE_RE.match(line)
        if not m:
            probs.warn(PEOPLE_FILE, "{}행을 읽지 못했습니다 (형식: member/N[, 역할]: 이름, 학번)".format(i))
            continue
        people["팀원 " + m.group(1)] = {"name": m.group(3), "student_id": m.group(4), "role": (m.group(2) or "").strip()}
    return people


# --------------------------------------------------------------------------- 빌드

def read_text(path, where, probs):
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        probs.error(where, "파일이 없습니다")
    except UnicodeDecodeError:
        probs.error(where, "UTF-8 로 저장되어 있지 않습니다")
    return None


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def build(root, release=False):
    """검사 + 조립. 반환: (html 또는 None, Problems, summary rows)"""
    probs = Problems()
    meta = load_meta(root, probs)
    if meta is None:
        return None, probs, []

    styles = [("common", read_text(root / "assets/css/common.css", "assets/css/common.css", probs))]
    common_js = read_text(root / "assets/js/common.js", "assets/js/common.js", probs)
    app_js = read_text(root / "assets/js/app.js", "assets/js/app.js", probs)
    shell = read_text(root / "index.html", "index.html", probs)
    if shell is not None:
        for slot in SHELL_SLOTS:
            n = len(marker_re(slot).findall(shell))
            if n != 1:
                probs.error("index.html", "자리표시자 <!-- {} --> 가 {}개 있습니다 (1개 필요)".format(slot, n))

    templates, scripts, all_ids, all_hrefs, rows = [], [], {}, [], []
    data_chapters, data_appendices = [], []

    listed = {c["id"] + ".html" for c in meta["chapters"]}
    chapter_dir = root / "chapters"
    if chapter_dir.is_dir():
        for extra in sorted(p.name for p in chapter_dir.glob("*.html")):
            if extra not in listed:
                probs.warn("chapters/" + extra, "chapters.json 에 없는 파일이라 빌드에 포함되지 않습니다")

    for c in meta["chapters"]:
        cid = c["id"]
        rel = "chapters/{}.html".format(cid)
        text = read_text(root / rel, rel, probs)
        if text is None:
            continue
        blocks = {}
        for name in CHAPTER_MARKERS:
            r = extract_block(text, name, rel, probs)
            if r is not None:
                blocks[name] = r
        if len(blocks) != len(CHAPTER_MARKERS):
            continue
        if not (blocks["CHAPTER_CSS"][1] < blocks["CHAPTER_CONTENT"][1] < blocks["CHAPTER_JS"][1]):
            probs.error(rel, "마커 순서는 CSS → CONTENT → JS 여야 합니다")
            continue
        css = extract_styles(blocks["CHAPTER_CSS"][0], rel, probs)
        check_css(css, cid, rel, probs)
        content = blocks["CHAPTER_CONTENT"][0]
        ids, sections, hrefs = check_fragment(content, cid + "-", "chapter", rel, probs, "chapter-" + cid,
                                              "data-chapter", line_of(text, blocks["CHAPTER_CONTENT"][1]))
        js = extract_scripts(blocks["CHAPTER_JS"][0], cid, rel, probs)
        for v, line in ids:
            all_ids.setdefault(v, []).append("{}:{}".format(rel, line))
        all_hrefs += [(rel, h) for h in hrefs]
        if css.strip():
            styles.append((cid, css))
        templates.append('<template id="tpl-{}">{}</template>'.format(cid, content.strip()))
        scripts.append("<!-- {} -->\n{}".format(cid, js))
        todo = len(re.findall(r'class="[^"]*\btodo\b', content))
        d = {k: c[k] for k in ("id", "number", "part", "title", "title_ko", "owner")}
        d.update(kind="chapter", scope=c.get("scope", []), sections=sections)
        data_chapters.append(d)
        rows.append((cid, c["owner"], len(sections), todo))
        if release and todo:
            probs.error(rel, '[release] 작성 예정 표시(class="todo") {}개가 남아 있습니다'.format(todo))

    for a in meta["appendices"]:
        aid, rel = a["id"], a["file"]
        text = read_text(root / rel, rel, probs)
        if text is None:
            continue
        r = extract_block(text, "APPENDIX_CONTENT", rel, probs)
        if r is None:
            continue
        content = r[0]
        if re.search(r"<script\b", text, re.I) and re.search(r"<script\b", content, re.I):
            probs.error(rel, "부록 본문에는 <script> 를 넣을 수 없습니다")
        ids, sections, hrefs = check_fragment(content, aid + "-", "appendix", rel, probs, "appendix-" + aid,
                                              "data-appendix", line_of(text, r[1]))
        for v, line in ids:
            all_ids.setdefault(v, []).append("{}:{}".format(rel, line))
        all_hrefs += [(rel, h) for h in hrefs]
        templates.append('<template id="tpl-{}">{}</template>'.format(aid, content.strip()))
        todo = len(re.findall(r'class="[^"]*\btodo\b', content))
        d = {k: a[k] for k in ("id", "number", "title")}
        d.update(kind="appendix", sections=sections)
        data_appendices.append(d)
        rows.append((aid, "-", len(sections), todo))
        if release and todo:
            probs.error(rel, '[release] 작성 예정 표시(class="todo") {}개가 남아 있습니다'.format(todo))

    people = load_people(root, probs)
    members = []
    for m in meta["members"]:
        p = people.get(m["slot"], {})
        members.append(dict(slot=m["slot"], **p))
        if release and not p.get("name"):
            probs.error(PEOPLE_FILE, "[release] {} 의 이름·학번이 없습니다 (member/{} 줄 필요)".format(m["slot"], m["slot"].split()[-1]))

    # 전체 ID 중복 / 목차 링크 검사
    for v, where in sorted(all_ids.items()):
        if len(where) > 1:
            probs.error(", ".join(where), 'id="{}" 가 여러 파일/위치에 중복됩니다'.format(v))
    routes = {"home"} | {c["id"] for c in meta["chapters"]} | {a["id"] for a in meta["appendices"]}
    for rel, (h, line) in all_hrefs:
        if h.startswith("#"):
            target = h[1:]
            if target not in routes and target not in all_ids:
                probs.error(rel, '{}행: 링크 href="{}" 가 가리키는 장/부록/id 가 없습니다'.format(line, h))

    if probs.errors or shell is None or None in (common_js, app_js, styles[0][1]):
        return None, probs, rows

    style_text = "\n".join("/* ===== {} ===== */\n{}".format(name, css.strip()) for name, css in styles)
    data = {k: meta[k] for k in ("title", "subtitle", "parts")}
    data["affiliation"] = meta.get("affiliation", "")
    data["repository"] = meta.get("repository", "")
    data["members"] = members
    data["chapters"], data["appendices"] = data_chapters, data_appendices
    data_json = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    script_text = "\n".join([
        "<script>\n/* ===== common.js ===== */\n{}\n</script>".format(common_js.strip()),
        "\n".join(scripts),
        "<script>\n/* ===== app.js ===== */\n{}\n</script>".format(app_js.strip()),
    ])
    out = re.sub(r"<!--\s*SHELL_NOTE.*?-->\n?", "", shell, count=1, flags=re.S)
    out = marker_re("BUILD:STYLE").sub(lambda m: style_text, out, 1)
    out = marker_re("BUILD:TEMPLATES").sub(lambda m: "\n".join(templates), out, 1)
    out = marker_re("BUILD:DATA").sub(lambda m: '<script type="application/json" id="tb-data">\n{}\n</script>'.format(data_json), out, 1)
    out = marker_re("BUILD:SCRIPTS").sub(lambda m: script_text, out, 1)
    out = out.replace('<div class="note">이 파일은 빌드 입력용입니다. 프로젝트 폴더에서 <code>python build.py</code> 를 실행한 뒤 <code>dist/textbook.html</code> 을 여세요.</div>', "")

    # 최종 산출물 자기 검사: 외부/로컬 CSS·JS 의존성이 남으면 안 됨
    for rx, msg in ((r"<link\b[^>]*rel=[\"']?stylesheet", "외부 스타일시트 <link>"),
                    (r"<script\b[^>]*\bsrc\s*=", "<script src>"),
                    (r"\.\./assets/", "../assets 상대경로"),
                    (r"<!--\s*BUILD:", "채워지지 않은 BUILD 자리표시자")):
        if re.search(rx, out, re.I):
            probs.error("dist/textbook.html", "결과물에 {} 가 남아 있습니다".format(msg))
    if probs.errors:
        return None, probs, rows
    return out, probs, rows


def write_atomic(path, text):
    """임시 파일에 쓴 뒤 교체: 실패해도 기존 정상 빌드 파일이 손상되지 않는다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".textbook-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, str(path))
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="통계적 위험 관리 보조교재 단일 HTML 빌드")
    ap.add_argument("--release", action="store_true", help="제출용 검사 (작성 예정/미입력 항목이 있으면 실패)")
    ap.add_argument("--check", action="store_true", help="검사만 하고 파일을 쓰지 않음")
    ap.add_argument("--root", default=str(ROOT_DEFAULT), help=argparse.SUPPRESS)
    ap.add_argument("--out", default=None, help="출력 경로 (기본: dist/textbook.html)")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    out_path = Path(args.out).resolve() if args.out else root / "dist" / "textbook.html"

    html, probs, rows = build(root, release=args.release)

    if rows:
        print("{:<12} {:<8} {:>6}  {:>6}".format("항목", "담당", "하위목차", "작성예정"))
        for rid, owner, nsec, todo in rows:
            print("{:<12} {:<8} {:>6}  {:>6}".format(rid, owner, nsec, todo))
    if (root / PEOPLE_FILE).is_file():
        print("팀원 정보: {} 반영 (Git 제외 로컬 파일)".format(PEOPLE_FILE))
    for w in probs.warnings:
        print("[경고] " + w)
    if probs.errors:
        print("\n빌드 실패: 오류 {}건 (기존 결과물은 변경하지 않았습니다)".format(len(probs.errors)), file=sys.stderr)
        for e in probs.errors:
            print("[오류] " + e, file=sys.stderr)
        return 1
    if args.check:
        print("\n검사 통과 (파일은 쓰지 않음)")
        return 0
    write_atomic(out_path, html)
    print("\n빌드 성공{}: {} ({:,} bytes)".format(" [release]" if args.release else "", out_path, len(html.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
