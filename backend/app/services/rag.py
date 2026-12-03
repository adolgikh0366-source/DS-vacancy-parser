"""Модуль RAG — раздел 7.3 ТЗ.

Ingestion -> Chunking -> Embeddings (text-embedding-004) -> Qdrant -> Retrieval top-5.
"""

import logging
import os
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.config import settings

logger = logging.getLogger(__name__)

COLLECTION = "knowledge_base"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
TOP_K = 5
EMBED_DIM = 768


def _client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        import google.generativeai as genai

        genai.configure(api_key=settings.gemini_api_key)
        result = genai.embed_content(
            model=f"models/{settings.embedding_model}",
            content=texts,
            task_type="retrieval_document",
        )
        return result["embedding"] if isinstance(texts, str) else result["embeddings"]
    raise RuntimeError("Embedding-провайдер не настроен (EMBEDDING_PROVIDER/GEMINI_API_KEY)")


def chunk_text(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + CHUNK_SIZE])
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def ingest_directory(directory: str = "knowledge_base") -> int:
    """Загрузка базы знаний: резюме, шаблоны писем, FAQ, информация о площадках."""
    client = _client()
    if not client.collection_exists(COLLECTION):
        client.create_collection(
            COLLECTION, vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE)
        )

    docs: list[tuple[str, str]] = []
    root = Path(directory)
    if not root.exists():
        logger.warning("Каталог базы знаний %s не найден", directory)
        return 0
    for path in sorted(root.glob("*.md")):
        source = path.name
        for chunk in chunk_text(path.read_text(encoding="utf-8")):
            docs.append((source, chunk))

    if not docs:
        return 0
    vectors = embed_texts([d[1] for d in docs])
    client.upsert(
        COLLECTION,
        points=[
            PointStruct(id=i, vector=v, payload={"source": s, "text": t})
            for i, ((s, t), v) in enumerate(zip(docs, vectors))
        ],
    )
    return len(docs)


def retrieve(query: str, top_k: int = TOP_K) -> list[dict]:
    client = _client()
    if not client.collection_exists(COLLECTION):
        return []
    query_vector = embed_texts([query])[0]
    hits = client.query_points(COLLECTION, query=query_vector, limit=top_k).points
    return [{"source": h.payload.get("source"), "text": h.payload.get("text"), "score": h.score} for h in hits]
