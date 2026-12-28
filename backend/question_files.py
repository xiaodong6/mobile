import re
from io import BytesIO

from docx import Document
from pydantic import ValidationError
from pypdf import PdfReader

from .schemas import QuestionInput

LABELS = {"单选": "single", "多选": "multiple", "简答": "text"}
TITLES = {kind: name for name, kind in LABELS.items()}
QUESTION = re.compile(r"^\s*(?:\d+[.、．)）]\s*)?[【\[]\s*(单选|多选|简答)\s*[】\]]\s*(.*)$")
OPTION = re.compile(r"^\s*[A-Z][.．、)）]\s*(.*)$")


def extract_text(filename: str, content: bytes) -> str:
    if filename.lower().endswith(".docx"):
        return "\n".join(paragraph.text for paragraph in Document(BytesIO(content)).paragraphs)
    pdf = PdfReader(BytesIO(content))
    if pdf.is_encrypted:
        raise ValueError("请上传可直接打开的 PDF")
    if len(pdf.pages) > 100:
        raise ValueError("PDF 最多支持 100 页")
    return "\n".join(page.extract_text() or "" for page in pdf.pages)


def parse_questions(text: str) -> list[dict]:
    items = []
    current = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if match := QUESTION.match(line):
            current = {"kind": LABELS[match[1]], "prompt": match[2], "options": []}
            items.append(current)
        elif current is not None:
            if match := OPTION.match(line):
                current["options"].append(match[1])
            elif current["options"]:
                current["options"][-1] += " " + line
            else:
                current["prompt"] = f"{current['prompt']} {line}".strip()
    for item in items:
        try:
            QuestionInput.model_validate(item)
        except ValidationError as exc:
            item["issues"] = [error["msg"].removeprefix("Value error, ") for error in exc.errors()]
        else:
            item["issues"] = []
    return items


def make_word(questions, title="问卷题库") -> bytes:
    document = Document()
    document.add_heading(title, level=1)
    for question in questions:
        document.add_paragraph(f"【{TITLES[question.kind]}】{question.prompt}")
        for index, option in enumerate(question.options):
            document.add_paragraph(f"{chr(65 + index)}. {option}")
        document.add_paragraph()
    output = BytesIO()
    document.save(output)
    return output.getvalue()
