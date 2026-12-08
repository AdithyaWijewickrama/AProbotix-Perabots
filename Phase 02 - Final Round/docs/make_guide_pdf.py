"""Markdown guide -> styled HTML -> PDF via Edge headless (Windows). Usage: python make_guide_pdf.py GUIDE.md GUIDE.pdf"""
import pathlib, re, subprocess, sys, tempfile
import markdown

src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
text = src.read_text(encoding="utf-8")
subtitle = ""
m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
if m:
    fm = m.group(1)
    s = re.search(r'^subtitle:\s*"?(.*?)"?\s*$', fm, re.M)
    subtitle = s.group(1) if s else ""
    text = text[m.end():]
LIST = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+")
def pandocish(src_text):
    """Blank line before a list that follows a paragraph; nested list indents -> 4 spaces per level."""
    out, stack, in_code, prev = [], [], False, ""
    for line in src_text.split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if in_code:
            out.append(line); prev = line; continue
        m = LIST.match(line)
        if m:
            ind = len(m.group(1))
            while stack and stack[-1] > ind:
                stack.pop()
            if not stack or stack[-1] < ind:
                stack.append(ind)
            depth = len(stack) - 1
            if prev.strip() and not LIST.match(prev) and not prev.startswith(" ") and depth == 0:
                out.append("")
            line = " " * (4 * depth) + line.lstrip()
        elif line.strip() == "" or not line.startswith(" "):
            if not line.startswith(" ") and line.strip():
                stack = []
        else:  # continuation line inside a list item
            ind = len(line) - len(line.lstrip())
            depth = sum(1 for s in stack if s < ind)
            line = " " * (4 * depth) + line.lstrip()
        out.append(line); prev = line
    return "\n".join(out)
text = pandocish(text)
body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "attr_list"])
if subtitle:
    body = re.sub(r"(</h1>)", r'\1<p class="subtitle">' + subtitle + "</p>", body, count=1)
css = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.4; color: #111; }
h1 { font-size: 20pt; margin: 0 0 2pt; } .subtitle { color: #555; margin: 0 0 12pt; }
h2 { font-size: 14pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; margin-top: 16pt; page-break-after: avoid; }
h3 { font-size: 12pt; margin-top: 12pt; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 9.5pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #eee; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #f3f3f3; padding: 0 2px; }
pre { background: #f3f3f3; padding: 6pt; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; }
img { max-width: 100%; }
"""
html = f'<!DOCTYPE html><html><head><meta charset="utf-8"><base href="{src.parent.as_uri()}/"><style>{css}</style></head><body>{body}</body></html>'
tmp = pathlib.Path(tempfile.gettempdir()) / (src.stem + ".html")
tmp.write_text(html, encoding="utf-8")
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={out}", tmp.as_uri()], check=True, timeout=120)
print("wrote", out, out.stat().st_size)
