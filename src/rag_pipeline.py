from src import retriever
from src.llm_client import generate_response

INSTRUCTIONS = """You answer questions from AUBG students using only the sources provided below the question.

Rules:
- Use only what is explicitly stated in the sources. Do not use outside knowledge or guess.
- After each fact, cite its source in brackets with the document title and the page shown in that source's header, e.g. (Undergraduate Catalog 2026-27, p. 61).
- Do not mention the source labels like [S1] in your answer.
- If the sources apply to different audiences (e.g. undergraduate vs EMBA) and say different things, say which rule applies to which audience.
- If the sources answer only part of the question, answer that part and say what is missing.
- If the sources do not answer the question, reply exactly: "This couldn't be found in the AUBG documents."
- Keep the answer short and clear.
- Combine information from all sources into one answer. If sources overlap, state each fact only once.
- When you mention a course, write its code and full title (e.g. COS 2031 Introduction to UNIX), if the title appears in the sources."""

def build_prompt(question, results):
    parts = []

    for num, r in enumerate(results, start =1):
        if r["printed_page_start"] == r["printed_page_end"]:
            pages = f"{r["printed_page_start"]}"
        else:
            pages = f"{r["printed_page_start"]} - {r["printed_page_end"]}"
        parts.append(f"[S{num}] title: {r['title']} audience: {r['audience']} section: {r['section']} p. {pages} text: {r['text']}")
    parts.append(f"Question: {question}")
    return '\n\n'.join(parts)

def answer(question, chunks, vectors):
    results = retriever.search(question, chunks, vectors)
    if not results:
        return "This couldn't be found in the AUBG documents."
    else:
        prompt = build_prompt(question, results)
        print(prompt)
        return generate_response(INSTRUCTIONS, prompt)

if __name__ == "__main__":
    print("Write your question: ")
    while True:
        question = input()
        if question == "End":
            break
        chunks, vectors = retriever.load_index()
        results = retriever.search(question, chunks, vectors)
        for r in results:
            print(round(r["score"], 2), r["printed_page_start"], r["section"])
        print()
        print(answer(question, chunks, vectors))
        print()






