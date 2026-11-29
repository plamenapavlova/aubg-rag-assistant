import streamlit as st
from src import retriever
from src.rag_pipeline import answer

st.title("AUBG RAG ASSISTANT")
st.caption(
    "Ask questions about AUBG courses, majors, registration and academic policies. "
    "Answers come only from the official Undergraduate Catalog 2026-27, the Student Handbook 2025-26 "
    "and the EMBA policies, with the document and page for each fact. "
    "This is a student project, not an official AUBG service, so confirm important decisions with the Registrar."
)

@st.cache_resource
def load():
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
            response = answer(prompt, chunks, vectors)
        st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})