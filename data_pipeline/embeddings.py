
"""
Local Sentence-Transformers Embedding Service (L1, Section 12).
Runs all-MiniLM-L6-v2 locally to avoid external API embedding costs.
"""

from typing import List
from sentence_transformers import SentenceTransformer


class LocalEmbeddingFunction:

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=False
        )
        return embeddings.tolist()

    def embed_query(self, text: str) -> List[float]:
        embedding = self.model.encode(
            [text],
            convert_to_numpy=True,
            show_progress_bar=False
        )
        return embedding[0].tolist()

    # ChromaDB compatible interface
    def __call__(self, input: List[str]) -> List[List[float]]:
        return self.embed_documents(input)
