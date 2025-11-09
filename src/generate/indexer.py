"""
ChromaDB Indexer for Persona Engine

Builds vector store using ChromaDB (cross-platform alternative to FAISS).

Features:
- Embed chunks using sentence-transformers OR OpenAI embeddings
- Store in ChromaDB with metadata
- Persistent storage per client/persona
"""

import json
from pathlib import Path
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from tqdm import tqdm


class ChromaDBIndexer:
    """Build and manage ChromaDB vector store for persona chunks."""

    def __init__(
        self,
        client_id: str = "client_001",
        persona_id: str = "persona_adam_grant",
        embedding_model: str = "all-MiniLM-L6-v2",
    ):
        """
        Initialize ChromaDB indexer.

        Args:
            client_id: Client identifier
            persona_id: Persona identifier
            embedding_model: Sentence transformer model name
        """
        self.client_id = client_id
        self.persona_id = persona_id
        self.embedding_model = embedding_model

        # Paths
        self.base_path = Path(f"data/clients/{client_id}/{persona_id}")
        self.corpus_path = self.base_path / "corpus.jsonl"
        self.chroma_path = self.base_path / "chroma_db"

        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path=str(self.chroma_path),
            settings=Settings(anonymized_telemetry=False, allow_reset=True),
        )

        # Collection name (one per persona)
        self.collection_name = f"{client_id}_{persona_id}"

        print(f"ðŸ”§ ChromaDB Indexer initialized")
        print(f"   Client: {client_id}")
        print(f"   Persona: {persona_id}")
        print(f"   Embedding model: {embedding_model}")
        print(f"   Storage: {self.chroma_path}")

    def load_corpus(self) -> List[Dict]:
        """
        Load chunks from corpus.jsonl.

        Returns:
            List of chunk dictionaries
        """
        if not self.corpus_path.exists():
            raise FileNotFoundError(f"Corpus not found: {self.corpus_path}")

        chunks = []
        with open(self.corpus_path, "r", encoding="utf-8") as f:
            for line in f:
                chunk = json.loads(line)
                chunks.append(chunk)

        print(f"\nðŸ“¥ Loaded {len(chunks)} chunks from corpus")
        return chunks

    def create_or_get_collection(self):
        """
        Create or retrieve ChromaDB collection.

        Returns:
            ChromaDB collection object
        """
        try:
            # Try to get existing collection
            collection = self.chroma_client.get_collection(
                name=self.collection_name,
                embedding_function=self._get_embedding_function(),
            )
            print(f"\nâœ“ Retrieved existing collection: {self.collection_name}")
            print(f"  Current size: {collection.count()} documents")

        except Exception:
            # Create new collection
            collection = self.chroma_client.create_collection(
                name=self.collection_name,
                embedding_function=self._get_embedding_function(),
                metadata={"description": f"Chunks for {self.persona_id}"},
            )
            print(f"\nâœ“ Created new collection: {self.collection_name}")

        return collection

    def _get_embedding_function(self):
        """
        Get embedding function for ChromaDB.

        ChromaDB supports:
        - sentence_transformers (local)
        - OpenAI (API-based)
        - Custom functions
        """
        try:
            from chromadb.utils import embedding_functions

            # Use sentence-transformers (local, free)
            embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name=self.embedding_model
            )
            print(f"   Using local embeddings: {self.embedding_model}")
            return embedding_fn

        except ImportError:
            print("   âš ï¸  sentence-transformers not available")
            print("   Falling back to default embedding function")
            return None  # ChromaDB will use default

    def index_chunks(self, chunks: List[Dict], batch_size: int = 32) -> None:
        """
        Index chunks into ChromaDB.

        Args:
            chunks: List of chunk dictionaries
            batch_size: Number of chunks to process at once
        """
        print(f"\nðŸ”¨ Indexing {len(chunks)} chunks...")

        # Get or create collection
        collection = self.create_or_get_collection()

        # Prepare data for ChromaDB
        ids = []
        documents = []
        metadatas = []

        for chunk in tqdm(chunks, desc="Preparing chunks"):
            ids.append(chunk["chunk_id"])
            documents.append(chunk["chunk_text"])

            # Metadata (ChromaDB requires flat dict, no nested objects)
            metadata = {
                "post_id": str(chunk["post_id"]),
                "post_date": chunk["post_date"],
                "post_url": chunk["post_url"],
                "chunk_index": chunk["chunk_index"],
                "position": chunk["position"],
                "word_count": chunk["word_count"],
                "char_count": chunk["char_count"],
                "post_reactions": chunk["post_reactions"],
                "post_comments": chunk["post_comments"],
                "post_reposts": chunk["post_reposts"],
            }
            metadatas.append(metadata)

        # Add to collection (ChromaDB handles batching internally)
        try:
            collection.add(ids=ids, documents=documents, metadatas=metadatas)
            print(f"\nâœ“ Successfully indexed {len(chunks)} chunks")
            print(f"  Collection size: {collection.count()} documents")

        except Exception as e:
            print(f"\nâŒ Error during indexing: {e}")
            raise

    def test_retrieval(
        self, query: str = "leadership and culture", top_k: int = 3
    ) -> None:
        """
        Test retrieval with a sample query.

        Args:
            query: Test query string
            top_k: Number of results to retrieve
        """
        print(f"\nðŸ” Testing retrieval with query: '{query}'")
        print("-" * 60)

        collection = self.chroma_client.get_collection(
            name=self.collection_name, embedding_function=self._get_embedding_function()
        )

        results = collection.query(
            query_texts=[query],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        print(f"\nTop {top_k} results:")
        for i, (doc, metadata, distance) in enumerate(
            zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ),
            1,
        ):
            print(f"\n{i}. Similarity: {1 - distance:.3f}")
            print(f"   Chunk ID: {metadata.get('post_id', 'N/A')}")
            print(f"   Position: {metadata.get('position', 'N/A')}")
            print(f"   Text: {doc[:150]}...")

    def get_collection_stats(self) -> Dict:
        """
        Get statistics about the indexed collection.

        Returns:
            Statistics dictionary
        """
        collection = self.chroma_client.get_collection(
            name=self.collection_name, embedding_function=self._get_embedding_function()
        )

        count = collection.count()

        # Get sample to analyze metadata
        sample = collection.get(limit=count, include=["metadatas"])

        stats = {
            "collection_name": self.collection_name,
            "total_documents": count,
            "embedding_model": self.embedding_model,
            "storage_path": str(self.chroma_path),
            "positions": {},
        }

        # Count position distribution
        if sample["metadatas"]:
            positions = [m.get("position", "unknown") for m in sample["metadatas"]]
            stats["positions"] = {pos: positions.count(pos) for pos in set(positions)}

        return stats

    def reset_collection(self) -> None:
        """Delete and recreate collection (useful for re-indexing)."""
        try:
            self.chroma_client.delete_collection(name=self.collection_name)
            print(f"âœ“ Deleted collection: {self.collection_name}")
        except Exception:
            print(f"âš ï¸  Collection doesn't exist: {self.collection_name}")


def main():
    """Run indexing pipeline."""
    print("\n" + "=" * 60)
    print("ðŸš€ CHROMADB INDEXING PIPELINE")
    print("=" * 60)

    # Initialize indexer
    indexer = ChromaDBIndexer(
        client_id="client_001",
        persona_id="persona_adam_grant",
        embedding_model="all-MiniLM-L6-v2",
    )

    # Load corpus
    chunks = indexer.load_corpus()

    # Index chunks
    indexer.index_chunks(chunks)

    # Test retrieval
    indexer.test_retrieval(query="toxic work culture and burnout", top_k=3)

    # Show stats
    print("\n" + "=" * 60)
    print("ðŸ“Š COLLECTION STATISTICS")
    print("=" * 60)
    stats = indexer.get_collection_stats()
    for key, value in stats.items():
        if key != "positions":
            print(f"{key}: {value}")

    print("\nPosition distribution:")
    for pos, count in stats["positions"].items():
        print(f"  {pos}: {count}")

    print("\n" + "=" * 60)
    print("âœ… INDEXING COMPLETE!")
    print("=" * 60)
    print("\nðŸ’¡ Next Step: Build retrieval system and generation pipeline")


if __name__ == "__main__":
    main()
