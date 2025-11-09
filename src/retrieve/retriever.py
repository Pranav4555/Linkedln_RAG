"""
Retriever with MMR Re-ranking

Retrieves relevant chunks using semantic search + MMR for diversity.
Returns top-k chunks with optimal relevance-diversity balance.
"""

import numpy as np
from typing import List, Dict, Any, Tuple
from pathlib import Path
import chromadb
from chromadb.config import Settings


class MMRRetriever:
    """Retriever with Maximal Marginal Relevance (MMR) re-ranking."""

    def __init__(self, client_id: str = "client_001", persona_id: str = "persona_adam_grant",
                 lambda_param: float = 0.6, top_k: int = 5):
        """
        Initialize MMR retriever.

        Args:
            client_id: Client identifier
            persona_id: Persona identifier
            lambda_param: MMR lambda (0.0 = pure diversity, 1.0 = pure relevance)
            top_k: Number of chunks to retrieve
        """
        self.client_id = client_id
        self.persona_id = persona_id
        self.lambda_param = lambda_param
        self.top_k = top_k

        # ChromaDB paths
        self.base_path = Path(f"data/clients/{client_id}/{persona_id}")
        self.chroma_path = self.base_path / "chroma_db"
        self.collection_name = f"{client_id}_{persona_id}"

        # Initialize ChromaDB client
        self.client = None
        self.collection = None

    def connect(self):
        """Connect to ChromaDB collection."""
        if not self.chroma_path.exists():
            raise FileNotFoundError(f"ChromaDB not found: {self.chroma_path}")

        self.client = chromadb.PersistentClient(
            path=str(self.chroma_path),
            settings=Settings(anonymized_telemetry=False)
        )

        self.collection = self.client.get_collection(name=self.collection_name)

    def retrieve(self, query: str) -> List[Dict[str, Any]]:
        """
        Retrieve chunks using MMR re-ranking.

        Args:
            query: Search query string

        Returns:
            List of retrieved chunks with metadata
        """
        if not self.collection:
            self.connect()

        # Get initial candidates (more than we need for MMR)
        n_candidates = min(self.top_k * 3, self.collection.count())

        results = self.collection.query(
            query_texts=[query],
            n_results=n_candidates,
            include=['documents', 'metadatas', 'distances']
        )

        if not results['documents'][0]:
            return []

        # Apply MMR re-ranking
        mmr_results = self._apply_mmr(
            query=query,
            documents=results['documents'][0],
            metadatas=results['metadatas'][0],
            distances=results['distances'][0]
        )

        # Convert to chunk format
        chunks = []
        for doc, metadata in mmr_results:
            chunk = {
                "chunk_id": metadata.get("chunk_id", ""),
                "chunk_text": doc,
                "post_id": metadata.get("post_id", ""),
                "position": metadata.get("position", ""),
                "word_count": metadata.get("word_count", 0),
                "similarity_score": metadata.get("mmr_score", 0.0)
            }
            chunks.append(chunk)

        return chunks[:self.top_k]

    def _apply_mmr(self, query: str, documents: List[str], metadatas: List[Dict],
                   distances: List[float]) -> List[Tuple[str, Dict]]:
        """
        Apply Maximal Marginal Relevance re-ranking.

        MMR balances relevance and diversity:
        score = λ * relevance - (1-λ) * max_similarity_to_selected

        Args:
            query: Original query
            documents: Document texts
            metadatas: Document metadata
            distances: Cosine distances (lower = more similar)

        Returns:
            Re-ranked list of (document, metadata) tuples
        """
        if len(documents) <= self.top_k:
            # Not enough documents for MMR
            return list(zip(documents, metadatas))

        # Convert distances to similarities (higher = more similar)
        similarities = [1 - dist for dist in distances]

        selected = []
        remaining = list(zip(documents, metadatas, similarities))

        for _ in range(min(self.top_k, len(remaining))):
            if not remaining:
                break

            best_score = -float('inf')
            best_idx = 0

            for i, (doc, meta, rel_score) in enumerate(remaining):
                # Calculate MMR score
                relevance = rel_score

                # Diversity penalty (max similarity to already selected)
                if selected:
                    similarities_to_selected = []
                    for sel_doc, sel_meta in selected:
                        # Simple text overlap as diversity measure
                        sim = self._text_similarity(doc, sel_doc)
                        similarities_to_selected.append(sim)

                    max_sim = max(similarities_to_selected) if similarities_to_selected else 0
                    diversity_penalty = max_sim
                else:
                    diversity_penalty = 0

                # MMR formula
                mmr_score = self.lambda_param * relevance - (1 - self.lambda_param) * diversity_penalty

                if mmr_score > best_score:
                    best_score = mmr_score
                    best_idx = i

            # Select best document
            selected_doc, selected_meta, selected_rel = remaining.pop(best_idx)

            # Add MMR score to metadata
            selected_meta = selected_meta.copy()
            selected_meta['mmr_score'] = best_score
            selected_meta['relevance_score'] = selected_rel

            selected.append((selected_doc, selected_meta))

        return selected

    def _text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate simple text similarity (Jaccard similarity of words).

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0-1)
        """
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        if not union:
            return 0.0

        return len(intersection) / len(union)

    def get_retrieval_stats(self) -> Dict[str, Any]:
        """Get retrieval statistics."""
        if not self.collection:
            self.connect()

        return {
            "collection_name": self.collection_name,
            "total_documents": self.collection.count(),
            "lambda_param": self.lambda_param,
            "top_k": self.top_k
        }


# Example usage and testing
if __name__ == "__main__":
    # Test MMR retrieval
    retriever = MMRRetriever(lambda_param=0.6, top_k=5)

    test_query = "leadership and servant leadership"

    print("🔍 MMR Retrieval Test")
    print("=" * 50)
    print(f"Query: '{test_query}'")
    print(f"Lambda: {retriever.lambda_param}, Top-K: {retriever.top_k}")
    print()

    try:
        chunks = retriever.retrieve(test_query)

        print(f"Retrieved {len(chunks)} chunks:")
        print("-" * 50)

        for i, chunk in enumerate(chunks, 1):
            print(f"{i}. Chunk {chunk['chunk_id']} (Position: {chunk['position']})")
            print(f"   MMR Score: {chunk['similarity_score']:.3f}")
            print(f"   Text: {chunk['chunk_text'][:100]}...")
            print()

        stats = retriever.get_retrieval_stats()
        print(f"Collection Stats: {stats}")

    except Exception as e:
        print(f"Error: {e}")
        print("Make sure Phase 1 is complete and ChromaDB is built")