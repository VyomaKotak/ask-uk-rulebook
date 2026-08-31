"""
Read the chunked data, embed each chunk with a local model,
and store everything in a persistent Chroma vector store.
"""

import json
from pathlib import Path

import chromadb
from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

CHUNKS_FILE = Path("data/processed/chunks.jsonl")
CHROMA_DIR = "data/chroma"
COLLECTION_NAME = "uk_rulebook"

# Small, fast, free embedding model. Runs on your laptop CPU.
EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"


def load_documents():
    """Turn each JSONL chunk into a LlamaIndex Document that keeps its metadata."""
    documents = []
    with CHUNKS_FILE.open(encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            documents.append(
                Document(
                    text=record["text"],
                    metadata={
                        "chunk_id": record["id"],
                        "source_url": record["source_url"],
                        "source_title": record["source_title"],
                        "position": record["position"],
                    },
                )
            )
    return documents


def build_index():
    documents = load_documents()
    print(f"Loaded {len(documents)} documents.")

    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL_NAME)

    # Persistent Chroma client so the index survives between runs.
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = client.get_or_create_collection(COLLECTION_NAME)
    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Our documents are already chunked, but this second light split
    # keeps node sizes even. Overlap kept small.
    splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)

    index = VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        embed_model=embed_model,
        transformations=[splitter],
    )
    print("Index built and saved to disk.")
    return index


if __name__ == "__main__":
    build_index()