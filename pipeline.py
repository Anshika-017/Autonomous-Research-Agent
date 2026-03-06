"""
RAG Pipeline using ChromaDB + sentence-transformers
Chunk → Embed → Store → Retrieve
"""
import os
import asyncio
import uuid
from typing import List, Dict
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


CHUNK_SIZE = 600       # characters per chunk
CHUNK_OVERLAP = 100    # overlap between chunks


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Split text into overlapping chunks."""
    if len(text) <= size:
        return [text] if text.strip() else []
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += size - overlap
    return chunks


class RAGPipeline:
    def __init__(self, collection_name: str = "openclaw"):
        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
        model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self.embedder = SentenceTransformer(model_name)

    async def add_documents(self, docs: List[Dict]) -> int:
        """Chunk, embed, and store documents. Returns total chunks added."""
        all_chunks = []
        all_metadatas = []
        all_ids = []

        for doc in docs:
            text = doc.get("text", "")
            source = doc.get("source", "")
            doc_type = doc.get("type", "unknown")

            chunks = chunk_text(text)
            for chunk in chunks:
                all_chunks.append(chunk)
                all_metadatas.append({"source": source, "type": doc_type})
                all_ids.append(str(uuid.uuid4()))

        if not all_chunks:
            return 0

        # Embed in batches of 64
        batch_size = 64
        for i in range(0, len(all_chunks), batch_size):
            batch_texts = all_chunks[i:i+batch_size]
            batch_meta = all_metadatas[i:i+batch_size]
            batch_ids = all_ids[i:i+batch_size]

            embeddings = await asyncio.to_thread(
                self.embedder.encode, batch_texts, show_progress_bar=False
            )
            self.collection.add(
                documents=batch_texts,
                embeddings=embeddings.tolist(),
                metadatas=batch_meta,
                ids=batch_ids,
            )

        return len(all_chunks)

    async def query(self, query_text: str, n_results: int = 5) -> List[str]:
        """Embed query and retrieve top-N relevant chunks."""
        if self.collection.count() == 0:
            return []

        query_embedding = await asyncio.to_thread(
            self.embedder.encode, [query_text], show_progress_bar=False
        )
        results = self.collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=min(n_results, self.collection.count()),
        )
        documents = results.get("documents", [[]])[0]
        return [d for d in documents if d and d.strip()]

    def delete_collection(self):
        """Wipe the collection (for re-runs)."""
        try:
            self.client.delete_collection(self.collection.name)
        except Exception:
            pass
