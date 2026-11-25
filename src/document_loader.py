import json
from pathlib import Path

from pymupdf import pymupdf
from src import config
import re

COURSE_CODE = re.compile(r"^[A-Z]{2, 4} ?\d")

def load_sources():
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.SOURCES_FILE, encoding = "utf-8") as file:
        sources = json.load(file)
    return sources

def is_section_row(cells):
    filled = [text for text in cells if text]
    first = cells[0] if cells else ""
    return len(filled) == 1 and first and first.isupper() and not COURSE_CODE.match(first)

def extract_tables(page, state):
    tables = []
    areas = []
    header = None

    for table in page.find_tables():
        rows = []
        for row in table.rows:
            texts = []
            for cell in row.cells:
                if cell is None:
                    texts.append("")
                else:
                    text = page.get_text("text", clip=pymupdf.Rect(cell))
                    texts.append(" ".join(text.split()))
            rows.append(texts)

        if not rows:
            continue

        if rows[0][0] == "Code":
            header = rows[0]
            data = rows[1:]
        elif header and len(rows[0]) == len(header):
            data = rows
        else:
            continue

        course_rows = []
        for cells in data:
            if not any(cells):
                 continue

            if is_section_row(cells):
                words = cells[0].split()
                half = len(words) // 2
                if len(words) % 2 == 0 and words[:half] == words[half:]:
                    state["section"] = " ".join(words[:half])
                else:
                    state["section"] = cells[0]
                continue

            if not cells[0]:
                prev =state["last_course"]
                if prev is not None:
                    for i, text in enumerate(cells):
                        if text and i < len(prev["cells"]):
                            if prev["cells"][i]:
                                prev["cells"][i] = prev["cells"][i] + " " + text
                            else:
                                prev["cells"][i] = text
                continue

            course = {"section": state["section"], "cells": cells}
            course_rows.append(course)
            state["last_course"] = course

        areas.append(pymupdf.Rect(table.bbox))
        tables.append({"header": header, "rows": course_rows})

    return tables, areas

def load_document(source):
    path = config.RAW_DIR/source["filename"]
    if not path.exists():
        raise FileNotFoundError(f"{source['filename']} is not found; run python -m scripts.download_documents")

    has_table = source.get("tables", False)

    with pymupdf.open(config.RAW_DIR/source["filename"]) as doc:
        outline = doc.get_toc()
        pages = []
        state = {"section" : "GENERAL COURSES", "last_course": None}
        for page_number, page in enumerate(doc, start = 1):
            page_lines = []
            printed_page = page.get_label()

            if has_table:
                page_tables, table_areas = extract_tables(page, state)
            else:
                page_tables, table_areas = [], []

            blocks = page.get_text("dict", flags = 11)["blocks"]
            for block_number, block in enumerate(blocks):
                for line in block["lines"]:
                    x0, y0, x1, y1 = line["bbox"]
                    centre = pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)
                    if any(area.contains(centre) for area in table_areas):
                        continue

                    text = " ".join("".join(span["text"] for span in line["spans"]).split())
                    if not text:
                        continue

                    if text.isdigit():
                        if not printed_page:
                            printed_page = text
                        continue

                    spans = [span for span in line["spans"] if span["text"].strip()]
                    bold = all(span["flags"] & 16 for span in spans)

                    page_lines.append({"text": text, "bold": bold, "block": block_number})



            if page_lines or page_tables:
                pages.append({
                    "page":page_number,
                    "printed_page": printed_page or str(page_number),
                    "lines" : page_lines,
                    "tables" : page_tables
                })

    document = dict(source)
    document["toc"] = outline
    document["pages"] = pages
    return document

def load_all():
    sources = load_sources()

    results = []
    for source in sources:
        print("loading ", source["filename"], "...")
        doc =load_document(source)
        print(len(doc["pages"]), " pages")
        results.append(doc)

    return results

def save_processed(docs):
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    for doc in docs:
        name = Path(doc["filename"]).stem + ".json"
        with open(config.PROCESSED_DIR/name, "w", encoding = "utf-8") as file:
            json.dump(doc, file, ensure_ascii=False, indent=2)
        print("saved", name)

def show_course_page(document, page_number):
    """Print each course found on one PDF page, with its major."""
    page = next((p for p in document["pages"] if p["page"] == page_number), None)
    if page is None:
        print(f"\npage {page_number}: nothing extracted")
        return

    print(f"\npage {page_number} (printed {page['printed_page']}): {len(page['tables'])} course table(s)")
    for table in page["tables"]:
        for row in table["rows"]:
            print(f"  {row['section']} | {row['cells'][0]} | {row['cells'][1]}")


def summarize_tables(document):
    """Print every major found in the course tables, with its number of courses."""
    counts = {}
    for page in document["pages"]:
        for table in page["tables"]:
            for row in table["rows"]:
                counts[row["section"]] = counts.get(row["section"], 0) + 1

    for section, count in counts.items():
        print(f"  {section}: {count} courses")



if __name__ == "__main__":
    docs = load_all()
    save_processed(docs)

    by_name = {d["filename"]: d for d in docs}

    emba = by_name["emba_policies_cohort25.pdf"]
    page5 = next(p for p in emba["pages"] if p["page"] == 5)
    print("\nEMBA page", page5["page"], "printed", page5["printed_page"])
    for line in page5["lines"]:
        print(" ", line["bold"], line["text"])

    # Catalog: the test pages (printed 141, 208, 211, 213, 219 = PDF + 10)
    catalog = by_name["undergrad_catalog_2026_27.pdf"]
    for pdf_page in [151, 218, 221, 223, 229]:
        show_course_page(catalog, pdf_page)

    # Whole catalog: majors and number of courses
    print("\nMajors found in course tables:")
    summarize_tables(catalog)

    print("\nCourses without a major:")
    for page in catalog["pages"]:
        for table in page["tables"]:
            for row in table["rows"]:
                if row["section"] is None:
                    print(
                        f"  page {page['page']} (printed {page['printed_page']}): {row['cells'][0]} {row['cells'][1]}")









