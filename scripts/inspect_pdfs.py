import pymupdf
from src import config

def show_outline(path):
    with pymupdf.open(path) as doc:
        print(path.name, len(doc), " pages")
        toc = doc.get_toc()

        if not toc:
            print("No bookmarks")
            return

        print(len(toc), " entries:")
        for level, title, page in toc[:30]:
            print("  "*level, title, " p. ", page)

def show_fonts(path, page_number):
    """
    Inspect one page
    """
    with pymupdf.open(path) as doc:
        print(path.name, len(doc), " pages")

        data = doc[page_number - 1].get_text("dict", flags = 11)["blocks"]
        for b in data:
            for l in b["lines"]:
                for s in l["spans"]:
                    txt = s["text"].strip()
                    if not txt:
                        continue
                    if s["flags"] & 16:
                        bold = "bold"
                    else:
                        bold = "-"
                    size = round(s["size"], 1)
                    print(f"{size:>5}, {bold:<4}, {txt[:30]}")

def show_tables(path, page_number):
    with pymupdf.open(path) as doc:
        page = doc[page_number -1]
        print(path.name, "page", page_number)

        content = page.find_tables()
        print(len(content.tables), " tables found")

        for i, table in enumerate(content.tables, start = 1):
            print(f"-------Table{i}----------")
            for row in table.extract():
                print(row)

        for table in content:
            rows = []
            for r in table.rows:
                texts = []
                for cell in r.cells:
                    if cell is None:
                        texts.append("")
                        continue
                    text = page.get_text("text", clip = pymupdf.Rect(cell))
                    texts.append(" ".join(text.split()))
                rows.append(texts)

        header = rows[0]
        for row in rows[1:]:
            print("-"*30)
            for hdr, txt in zip(header, row):
                print(hdr, txt)




if __name__ == "__main__":
    #for path in config.RAW_DIR.glob("*.pdf"):
    #   show_outline(path)
    #   print("-"*60)


    show_tables(config.RAW_DIR/"undergrad_catalog_2026_27.pdf", 151)
    #print("-"*30)
    show_fonts(config.RAW_DIR / "undergrad_catalog_2026_27.pdf", 151)
