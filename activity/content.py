"""Read the IRB alternative-activity HTML without modifying it."""

from activity.calculus import attach

from html.parser import HTMLParser
from pathlib import Path


SOURCE_HTML = Path(__file__).resolve().parent / "source.html"

INSTRUCTION_KEYS = {"A1": "2", "A2": "2", "A3": "2", "A4": "3"}


class _SourceParser(HTMLParser):
    def __init__(self):
        super(_SourceParser, self).__init__(convert_charrefs=True)
        self.sections = []
        self.section = None
        self.question = None
        self.mode = None
        self.buf = []
        self.opt_value = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if tag == "section" and "page" in classes:
            self.section = {"title": "", "intro": [], "essay": [], "questions": []}
            self.sections.append(self.section)
            self.question = None
            self.mode = None
            return
        if self.section is None or tag == "script":
            return
        if tag == "h2":
            self.mode = "h2"
            self.buf = []
        elif tag == "div" and "essay" in classes:
            self.mode = "essay"
        elif tag == "p" and self.mode == "essay":
            self.mode = "essay-p"
            self.buf = []
        elif tag == "p" and self.question is None and self.mode != "essay":
            self.mode = "intro-p"
            self.buf = []
        elif tag == "div" and "q" in classes:
            self.question = {
                "id": "",
                "stem": "",
                "kind": "radio",
                "options": [],
                "left": "",
                "right": "",
                "min": None,
                "max": None,
            }
            self.section["questions"].append(self.question)
            self.mode = "q"
        elif tag == "div" and "qstem" in classes:
            self.mode = "stem"
            self.buf = []
        elif tag == "span" and "qid" in classes and self.mode == "stem":
            self.mode = "qid"
            self.buf = []
        elif tag == "label" and "opt" in classes:
            self.mode = "opt"
            self.buf = []
            self.opt_value = None
        elif tag == "input" and self.question is not None:
            if attrs.get("type") == "checkbox":
                self.question["kind"] = "check"
            elif attrs.get("type") == "number":
                self.question["kind"] = "age"
                self.question["min"] = int(attrs.get("min", "18"))
                self.question["max"] = int(attrs.get("max", "99"))
            if self.mode == "opt":
                self.opt_value = attrs.get("value", "")
        elif tag == "div" and "scale" in classes and self.question is not None:
            self.question["kind"] = "scale"
            self.mode = "scale"
        elif tag == "span" and "lab" in classes and self.question is not None:
            self.mode = "lab"
            self.buf = []

    def handle_endtag(self, tag):
        text = "".join(self.buf).strip()
        if self.mode == "h2" and tag == "h2" and self.section is not None:
            self.section["title"] = " ".join(text.split())
            self.mode = None
        elif self.mode == "qid" and tag == "span" and self.question is not None:
            self.question["id"] = text
            self.mode = "stem"
            self.buf = []
        elif self.mode == "stem" and tag == "div" and self.question is not None:
            self.question["stem"] = " ".join(text.split())
            self.mode = "q"
        elif self.mode == "opt" and tag == "label" and self.question is not None:
            self.question["options"].append({"value": self.opt_value or "", "label": " ".join(text.split())})
            self.mode = "q"
        elif self.mode == "lab" and tag == "span" and self.question is not None:
            if not self.question["left"]:
                self.question["left"] = " ".join(text.split())
            else:
                self.question["right"] = " ".join(text.split())
            self.mode = "scale"
        elif self.mode == "essay-p" and tag == "p" and self.section is not None:
            if text:
                self.section["essay"].append(" ".join(text.split()))
            self.mode = "essay"
        elif self.mode == "intro-p" and tag == "p" and self.section is not None:
            if text and not text.startswith("Thank you for completing"):
                self.section["intro"].append(" ".join(text.split()))
            self.mode = None

    def handle_data(self, data):
        if self.mode in {"h2", "qid", "stem", "opt", "lab", "essay-p", "intro-p"}:
            self.buf.append(data)


def source_sections():
    if not SOURCE_HTML.is_file():
        raise IOError("Alternative activity source HTML was not found: %s" % SOURCE_HTML)
    parser = _SourceParser()
    parser.feed(SOURCE_HTML.read_text(encoding="utf-8"))
    return parser.sections


def activity_pages():
    pages = []
    for section in source_sections():
        questions = [item for item in section["questions"] if item["id"]]
        if not questions:
            continue
        if section["title"] == "How you play":
            chunks = [questions[:8], questions[8:]]
        else:
            chunks = [questions]
        for index, chunk in enumerate(chunks, start=1):
            title = section["title"]
            if len(chunks) > 1:
                title = "%s, part %d of %d" % (section["title"], index, len(chunks))
            pages.append({
                "key": "page-%02d" % (len(pages) + 1),
                "title": title,
                "intro": section["intro"] if index == 1 else [],
                "essay": section["essay"] if index == 1 else [],
                "questions": chunk,
            })
    return _insert_attention(attach(pages))


def _attention(item_id, stem, labels, correct):
    return {
        "id": item_id,
        "kind": "radio",
        "stem": stem,
        "options": [{"value": str(index), "label": label} for index, label in enumerate(labels, start=1)],
        "correct": str(correct),
    }


def _insert_attention(pages):
    """Extra reading checks. Any option continues; the instructed option is recorded."""
    items = {
        "C1": (4, _attention("AT1", "To show that you are reading, please select Notebook.", ["Pencil", "Notebook", "Chalk"], 2)),
        "C9": (3, _attention("AT2", "To show that you are reading, please select Pause.", ["Start", "Save", "Pause"], 3)),
        "R1": (4, _attention("AT3", "To show that you are reading, please select Blue.", ["Red", "Blue", "Green"], 2)),
        "H1": (4, _attention("AT4", "To show that you are reading, please select Circle.", ["Square", "Triangle", "Circle"], 3)),
        "W1": (4, _attention("AT5", "To show that you are reading, please select Seven.", ["Five", "Six", "Seven", "Eight"], 3)),
        "RC1": (4, _attention("AT6", "To show that you are reading, please select Derivative.", ["Integral", "Derivative", "Limit"], 2)),
        "HC1": (4, _attention("AT7", "To show that you are reading, please select Zero.", ["One", "Zero", "Two"], 2)),
        "WC1": (4, _attention("AT8", "To show that you are reading, please select Pages.", ["Hours", "Pages", "Points"], 2)),
        "S1": (6, _attention("AT9", "To show that you are reading, please select Left.", ["Left", "Right", "Middle"], 1)),
        "D1": (4, _attention("AT10", "To show that you are reading, please select April.", ["March", "April", "May"], 2)),
    }
    for page in pages:
        ids = [question["id"] for question in page["questions"]]
        for marker, (index, question) in items.items():
            if marker in ids:
                page["questions"].insert(min(index, len(page["questions"])), question)
                INSTRUCTION_KEYS[question["id"]] = question["correct"]
    return pages


def question_count():
    return sum(len(page["questions"]) for page in activity_pages())
