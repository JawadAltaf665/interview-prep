"""Parse the 10 interview-prep markdown files into a single self-contained HTML app.

Outputs:
  index.html                   full standalone document (GitHub Pages entry point / offline copy)
  _build/app-artifact.html     body-only version for publishing as a Claude Artifact
"""
import json
import pathlib
import re
import sys

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHELL = pathlib.Path(__file__).resolve().parent / "shell.html"

TOPIC = {
    "01": "OOP (C#)",
    "02": "C# Language",
    "03": "ASP.NET Core",
    "04": "EF Core",
    "05": "SQL",
    "06": "Architecture",
    "07": "Security",
    "08": "Angular",
    "09": "React",
    "10": "Tools & HR",
}

Q_RE = re.compile(r"^### Q(\d+)\.\s+(.+?)\s*$", re.M)
XLINK_RE = re.compile(r"\[([^\]]+)\]\(\d\d-[^)]+\)")      # cross-file md links -> plain text
TAG_RE = re.compile(r"<[^>]+>")

md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])


def clean_body(raw: str) -> str:
    """Cut a question body at the first horizontal rule (the separator between questions)."""
    lines = []
    for line in raw.splitlines():
        if line.strip() == "---":
            break
        lines.append(line)
    return XLINK_RE.sub(r"\1", "\n".join(lines).strip())


def plain(html: str) -> str:
    txt = TAG_RE.sub(" ", html)
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&"), ("&quot;", '"')):
        txt = txt.replace(a, b)
    return re.sub(r"\s+", " ", txt).lower()


def wrap_tables(html: str) -> str:
    return html.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")


def main() -> int:
    items = []
    for path in sorted(ROOT.glob("[0-9][0-9]-*.md")):
        prefix = path.name[:2]
        if prefix not in TOPIC:
            continue
        text = path.read_text(encoding="utf-8")
        hits = list(Q_RE.finditer(text))
        for i, m in enumerate(hits):
            end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
            body = clean_body(text[m.end():end])
            md.reset()
            answer = wrap_tables(md.convert(body))
            question = m.group(2).strip()
            items.append({
                "n": int(m.group(1)),
                "t": TOPIC[prefix],
                "q": question,
                "a": answer,
                "s": plain(question + " " + answer),
            })

    items.sort(key=lambda x: x["n"])
    numbers = [x["n"] for x in items]
    assert len(numbers) == len(set(numbers)), "duplicate question numbers"
    assert numbers == list(range(1, len(numbers) + 1)), "gap in question numbers"

    data = json.dumps(items, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    shell = SHELL.read_text(encoding="utf-8").replace("__DATA__", data)

    (SHELL.parent / "app-artifact.html").write_text(shell, encoding="utf-8")

    standalone = (
        '<!doctype html>\n<html lang="en">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
        '<meta name="apple-mobile-web-app-capable" content="yes">\n'
        '<meta name="mobile-web-app-capable" content="yes">\n'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
        '<meta name="apple-mobile-web-app-title" content="Interview Drill">\n'
        '<meta name="theme-color" content="#0f1216">\n'
        '<meta name="color-scheme" content="light dark">\n'
        '<link rel="icon" href="data:image/svg+xml,'
        "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E"
        "%3Ctext y='.9em' font-size='90'%3E%F0%9F%8E%AF%3C/text%3E%3C/svg%3E\">\n"
        "</head>\n<body>\n" + shell + "\n</body>\n</html>\n"
    )
    out = ROOT / "index.html"
    out.write_text(standalone, encoding="utf-8")

    print(f"{len(items)} questions -> {out} ({out.stat().st_size/1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
