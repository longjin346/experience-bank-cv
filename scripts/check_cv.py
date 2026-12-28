#!/usr/bin/env python3
"""Check a tailored CV against the Experience Bank and the job keywords.

Usage:
  python check_cv.py CV.docx --bank "Experience Bank.md" --keywords keywords.txt
  python check_cv.py CV.pdf  --bank "Experience Bank.md" --keywords keywords.txt --max-pages 1

Reads .docx, .md and .txt with the standard library. A .pdf needs the pypdf
package or the pdftotext command.

Exit code: 0 = no FAIL, 1 = at least one FAIL, 2 = the check could not run.

What this script cannot do: it does not reproduce any employer's applicant
tracking system, and it does not know whether a claim is true. It finds a
number in the bank, but it cannot tell whether the number sits next to the
right claim. A person must still read the CV.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
CJK = re.compile(r"[\u3400-\u9fff]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w.])\+?\(?\d[\d\s().-]{6,}\d(?!\w)")
YEAR_RANGE = re.compile(r"\(?(?:19|20)\d\d\D{1,3}(?:19|20)\d\d\)?")
URL = re.compile(r"(?:https?://|www\.|linkedin\.com|github\.com)\S+(?:(?<=[-/])\s*\n\s*\S+| ?-[\w-]+)*", re.I)
MULT = {"k": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9,
        "billion": 1e9, "thousand": 1e3, "万": 1e4, "亿": 1e8}
NUMBER = re.compile(
    r"(?<![A-Za-z0-9.,])[£$€¥]?(\d[\d,]*(?:\.\d+)?)"
    r"(?:\s?(million|billion|thousand|万|亿)|(mn|bn|k|m|b)(?![A-Za-z]))?%?"
    r"(?![0-9])(?![A-Za-z]*\d)", re.I)
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
         r"aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
SECTIONS = {
    "experience": r"(?:work|professional|relevant|career)?\s*(?:experience|employment|"
                  r"employment history|work history)|工作经历|工作经验|职业经历",
    "education": r"education(?: and .*)?|academic background|教育背景|教育经历|学历",
}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, check, message):
        self.items.append({"level": level, "check": check, "message": message})


def phones(text):
    """Return phone numbers. A year range such as 2018 - 2021 is not one."""
    return [m.group(0) for m in PHONE.finditer(text)
            if 8 <= len(re.sub(r"\D", "", m.group(0))) <= 15 and not YEAR_RANGE.fullmatch(m.group(0).strip())]


# ---------- reading files ----------

def read_docx(path, rep):
    """Return the body text and report layouts that parsers often misread."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        root = ET.fromstring(z.read("word/document.xml"))
        extra = ""
        for name in names:
            if re.match(r"word/(header|footer)\d*\.xml$", name):
                part = ET.fromstring(z.read(name))
                extra += " ".join(t.text or "" for t in part.iter(W + "t"))
    lines = []
    for p in root.iter(W + "p"):
        out = []
        for el in p.iter():
            if el.tag == W + "t":
                out.append(el.text or "")
            elif el.tag == W + "tab" and "val" not in "".join(el.attrib):
                out.append("\t")
            elif el.tag == W + "br":
                out.append("\n")
        lines.append("".join(out))
    if root.find(".//" + W + "tbl") is not None:
        rep.add("WARN", "layout", "The file uses a table. Some parsers read table cells out of order.")
    if root.find(".//" + W + "txbxContent") is not None:
        rep.add("FAIL", "layout", "The file has a text box. Many parsers skip text boxes.")
    if root.find(".//" + W + "drawing") is not None or root.find(".//" + W + "pict") is not None:
        rep.add("WARN", "layout", "The file has an image or a shape. Parsers cannot read text inside it.")
    for cols in root.iter(W + "cols"):
        if int(cols.get(W + "num", "1")) > 1:
            rep.add("WARN", "layout", "The file has more than one column. Use a single column.")
            break
    if EMAIL.search(extra) or phones(extra):
        rep.add("FAIL", "layout", "Contact details are in the header or footer. Move them into the body.")
    for r in root.iter(W + "r"):
        pr = r.find(W + "rPr")
        text = "".join(t.text or "" for t in r.iter(W + "t")).strip()
        if pr is None or not text:
            continue
        color = pr.find(W + "color")
        white = color is not None and color.get(W + "val", "").upper() == "FFFFFF"
        if white or pr.find(W + "vanish") is not None:
            rep.add("FAIL", "layout", f"Hidden or white text found: \"{text[:50]}\". Remove it.")
            break
    return "\n".join(lines)


def read_pdf(path):
    """Return (text, page count)."""
    try:
        from pypdf import PdfReader
        pages = PdfReader(str(path)).pages
        return "\n".join(p.extract_text() or "" for p in pages), len(pages)
    except ImportError:
        pass
    if shutil.which("pdftotext"):
        raw = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"],
                             capture_output=True, check=True).stdout.decode("utf-8", "replace")
        return raw, max(1, raw.count("\f"))
    raise RuntimeError("To read a PDF, install pypdf (pip install pypdf) or pdftotext. "
                       "You can also check the .docx file.")


def strip_markdown(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    return re.sub(r"(\*\*|__|(?<!\w)\*|\*(?!\w)|`)", "", text)


# ---------- reading the bank ----------

def split_sections(md):
    """Map each level 2 heading (lower case) to its text."""
    out, name = {"": []}, ""
    for line in md.splitlines():
        m = re.match(r"##\s+(.*)", line)
        if m:
            name = m.group(1).strip().lower()
            out.setdefault(name, [])
        else:
            out[name].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def table_rows(text):
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in text.splitlines() if line.strip().startswith("|")]
    rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
    if len(rows) < 2:
        return []
    head = [h.lower() for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:]]


def split_terms(cell):
    return [t.strip().strip("\"'`") for t in re.split(r"[;；]", cell) if t.strip().strip("\"'`")]


def load_bank(path):
    md = re.sub(r"<!--.*?-->", "", Path(path).read_text(encoding="utf-8-sig"), flags=re.S)
    secs = split_sections(md)
    rejected, banned, usable = [], [], []
    for name, text in secs.items():
        if name.startswith("open question"):
            continue
        if name.startswith("disclosure"):
            for row in table_rows(text):
                for term in split_terms(row.get("never write", "")):
                    banned.append((term, row.get("write instead", "")))
            continue
        if name.startswith("number registry"):
            for row in table_rows(text):
                rejected += split_terms(row.get("do not use", ""))
                row.pop("do not use", None)
                usable.append(" ".join(row.values()))
            continue
        usable.append(text)
    # A fact inside [confirm: ...] is not confirmed, so it cannot support a claim.
    text = re.sub(r"\[confirm:.*?\]", " ", "\n".join(usable), flags=re.S | re.I)
    return {"text": text, "rejected": rejected, "banned": banned}


# ---------- checks ----------

def values(text):
    """Return {numeric value: first form as written}."""
    out = {}
    for m in NUMBER.finditer(text):
        num = float(m.group(1).replace(",", "").rstrip(".") or 0)
        unit = (m.group(2) or m.group(3) or "").lower()
        out.setdefault(round(num * MULT.get(unit, 1), 6), m.group(0).strip())
    return out


def has_term(term, text):
    if CJK.search(term):
        return term.lower() in text.lower()
    body = r"[\s\-/]+".join(re.escape(p) for p in re.split(r"[\s\-/]+", term.strip()) if p)
    return re.search(rf"(?<![A-Za-z0-9]){body}(?:s|es)?(?![A-Za-z0-9])", text, re.I) is not None


def check_structure(text, rep):
    if len(text.strip()) < 300:
        rep.add("FAIL", "parse", "Almost no text could be read. The file may be an image. "
                                 "Export it again from Word as a text PDF.")
        return False
    bad = len(re.findall(r"[\ufffd\ue000-\uf8ff]|\(cid:\d+\)", text))
    if bad:
        rep.add("WARN", "parse", f"{bad} characters did not decode. Check the font and the bullet symbols.")
    if not EMAIL.search(text):
        rep.add("FAIL", "contact", "No email address was found in the body.")
    if not phones(text):
        rep.add("WARN", "contact", "No phone number was found in the body.")
    lines = [l.strip() for l in text.splitlines()]
    for name, pattern in SECTIONS.items():
        if not any(re.fullmatch(rf"(?:{pattern}):?", l, re.I) for l in lines):
            rep.add("WARN", "headings", f"No standard \"{name}\" heading was found on its own line.")
    return True


def check_dates(text, rep):
    formats = {
        "Jan 2024": rf"\b{MONTH}\.?,?\s+(?:19|20)\d\d\b",
        "01/2024": r"(?<!\d)(?:0?[1-9]|1[0-2])/(?:19|20)\d\d\b",
        "2024-01 or 2024.01": r"(?<!\d)(?:19|20)\d\d[-.](?:0[1-9]|1[0-2])(?!\d)",
        "2024年1月": r"(?:19|20)\d\d\s?年\s?\d{1,2}\s?月",
    }
    used = [n for n, p in formats.items() if re.search(p, text, re.I)]
    if not used and not re.search(r"(?<!\d)(?:19|20)\d\d(?!\d)", text):
        rep.add("FAIL", "dates", "No dates were found.")
    elif len(used) > 1:
        rep.add("WARN", "dates", "The CV mixes date formats: " + ", ".join(used) + ". Use one.")


def check_numbers(text, bank, rep):
    body = URL.sub(" ", EMAIL.sub(" ", text))
    # Keep the year of a numeric date and drop the month: 02/2022 -> 2022.
    body = re.sub(r"(?<!\d)(?:0?[1-9]|1[0-2])/((?:19|20)\d\d)(?!\d)", r"\1", body)
    body = re.sub(r"(?<!\d)((?:19|20)\d\d)[-./年](?:0?[1-9]|1[0-2])(?!\d)", r"\1", body)
    for phone in phones(body):
        body = body.replace(phone, " ")
    known = values(bank["text"])
    rejected = values("\n".join(bank["rejected"]))
    missing = []
    for val, form in values(body).items():
        if val in known:
            continue
        if val in rejected:
            rep.add("FAIL", "numbers", f"\"{form}\" is listed under \"Do not use\" in the bank.")
        else:
            missing.append(form)
    for form in missing:
        rep.add("FAIL", "numbers", f"\"{form}\" is not a confirmed number in the bank. "
                                   "Confirm it with the candidate and add it to the bank, or remove it.")
    for phrase in bank["rejected"]:
        if re.search(r"[^\W\d]", phrase) and has_term(phrase, body) and not has_term(phrase, bank["text"]):
            if not any(phrase in i["message"] for i in rep.items):
                rep.add("FAIL", "numbers", f"The CV uses \"{phrase}\", which the bank lists under \"Do not use\".")


def check_banned(text, bank, rep):
    for term, instead in bank["banned"]:
        if has_term(term, text):
            rep.add("FAIL", "disclosure", f"The CV contains \"{term}\". Write instead: {instead or 'remove it'}.")


def check_keywords(text, bank, path, rep):
    groups = {"must": [], "nice": []}
    for raw in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if line.startswith("#"):
            continue
        m = re.match(r"(must|nice)\s*[:：]\s*(.+)", line, re.I)
        if m:
            groups[m.group(1).lower()].append([t.strip() for t in m.group(2).split("|") if t.strip()])
        elif line:
            raise RuntimeError(f"Cannot read this keyword line: {line!r}. Use 'must: term | other form'.")
    if not groups["must"]:
        raise RuntimeError("The keyword file has no 'must:' line.")
    cover = {}
    for kind, terms in groups.items():
        found = 0
        for forms in terms:
            if any(has_term(f, text) for f in forms):
                found += 1
                continue
            label = " | ".join(forms)
            if bank is None:
                rep.add("WARN", "keywords", f"{kind}: \"{label}\" is not in the CV.")
            elif any(has_term(f, bank["text"]) for f in forms):
                rep.add("WARN", "keywords", f"{kind}: \"{label}\" is not in the CV, but the bank mentions it. "
                                            "Read the bank entry, then add the term if the work supports it.")
            else:
                rep.add("GAP", "keywords", f"{kind}: \"{label}\" is in neither the CV nor the bank. "
                                           "Ask the candidate. Do not add it without evidence.")
        cover[kind] = f"{found}/{len(terms)}"
    return cover


def check_writing(text, rep):
    for m in sorted(set(re.findall(r"\[[^\]\n]{2,80}\]|\bTODO\b|\bTBC\b|\bXX+\b|lorem ipsum", text, re.I))):
        rep.add("FAIL", "placeholder", f"Unfinished text is still in the CV: {m}")
    pronouns = re.findall(r"\b(?:I|my|me|we|our)\b(?!/)", text)
    if pronouns:
        rep.add("WARN", "writing", f"First-person words found ({', '.join(sorted(set(pronouns)))}). "
                                   "Start bullets with a verb.")
    weak = r"responsible for|helped (?:to|with)|worked on|results[- ]driven|proven track record|" \
           r"team player|passionate about|spearheaded|leveraged|synerg\w+|cutting[- ]edge"
    hits = sorted({h.lower() for h in re.findall(weak, text, re.I)})
    if hits:
        rep.add("WARN", "writing", "Weak or stock phrases: " + ", ".join(hits) + ". Name the action or the result.")
    long = [l.strip() for l in text.splitlines() if len(l.split()) > 45]
    for l in long:
        rep.add("WARN", "writing", f"This paragraph has {len(l.split())} words: \"{l[:60]}...\". Aim for 35 or fewer.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Check a CV against the Experience Bank and the job keywords.")
    ap.add_argument("cv")
    ap.add_argument("--bank", help="path to the Experience Bank .md file")
    ap.add_argument("--keywords", help="path to the keyword file for this job")
    ap.add_argument("--max-pages", type=int, default=2, help="page limit, PDF only (default 2)")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args()
    rep, pages, cover = Report(), None, {}
    try:
        path = Path(a.cv)
        ext = path.suffix.lower()
        if ext == ".docx":
            text = read_docx(path, rep)
        elif ext == ".pdf":
            text, pages = read_pdf(path)
        elif ext in (".md", ".txt"):
            text = strip_markdown(path.read_text(encoding="utf-8-sig"))
        else:
            raise RuntimeError(f"Unsupported file type: {ext}. Use .docx, .pdf, .md or .txt.")
        bank = load_bank(a.bank) if a.bank else None
        if check_structure(text, rep):
            check_dates(text, rep)
            check_writing(text, rep)
            if bank:
                check_numbers(text, bank, rep)
                check_banned(text, bank, rep)
            if a.keywords:
                cover = check_keywords(text, bank, a.keywords, rep)
        if pages and pages > a.max_pages:
            rep.add("FAIL", "length", f"The CV has {pages} pages. The limit is {a.max_pages}.")
    except (OSError, RuntimeError, zipfile.BadZipFile, KeyError, ET.ParseError,
            UnicodeDecodeError, subprocess.CalledProcessError) as e:
        print(f"CHECK DID NOT RUN: {e}", file=sys.stderr)
        return 2
    skipped = [n for n, on in (("numbers and disclosure (no --bank)", a.bank),
                               ("rejected numbers (the bank has no \"Do not use\" values in its Number registry table)",
                                not bank or bank["rejected"]),
                               ("private terms (the bank has no \"Never write\" terms in its Disclosure rules table)",
                                not bank or bank["banned"]),
                               ("keywords (no --keywords)", a.keywords),
                               ("page count (PDF only)", pages)) if not on]
    fails = sum(i["level"] == "FAIL" for i in rep.items)
    if a.json:
        print(json.dumps({"file": str(path), "pages": pages, "keyword_coverage": cover,
                          "skipped": skipped, "fails": fails, "items": rep.items},
                         ensure_ascii=False, indent=2))
    else:
        print(f"File: {path.name}" + (f"  Pages: {pages}" if pages else ""))
        for k, v in cover.items():
            print(f"Keywords ({k}): {v}")
        order = {"FAIL": 0, "GAP": 1, "WARN": 2}
        for i in sorted(rep.items, key=lambda i: order[i["level"]]):
            print(f"{i['level']:4}  {i['check']}: {i['message']}")
        if skipped:
            print("Not checked: " + "; ".join(skipped))
        print("Result: " + (f"{fails} FAIL. Fix them before you send the CV." if fails else "no FAIL."))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
