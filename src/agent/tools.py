"""
Agent Retrieval and Lookup Tools (A1).
Provides 3 distinct tools:
1. vector_corpus_search: Semantic retrieval over ChromaDB.
2. lookup_clause_by_id: Exact provision lookup by table/regulation name.
3. lookup_proposal_field: Accesses the proposal's own input fields.
"""

import os
import chromadb
from typing import Dict, Any, List
from data_pipeline.embeddings import LocalEmbeddingFunction

DB_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")


class ToolSuite:
    def __init__(self, proposal_dict: Dict[str, Any]):
        self.proposal = proposal_dict
        self.embedder = LocalEmbeddingFunction()
        try:
            self.client = chromadb.PersistentClient(path=DB_DIR)
            self.collection = self.client.get_collection("bangalore_byelaws")
        except Exception:
            self.collection = None

    def vector_corpus_search(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]:
        """Tool 1: Searches the bye-law corpus using local embeddings."""
        if not self.collection:
            return [{"text": "Corpus collection not found. Please run ingest.py.", "metadata": {}}]
        
        query_embedding = self.embedder.embed_query(query)
        res = self.collection.query(query_embeddings=[query_embedding], n_results=n_results)
        
        results = []
        if res and res["documents"]:
            for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
                results.append({"text": doc, "metadata": meta})
        return results

    def lookup_clause_by_id(self, clause_id: str) -> Dict[str, Any]:
        """Tool 2: Fetches a specific table or clause directly by its identifier."""
        if not self.collection:
            return {"text": "", "error": "Index unavailable"}
        
        # Exact match query on metadata
        res = self.collection.get(where={"table_id": clause_id})
        if res and res["documents"]:
            return {"clause_id": clause_id, "text": res["documents"][0], "metadata": res["metadatas"][0]}
        return {"clause_id": clause_id, "text": "Clause not found in corpus"}

    def lookup_proposal_field(self, field_name: str) -> Any:
        """Tool 3: Look up a specific numeric or categorical attribute of the proposal."""
        return self.proposal.get(field_name, None)