"""
A tiny FastAPI service that wraps the RAG pipeline.
POST a question, get back an answer and its sources.
"""

from fastapi import FastAPI
from pydantic import BaseModel

from src.rag import answer_question

app = FastAPI(title="Ask the UK Rulebook")


class Query(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(query: Query):
    result = answer_question(query.question)
    return result