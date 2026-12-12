"""Converts the final report (Markdown) to a print-ready HTML page.

    python3 tools/md2html.py final/Bopardikar_Final_Report.md final/Bopardikar_Final_Report.html

Handles the subset of Markdown the report uses: headings, paragraphs, bullet and numbered
lists (two levels), tables, fenced code, images, bold, italic, inline code and links.
"""
import html
import re
import sys

CSS = """
@page { size: letter; margin: 0.8in 0.75in; }
body { font-family: "Charter", "Georgia", serif; font-size: 10.5pt; line-height: 1.38; color: #1a1a1a; }
h1 { font-size: 18pt; margin: 0 0 6pt; line-height: 1.2; }
h2 { font-size: 13.5pt; margin: 16pt 0 5pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; break-after: avoid; }
h2, h3 { page-break-after: avoid; page-break-inside: avoid; }
table, pre, img, .keep { page-break-inside: avoid; }
p { margin: 4pt 0 6pt; }
ul, ol { margin: 3pt 0 6pt; padding-left: 18pt; }
li { margin: 1.5pt 0; }
table { border-collapse: collapse; margin: 6pt 0 9pt; font-size: 9pt; width: 100%; break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #eef1f5; }
code { font-family: "Menlo", monospace; font-size: 8.5pt; background: #f3f3f3; padding: 0 2px; }
pre { background: #f5f5f5; border: 1px solid #ddd; padding: 6pt 8pt; font-size: 8.5pt; line-height: 1.3; break-inside: avoid; white-space: pre-wrap; }
pre code { background: none; padding: 0; }
img { max-width: 92%; display: block; margin: 8pt auto 2pt; break-inside: avoid; }
p.caption { font-size: 9pt; color: #444; margin-top: 0; }
a { color: #1f5fbf; text-decoration: none; word-break: break-all; }
"""


def inline(t):
    t = html.escape(t, quote=False)
    codes = []
    t = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes)-1}\x00", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"(?<![\"'>=])(https?://[^\s<)]+[^\s<).,;])", r'<a href="\1">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", t)
    return t


def convert(md):
    lines = md.split("\n")
    out, i = [], 0
    para = []

    def flush():
        if para:
            text = " ".join(para)
            cls = ' class="caption"' if text.startswith("*Figure") else ""
            out.append(f"<p{cls}>{inline(text)}</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush()
            j = i + 1
            while not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"(#{1,3}) (.*)", ln)
        if m:
            flush()
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
            i += 1
            continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", ln)
        if m:
            flush()
            out.append(f'<img src="{m.group(2)}" alt="{html.escape(m.group(1))}">')
            i += 1
            continue
        if ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            t = "<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
            for r in body:
                t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</table>")
            continue
        m = re.match(r"( *)([-*]|\d+\.) (.*)", ln)
        if m:
            flush()
            # collect a list block (two levels)
            items = []
            while i < len(lines):
                m = re.match(r"( *)([-*]|\d+\.) (.*)", lines[i])
                if m:
                    items.append([len(m.group(1)), m.group(2)[-1] == ".", m.group(3)])
                elif lines[i].startswith("  ") and lines[i].strip() and items:
                    items[-1][2] += " " + lines[i].strip()
                else:
                    break
                i += 1
            base = items[0][0]
            tag = "ol" if items[0][1] else "ul"
            s, open_sub = f"<{tag}>", None
            for k, (ind, num, text) in enumerate(items):
                if ind > base:
                    if not open_sub:
                        open_sub = "ol" if num else "ul"
                        s += f"<{open_sub}>"
                    s += f"<li>{inline(text)}</li>"
                else:
                    if open_sub:
                        s += f"</{open_sub}></li>"
                        open_sub = None
                    elif k:
                        s += "</li>"
                    s += f"<li>{inline(text)}"
            s += (f"</{open_sub}></li>" if open_sub else "</li>") + f"</{tag}>"
            out.append(s)
            continue
        if not ln.strip():
            flush()
        elif re.match(r"\[\d+\] ", ln):           # each reference is its own paragraph
            flush()
            para.append(ln.strip())
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    # keep every heading on the same page as the block after it
    joined = []
    k = 0
    while k < len(out):
        if out[k].startswith(("<h2", "<h3")) and k + 1 < len(out):
            joined.append(f'<div class="keep">{out[k]}{out[k + 1]}</div>')
            k += 2
        else:
            joined.append(out[k])
            k += 1
    return "\n".join(joined)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    body = convert(open(src, encoding="utf-8").read())
    title = "Bopardikar: Final Report"
    open(dst, "w", encoding="utf-8").write(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{title}</title>'
        f"<style>{CSS}</style></head><body>{body}</body></html>")
