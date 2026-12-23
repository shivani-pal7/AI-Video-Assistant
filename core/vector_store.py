import uuid
from typing import List

from fastembed import TextEmbedding
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Small ONNX model (~130 MB). Free, no API key, no torch.
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

# Kept only so old imports (from core.vector_store import CHROMA_DIR ...) don't break.
CHROMA_DIR = "vector_db"
COLLECTION_NAME = "meeting_transcript"

# Most recently built store (used by load_vector_store)
_last_store = None
_embeddings = None


class FastEmbedDirect(Embeddings):
    """Uses fastembed directly (no LangChain wrapper / version check)."""

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self.model = TextEmbedding(model_name=model_name)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [vec.tolist() for vec in self.model.embed(list(texts))]

    def embed_query(self, text: str) -> List[float]:
        return next(iter(self.model.embed([text]))).tolist()


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = FastEmbedDirect()
    return _embeddings


def build_vector_store(transcript: str) -> Chroma:
    global _last_store
    print("Building vector Store")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
    )
    chunks = splitter.split_text(transcript)

    docs = [
        Document(page_content=chunk, metadata={"chunk_index": i})
        for i, chunk in enumerate(chunks)
    ]

    # In-memory store with a unique collection name per video,
    # so different videos never mix with each other.
    vector_store = Chroma.from_documents(
        documents=docs,
        embedding=get_embeddings(),
        collection_name=f"transcript_{uuid.uuid4().hex[:12]}",
    )

    _last_store = vector_store
    return vector_store


def load_vector_store() -> Chroma:
    """Returns the store built most recently in this process."""
    if _last_store is None:
        raise RuntimeError("No vector store built yet. Process a video first.")
    return _last_store


def get_retriever(vector_store: Chroma, k: int = 4):
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k},
    )
