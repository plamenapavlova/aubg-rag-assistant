import json
from src import config
from src import retriever
from src.rag_pipeline import answer

QUESTIONS_FILE = config.PROJECT_ROOT/ "evaluation" / "questions.json"

def load_questions():
    with open(QUESTIONS_FILE, encoding = "utf-8") as file:
        return json.load(file)


def evaluate():
    questions = load_questions()
    chunks, vectors = retriever.load_index()

    answerable_count = len([q for q in questions if q["type"] == "answerable"])
    unanswerable_count = len(questions) - answerable_count
    answered = []
    correct_scores = []
    missed = []
    unanswerable_scores = []

    for question in questions:
        results = retriever.search(question["question"], chunks, vectors)
        if question["type"] == "answerable":
            for r in results:
                if not (r["printed_page_start"].isdigit() and r["printed_page_end"].isdigit()):
                    continue
                start = int(r["printed_page_start"])
                end = int(r["printed_page_end"])
                if any(r["filename"] == s["filename"] and any(start <= p <= end for p in s["pages"]) for s in question["source"]):
                    answered.append(question["id"])
                    correct_scores.append(round(r["score"], 2))
                    break
            else:
                missed.append(question["id"])
        else:
            if results:
                unanswerable_scores.append(round(results[0]["score"], 2))

    print(f"Hit@5: {len(answered)}/{answerable_count}")
    print("Missed:", missed)
    print("Correct chunk scores:", sorted(correct_scores))
    print(f"Unanswerable best scores ({unanswerable_count}):", sorted(unanswerable_scores))

def evaluate_llm():
    questions = load_questions()
    not_found_q = [q for q in questions if q["answer"] == "not found"]
    chunks, vectors = retriever.load_index()

    correctly_refused = []
    not_refused = []
    for q in not_found_q:
        output = answer(q["question"], chunks, vectors)
        if "found in the AUBG documents" in output:
            correctly_refused.append((q["question"], output))
        else:
            not_refused.append((q["question"], output))

    return f"Correctly refused - {len(correctly_refused)} - {correctly_refused}\nNot refused - {len(not_refused)} - {not_refused}"

if __name__ == "__main__":
    evaluate()
    print(evaluate_llm())



