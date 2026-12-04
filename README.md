# AUBG RAG Assistant

An unofficial assistant that answers questions about AUBG courses, majors and academic policies, using only the official AUBG documents and citing the document and page for every answer.

**Live app:** https://aubg-assistant-unofficial.streamlit.app/ *(the first load may take a few minutes)*

## How it works

The assistant uses Retrieval-Augmented Generation (RAG):

1. **Indexing (once, at start-up):** the three PDFs are downloaded from aubg.edu, split into chunks that follow each document's structure (bookmarks in the catalog and EMBA policies, bold headings in the handbook, one chunk per course from the catalog's tables and overview chunks that list each section's subsections), and embedded with `all-MiniLM-L6-v2`.
2. **Answering (for each question):** the question is matched against the chunks: courses by code (e.g. "COS 2021"), everything else by cosine similarity. The five best chunks are sent to an LLM, which answers only from them and cites the title and printed page.

Documents used: the Undergraduate Catalog 2026-27, the Student Handbook 2025-26 and the Graduate Programs & Executive Education (EMBA) Academic Policies & Procedures, Spring 2026.

## Project structure

```
app.py                   Streamlit chat interface
src/
  config.py              settings (model, chunk size, threshold)
  document_loader.py     reads the PDFs: text lines, bold text, course tables
  chunker.py             splits the documents into chunks
  retriever.py           builds the index and searches it
  llm_client.py          calls the OpenAI API
  rag_pipeline.py        builds the prompt and returns the answer
scripts/
  download_documents.py  downloads the PDFs listed in data/sources.json
evaluation/
  questions.json         43 test questions with expected pages
  run_eval.py            retrieval and refusal evaluation
```

## Run locally

```
git clone https://github.com/plamenapavlova/aubg-rag-assistant.git
cd aubg-rag-assistant
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your OpenAI API key. Then:

```
streamlit run app.py              # the app
python -m evaluation.run_eval     # the evaluation
```

The documents are downloaded and the index is built automatically on the first run.

## Evaluation

On 43 test questions (33 answerable, 10 unanswerable):

- **Hit@5: 33/33.** The correct page was among the five retrieved chunks for every answerable question.
- **Unanswerable questions:** 1 blocked by the similarity threshold (0.3), 8 refused by the LLM and 1 partially answered while stating that the requested information is missing. No answer contained invented information.

## Limitations

- Each question is answered on its own, so follow-up questions ("and which of them…?") are not understood.
- The embedding model is English-only, so questions in Bulgarian are not answered.
- The test set is small and was written by the author.

## Data and licence

The AUBG documents are the property of the American University in Bulgaria. They are not included in this repository; the app downloads them from aubg.edu at run time. This is a student project and is not endorsed by AUBG; please confirm important decisions with the Registrar. The MIT licence applies to the code only.
