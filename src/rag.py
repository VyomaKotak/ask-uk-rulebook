"""
Retrieval-augmented answering with citations, using Google Gemini (free tier).
The model is told to use only the retrieved passages and to
refuse when the answer is not present. Every answer returns
the source passages it relied on.
"""

import os
import time
import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types
from llama_index.core import VectorStoreIndex
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

load_dotenv()

CHROMA_DIR = "data/chroma"
COLLECTION_NAME = "uk_rulebook"
EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"
TOP_K = 4
MODEL = "gemini-flash-latest"  # always points at the current stable flash model

SYSTEM_PROMPT = """You are a careful assistant that answers questions about UK data protection guidance.
Use only the numbered passages provided to you. Do not use outside knowledge.
If the passages do not contain the answer, reply exactly: "This is not covered in the provided guidance."
When you answer, cite the passages you used by their number, like [1] or [2].
Keep the answer short and plain-English."""


def get_retriever():
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = client.get_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=collection)
    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL_NAME)
    index = VectorStoreIndex.from_vector_store(vector_store, embed_model=embed_model)
    return index.as_retriever(similarity_top_k=TOP_K)


def build_context(nodes):
    """Format retrieved passages as a numbered list the model can cite."""
    lines = []
    sources = []
    for number, node in enumerate(nodes, start=1):
        lines.append(f"[{number}] {node.text}")
        sources.append({
            "number": number,
            "source_title": node.metadata.get("source_title"),
            "source_url": node.metadata.get("source_url"),
            "text": node.text,
        })
    return "\n\n".join(lines), sources


def answer_question(question):
    retriever = get_retriever()
    nodes = retriever.retrieve(question)
    context, sources = build_context(nodes)

    user_message = (
        f"Passages:\n\n{context}\n\n"
        f"Question: {question}\n\n"
        f"Answer using only the passages above, with citations."
    )

    client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

    # Try the main model a few times, then fall back to another flash model.
    # This handles temporary "high demand" (503) responses gracefully.
    models_to_try = [MODEL, "gemini-2.5-flash-lite", "gemini-flash-lite-latest"]
    answer_text = None
    last_error = None

    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_message,
                    config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
                )
                answer_text = response.text
                break
            except Exception as error:
                last_error = error
                time.sleep(2 * (attempt + 1))  # wait a bit longer each retry
        if answer_text is not None:
            break

    if answer_text is None:
        raise RuntimeError(f"All models were unavailable. Last error: {last_error}")

    return {"answer": answer_text, "sources": sources}


if __name__ == "__main__":
    result = answer_question("What is the right of access under UK GDPR?")
    print("ANSWER:\n", result["answer"], "\n")
    print("SOURCES:")
    for s in result["sources"]:
        print(f"  [{s['number']}] {s['source_title']} - {s['source_url']}")