#!/usr/bin/env python3
"""Build a single-column Word CV from Markdown, with the standard library only.

Usage:
  python build_cv.py CV.md CV.docx [--pdf] [--paper a4|letter] [--size 10] [--margin 1.8]

Markdown format (see assets/cv-template.md):
  # Name
  contact line and summary as plain paragraphs
  ## Section heading
  ### Employer, City | Jan 2022 to Present     (text after | goes to the right)
  *Job title*
  - **Label:** bullet text

--pdf also writes a PDF with LibreOffice, or with Microsoft Word on Windows.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
PAPER = {"a4": (11906, 16838), "letter": (12240, 15840)}

CONTENT_TYPES = HEAD + (
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
    '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
    '</Types>')
RELS = HEAD + (
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '</Relationships>')
DOC_RELS = HEAD + (
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
    '</Relationships>')
NUMBERING = HEAD + (
    f'<w:numbering {NS}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
    '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="&#8226;"/>'
    '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="284" w:hanging="227"/></w:pPr></w:lvl>'
    '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')


def styles(font, size, roomy=False):
    s = int(size * 2)

    def style(sid, name, ppr, rpr, base=True):
        return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>'
                + ('<w:basedOn w:val="Normal"/>' if base else "")
                + f'<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')

    def sz(n):
        return f'<w:sz w:val="{n}"/><w:szCs w:val="{n}"/>'

    xml = HEAD + (
        f'<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
        f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:eastAsia="Microsoft YaHei"/>{sz(s)}'
        '</w:rPr></w:rPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
        '<w:pPr><w:spacing w:before="0" w:after="40" w:line="252" w:lineRule="auto"/></w:pPr></w:style>'
        + style("Title", "Title", '<w:spacing w:after="20"/>', f"<w:b/>{sz(s + 14)}")
        + style("Heading1", "heading 1",
                '<w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="808080"/></w:pBdr>'
                '<w:spacing w:before="140" w:after="60"/><w:outlineLvl w:val="0"/>', f"<w:b/>{sz(s + 3)}")
        + style("Heading2", "heading 2",
                '<w:keepNext/><w:spacing w:before="80" w:after="0"/><w:outlineLvl w:val="1"/>', f"<w:b/>{sz(s + 1)}")
        + style("ListBullet", "List Bullet",
                '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="30"/>', "")
        + "</w:styles>")

    if roomy:
        xml = (xml.replace('w:after="40" w:line="252"', 'w:after="120" w:line="288"')
               .replace('w:before="140" w:after="60"', 'w:before="240" w:after="120"')
               .replace('w:after="30"', 'w:after="110"'))
    return xml


def runs(text):
    out = []
    for part in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*\*)", text):
        if not part:
            continue
        pr = ""
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            part, pr = part[2:-2], "<w:rPr><w:b/></w:rPr>"
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, pr = part[1:-1], "<w:rPr><w:i/></w:rPr>"
        out.append(f'<w:r>{pr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def paragraph(text, style=None, tab=None, keep=False):
    ppr = f'<w:pStyle w:val="{style}"/>' if style else ""
    ppr += "<w:keepNext/>" if keep else ""
    body = runs(text)
    if tab is not None and "|" in text:
        left, right = (t.strip() for t in text.rsplit("|", 1))
        ppr += f'<w:tabs><w:tab w:val="right" w:pos="{tab}"/></w:tabs>'
        body = runs(left) + "<w:r><w:tab/></w:r>" + runs(right)
    return f"<w:p><w:pPr>{ppr}</w:pPr>{body}</w:p>"


def convert(md, width):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    if md.startswith("---"):
        md = md.split("---", 2)[-1]
    out = []
    for raw in md.splitlines():
        line = raw.strip()
        if not line:
            continue
        if re.match(r"(\||```|!\[|####)", line):
            raise ValueError(f"This line uses Markdown that the CV format does not support: {line[:60]}")
        if line.startswith("### "):
            out.append(paragraph(line[4:], "Heading2", tab=width))
        elif line.startswith("## "):
            out.append(paragraph(line[3:], "Heading1"))
        elif line.startswith("# "):
            out.append(paragraph(line[2:], "Title"))
        elif re.match(r"[-*] ", line):
            out.append(paragraph(line[2:].strip(), "ListBullet"))
        else:
            title = re.fullmatch(r"\*[^*]+\*(\s*\|.*)?", line) is not None
            out.append(paragraph(line, tab=width if title else None, keep=title))
    if not out:
        raise ValueError("The Markdown file has no content.")
    return "".join(out)


def export_pdf(docx, pdf):
    """Return the name of the program that wrote the PDF, or None."""
    office = shutil.which("soffice") or shutil.which("libreoffice")
    for guess in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                  "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        office = office or (guess if os.path.exists(guess) else None)
    if office:
        subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir", str(pdf.parent), str(docx)],
                       capture_output=True, timeout=180)
        if pdf.exists():
            return "LibreOffice"
    if os.name == "nt":
        script = ("$ErrorActionPreference='Stop'; $w=New-Object -ComObject Word.Application; $w.Visible=$false; "
                  "try { $d=$w.Documents.Open($env:CV_DOCX,$false,$true); $d.SaveAs2($env:CV_PDF,17); $d.Close($false) } "
                  "finally { $w.Quit() }")
        subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, timeout=180,
                       env={**os.environ, "CV_DOCX": str(docx), "CV_PDF": str(pdf)})
        if pdf.exists():
            return "Microsoft Word"
    return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Build a Word CV from Markdown.")
    ap.add_argument("markdown")
    ap.add_argument("docx")
    ap.add_argument("--pdf", action="store_true", help="also write a PDF next to the .docx")
    ap.add_argument("--paper", choices=PAPER, default="a4")
    ap.add_argument("--font", default="Calibri")
    ap.add_argument("--size", type=float, help="Body points. Defaults to 11.5 for short CVs and 10 otherwise.")
    ap.add_argument("--margin", type=float, default=1.8, help="margin in cm (default 1.8)")
    ap.add_argument("--force", action="store_true", help="replace existing output files")
    a = ap.parse_args()
    docx = Path(a.docx).resolve()
    pdf = docx.with_suffix(".pdf")
    for target in [docx] + ([pdf] if a.pdf else []):
        if target.exists() and not a.force:
            print(f"{target} exists. Use a new name, or add --force to replace it.", file=sys.stderr)
            return 2
    w, h = PAPER[a.paper]
    m = int(a.margin * 567)
    try:
        source = Path(a.markdown).read_text(encoding="utf-8-sig")
        body = convert(source, w - 2 * m)
        # Estimate wrapped lines. Explicit sizing keeps the compact spacing.
        lines = sum((len(line) + 74) // 75 for line in source.splitlines() if line.strip())
        roomy = a.size is None and lines <= 22 and a.margin <= 2.2
        if a.size is None:
            a.size = 11.5 if roomy else 10
    except (OSError, ValueError) as e:
        print(f"CV was not built: {e}", file=sys.stderr)
        return 2
    document = HEAD + (f'<w:document {NS}><w:body>{body}<w:sectPr><w:pgSz w:w="{w}" w:h="{h}"/>'
                       f'<w:pgMar w:top="{m}" w:right="{m}" w:bottom="{m}" w:left="{m}" '
                       'w:header="400" w:footer="400" w:gutter="0"/></w:sectPr></w:body></w:document>')
    docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", document)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
        z.writestr("word/styles.xml", styles(escape(a.font), a.size, roomy))
        z.writestr("word/numbering.xml", NUMBERING)
    print(f"Wrote {docx}")
    if a.pdf:
        if pdf.exists():
            pdf.unlink()
        tool = export_pdf(docx, pdf)
        if not tool:
            print("The PDF was not written. Open the .docx and save it as PDF.", file=sys.stderr)
            return 3
        print(f"Wrote {pdf} with {tool}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
