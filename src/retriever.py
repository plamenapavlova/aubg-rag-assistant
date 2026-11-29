import json
import re

import numpy as np
from networkx.algorithms.tournament import score_sequence
from openai.types import vector_store_search_params
from sentence_transformers import SentenceTransformer
from src import config
from src.chunker import chunk_all

model = SentenceTransformer(config.EMBEDDING_MODEL)

VECTORS_FILE = config.INDEX_DIR/"vectors.npy"
CHUNKS_FILE = config.INDEX_DIR/"chunks.json"
CODE_IN_QUESTION = re.compile(r"\b([A-Za-z]{2,4})\s?(\d{4})\b")

def build_index():
    chunks = chunk_all()
    texts = [chunk["text"] for chunk in chunks]
    vectors = model.encode(texts, normalize_embeddings = True, show_progress_bar = True)

    config.INDEX_DIR.mkdir(parents = True, exist_ok = True)
    np.save(VECTORS_FILE, vectors)
    with open(CHUNKS_FILE, "w", encoding = "utf-8") as file:
        json.dump(chunks, file, ensure_ascii = False)

    return chunks, vectors

def load_index():
    if not VECTORS_FILE.exists() or not CHUNKS_FILE.exists():
        return build_index()

    vectors = np.load(VECTORS_FILE)
    with open(CHUNKS_FILE, encoding = "utf-8") as file:
        chunks = json.load(file)

    return chunks, vectors

def search(question, chunks, vectors):
    results = []

    for letters, digits in CODE_IN_QUESTION.findall(question):
        code = f"{letters.upper()} {digits}"
        for chunk in chunks:
            if code in chunk["section"] and chunk["text"] not in {r["text"] for r in results}:
                results.append({"score": 1.0, **chunk})


    question_vector = model.encode(question, normalize_embeddings = True)
    scores = vectors @ question_vector

    best = np.argsort(scores)[::-1][:config.TOP_K]
    found_texts = {r["text"] for r in results}

    for i in best:
        if len(results) >= config.TOP_K:
            break
        if scores[i] <config.MIN_SIMILARITY:
            break
        if chunks[i]["text"] in found_texts:
            continue
        results.append({"score": float(scores[i]), **chunks[i]})

    return results


if __name__ == "__main__":
    chunks, vectors = load_index()
    print(len(chunks), "chunks", vectors.shape)
    """
    questions = [
        "what majors are there",
    ]

    for q in questions:
        print("\n" + q)
        for result in search(q, chunks, vectors):
            print(f"  {result['score']:.2f}  p.{result['printed_page_start']}  {result['section']} {result['text']}")
    """

    q = model.encode("what majors are there", normalize_embeddings=True)
    scores=vectors @ q
    for rank, i in enumerate(np.argsort(scores)[::-1][:20], start=1):
        print(rank, round(float(scores[i]), 2), chunks[i]["printed_page_start"], chunks[i]["section"])
    """
    question_vector = model.encode("What is the Wi-Fi password?", normalize_embeddings=True)
    scores = vectors @ question_vector
    for i in np.argsort(scores)[::-1][:5]:
        print(f"  {scores[i]:.2f}  {chunks[i]['section']}")
    """
