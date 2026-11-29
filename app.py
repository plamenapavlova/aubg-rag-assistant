import streamlit as st

from scripts.download_documents import download_all
from src import retriever
from src.document_loader import load_sources
from src.rag_pipeline import answer

st.title("Unofficial AUBG RAG ASSISTANT")
st.caption(
    "Ask questions about AUBG courses, majors, registration and academic policies. "
    "Answers come only from the official Undergraduate Catalog 2026-27, the Student Handbook 2025-26 "
    "and the EMBA policies, with the document and page for each fact. "
    "This is a student project, not an official AUBG service, so confirm important decisions with the Registrar."
)
with st.sidebar:
    st.header("About")
    for source in load_sources():
        st.markdown(f"- {source['title']} ({source['year']})")

    st.header("Try asking")
    st.markdown("- How many credits do I need to graduate?\n"
                "- What COS courses can I take?\n"
                "- What is academic probation?")

@st.cache_resource(show_spinner="Preparing the AUBG documents (first start takes a minute)...")
def load():
    download_all()
    return retriever.load_index()

chunks, vectors = load()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in  st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask about courses, registration or policies")
if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role":"user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Searching the AUBG documents..."):
            try:
                response = answer(prompt, chunks, vectors)
            except Exception:
                response = "Something went wrong, please try again."
        st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})