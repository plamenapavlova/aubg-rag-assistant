from src import config
from src.document_loader import load_sources, load_document

def get_lines(doc):
    lines = []
    for p in doc["pages"]:
        for l in p["lines"]:
            if "........"  in l["text"]:
                continue
            lines.append({
                "text":l["text"],
                "bold": l["bold"],
                "block": l["block"],
                "page": p["page"],
                "printed_page": p["printed_page"],
            })

    return lines

def get_headings(doc, lines):
    headings = []

    if doc["headings"] == "fonts":
        for i, line in enumerate(lines):
            text = line["text"]
            if line["bold"] and len(text.split()) <= config.MAX_HEADING_WORDS and not text.rstrip(".)").isdigit()\
                    and not text.endswith((":", ",", ".")):
                level = 1 if text.isupper() else 2
                headings.append({"level": level, "title": text, "index": i})
        return headings

    start = 0
    for level, title, page in doc["toc"]:
        target = " ".join(title.lower().split())
        found = None

        for i in range(start, len(lines)):
            line = lines[i]

            if line["page"] > page:
                break

            if line["page"] == page and " ".join(line["text"].lower().split()) == target:
                found = i
                break

        if found is None:
            print("not found: ", title, "page ", page)
        else:
            headings.append({"level": level, "title": title, "index": found})
            start = found + 1

    return headings

def make_chunks(doc, lines, headings):
    chunks = []
    heading_at = {}
    for h in headings:
        heading_at[h["index"]] = h

    current_title= doc["title"]
    path =[]
    current_lines = []
    current_words = 0

    for i, line in enumerate(lines):
        if i in heading_at:
            chunks.append((current_title, current_lines))

            heading = heading_at[i]
            path = path[:heading["level"]-1] + [heading["title"]]
            current_title = " > ".join(path)

            current_lines = []
            current_words = 0
            continue

        if current_words >= config.MAX_CHUNK_WORDS:
            chunks.append((current_title, current_lines))

            overlap = []
            overlap_words=0

            for prev in reversed(current_lines):
                overlap.insert(0, prev)
                overlap_words += len(prev["text"].split())
                if overlap_words >=config.CHUNK_OVERLAP_WORDS:
                    break

            current_lines = overlap
            current_words = overlap_words

        current_lines.append(line)
        current_words += len(line["text"].split())



    chunks.append((current_title, current_lines))
    result = []
    for title, group in chunks:
        if not group:                                   # skip empty pairs
            continue

        result.append({
            "text": title + ": " + " ".join(line["text"] for line in group),
            "section": title,
            "page_start": group[0]["page"],
            "page_end": group[-1]["page"],
            "printed_page_start": group[0]["printed_page"],
            "printed_page_end": group[-1]["printed_page"],
            "filename": doc["filename"],
            "title": doc["title"],
            "audience": doc["audience"],
            "year": doc["year"],
        })

    return result

def make_course_chunks(doc):
    chunks = []

    for page in doc["pages"]:
        for table in page.get("tables", []):
            header = table["header"]

            for row in table["rows"]:
                cells = row["cells"]
                major = (row["section"] or "").title()
                code, title = cells[0], cells[1]
                section = f"Courses > {major} > {code} {title}"

                parts = []
                desc = ""
                for name, text in zip(header, cells):
                    if not text:
                        continue
                    if name == "Description":
                        desc = text
                    else:
                        parts.append(f"{name}: {text}.")

                if desc:
                    parts.append(f"Description: {desc}")
                body = " ".join(parts)

                words = body.split()
                step = config.MAX_CHUNK_WORDS - config.CHUNK_OVERLAP_WORDS
                for start in range(0, len(words), step):
                    piece = " ".join(words[start:start + config.MAX_CHUNK_WORDS])
                    chunks.append({
                        "text": section + ": " + piece,
                        "section": section,
                        "page_start": page["page"],
                        "page_end": page["page"],
                        "printed_page_start": page["printed_page"],
                        "printed_page_end": page["printed_page"],
                        "filename": doc["filename"],
                        "title": doc["title"],
                        "audience": doc["audience"],
                        "year": doc["year"],
                    })
                    if start + config.MAX_CHUNK_WORDS >= len(words):
                        break

    return chunks

def make_overview_chunks(doc):
    toc = doc["toc"]
    path = []
    printed = {p["page"]: p["printed_page"] for p in doc["pages"]}
    result = []

    for i, (level, title, page) in enumerate(toc):
        path = path[:level-1] +[title]

        children = []
        for child_level, child_title, _ in toc[i+1:]:
            if child_level <= level:
                break
            if child_level == level + 1:
                children.append(child_title)
        if not children:
            continue

        section = " > ".join(path)
        printed_page = printed.get(page, str(page))

        result.append({
            "text": f"{section}: This section contains: {', '.join(children)}.",
            "section": section,
            "page_start": page,
            "page_end": page,
            "printed_page_start": printed_page,
            "printed_page_end": printed_page,
            "filename": doc["filename"],
            "title": doc["title"],
            "audience": doc["audience"],
            "year": doc["year"],
        })
    return result



def chunk_all():
    all_chunks = []
    for source in load_sources():
        doc = load_document(source)
        lines = get_lines(doc)
        headings = get_headings(doc, lines)
        all_chunks += make_chunks(doc, lines, headings)
        all_chunks += make_course_chunks(doc)
        all_chunks += make_overview_chunks(doc)
        print(doc["filename"], "->", len(all_chunks), "chunks so far")

    return all_chunks



if __name__ == "__main__":
    """
    sources = {}
    for source in load_sources():
        sources[source["filename"]] = source

    catalog = load_document(sources["undergrad_catalog_2026_27.pdf"])
    courses = make_course_chunks(catalog)
    print(len(courses), "course chunks")
    for chunk in courses[:3]:
        print(chunk["page_start"], chunk["text"][:200])
        print()
    """
    doc = load_document(load_sources()[1])
    headings = get_headings(doc, get_lines(doc))
    for h in headings:
        print(f"{h["level"]} {h["title"]}")