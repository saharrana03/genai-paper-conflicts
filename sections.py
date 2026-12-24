import re
from collections import Counter, namedtuple
Line = namedtuple("Line", "text section page")
CAPTION = re.compile(r"^(Table|Figure|Fig\.)\s*([A-Z]?\d+)\s*[:|.]\s*\S")


# ---------- ingestion: PDF -> lines with section and page ----------

def section_at(key, headings):
    """Last heading at or before this position. Positions are (page, column, y from the top)."""
    current = "Abstract"
    for pos, name in headings:
        if pos <= key:
            current = name
    return current


def read_pdf(path):
    import pymupdf
    doc = pymupdf.open(path)
    two_columns = any(dest["to"].x > p.rect.width / 2 for _, _, n, dest in doc.get_toc(simple=False)
                      for p in [doc[n - 1]])

    def column(page, x):
        return int(two_columns and x > page.rect.width / 2)

    rows = []
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_LIGATURES & ~pymupdf.TEXT_PRESERVE_IMAGES  # "fi" as two letters
    for page in doc:
        for block in page.get_text("dict", flags=flags)["blocks"]:
            for ln in block.get("lines", []):
                text = " ".join("".join(s["text"] for s in ln["spans"]).split())
                if text:
                    bold = any(re.search("Bold|Medi", s["font"]) for s in ln["spans"])
                    rows.append((text, page.number + 1, column(page, ln["bbox"][0]), ln["bbox"][1], bold))

    toc = doc.get_toc(simple=False)
    headings = []
    for _, title, number, dest in toc:
        m = re.match(r"(\d+(?:\.\d+)*|[A-Z](?:\.\d+)*)\s", title)
        if m:  # outline heights count from the bottom of the page
            page = doc[number - 1]
            name = "References" if "References" in title else m.group(1)
            headings.append(((number, column(page, dest["to"].x), page.rect.height - dest["to"].y - 3), name))
    if all(level == 1 for level, *_ in toc):  # outline without subsections (Kaplan): use bold "1.2" lines
        headings += [((n, c, y - 1), text) for text, n, c, y, bold in rows
                     if bold and re.fullmatch(r"(\d|[A-Z])(\.\d){1,2}", text)]
    headings += [((n, c, y - 1), "References") for text, n, c, y, _ in rows if text in ("References", "REFERENCES")]
    headings.sort()
    doc.close()
    return [Line(text, section_at((n, c, y), headings), n) for text, n, c, y, _ in rows]


# ---------- chunking ----------

def chunk_lines(lines, size, overlap, by_section):
    """Windows of `size` words. by_section=True never lets a window cross a section border."""
    words = []
    for ln in lines:
        if ln.section == "References":
            continue
        m = CAPTION.match(ln.text)
        caption = f"{'Table' if m.group(1) == 'Table' else 'Figure'} {m.group(2)}" if m else None
        for i, w in enumerate(ln.text.split()):
            words.append((w, ln.section, ln.page, caption if i == 0 else None))

    groups = [words]
    if by_section:
        by_name = {}
        for w in words:  # collected by name: figure text can interrupt a section in the page order
            by_name.setdefault(w[1], []).append(w)
        groups = list(by_name.values())

    chunks = []
    for group in groups:
        for start in range(0, max(len(group) - overlap, 1), size - overlap):
            part = group[start:start + size]
            if part:
                chunks.append({"text": " ".join(w[0] for w in part),
                               "section": Counter(w[1] for w in part).most_common(1)[0][0],
                               "sections": sorted({w[1] for w in part}),
                               "pages": sorted({w[2] for w in part}), "floats": [w[3] for w in part if w[3]]})
    return chunks
