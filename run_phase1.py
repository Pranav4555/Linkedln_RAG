"""
Run Complete Phase 1: Data Collection & Indexing

This master script runs all Phase 1 steps in sequence:
1. Save raw posts
2. Process corpus (clean + chunk + deduplicate)
3. Build ChromaDB vector index
4. Test semantic retrieval

Usage:
    python run_phase1.py
"""

import sys
from pathlib import Path

# Ensure we can import from project root
sys.path.insert(0, str(Path(__file__).parent))

# Import our scripts
from data.clients.client_001.persona_adam_grant.raw.save_raw_posts import save_raw_posts, ADAM_GRANT_POSTS
from src.ingest.cleaner import LinkedInCleaner
from src.ingest.chunker import LinkedInChunker
from src.generate.indexer import ChromaDBIndexer


def print_header(title: str):
    """Print formatted section header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def run_phase1_complete():
    """Execute complete Phase 1 pipeline."""

    CLIENT_ID = "client_001"
    PERSONA_ID = "persona_adam_grant"

    print_header("🚀 PHASE 1: DATA COLLECTION & INDEXING")

    # ============================================
    # STEP 1: Save Raw Posts
    # ============================================
    print_header("STEP 1: Save Raw Posts")

    try:
        save_raw_posts(
            posts=ADAM_GRANT_POSTS,
            client_id=CLIENT_ID,
            persona_id=PERSONA_ID
        )
        print("✅ Step 1 Complete: Raw posts saved")
    except Exception as e:
        print(f"❌ Step 1 Failed: {e}")
        return False

    # ============================================
    # STEP 2: Process Corpus (Clean + Chunk + Deduplicate)
    # ============================================
    print_header("STEP 2: Process Corpus (Clean + Chunk + Deduplicate)")

    try:
        # Initialize components
        cleaner = LinkedInCleaner()
        chunker = LinkedInChunker(max_chunk_words=80, overlap_sentences=1)

        # Load raw posts
        from pathlib import Path
        import json
        raw_path = Path(f"data/clients/{CLIENT_ID}/{PERSONA_ID}/raw")
        posts = []
        for json_file in sorted(raw_path.glob("post_*.json")):
            with open(json_file, 'r', encoding='utf-8') as f:
                posts.append(json.load(f))

        # Clean posts
        cleaned_posts = []
        for post in posts:
            cleaned = cleaner.clean_post_dict(post)
            cleaned_posts.append(cleaned)

        # Chunk posts
        chunks = chunker.chunk_corpus(cleaned_posts)

        # Simple deduplication
        seen_texts = set()
        unique_chunks = []
        for chunk in chunks:
            text_normalized = chunk['chunk_text'].lower().strip()
            if text_normalized not in seen_texts:
                seen_texts.add(text_normalized)
                unique_chunks.append(chunk)

        # Save corpus
        corpus_path = Path(f"data/clients/{CLIENT_ID}/{PERSONA_ID}/corpus.jsonl")
        with open(corpus_path, 'w', encoding='utf-8') as f:
            for chunk in unique_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')

        print(f"✅ Step 2 Complete: {len(unique_chunks)} chunks created and saved")
    except Exception as e:
        print(f"❌ Step 2 Failed: {e}")
        return False

    # ============================================
    # STEP 3: Build ChromaDB Index
    # ============================================
    print_header("STEP 3: Build ChromaDB Vector Index")

    try:
        indexer = ChromaDBIndexer(
            client_id=CLIENT_ID,
            persona_id=PERSONA_ID,
            embedding_model="all-MiniLM-L6-v2"
        )

        # Load and index
        corpus_chunks = indexer.load_corpus()
        indexer.index_chunks(corpus_chunks)

        print("✅ Step 3 Complete: ChromaDB index built")
    except Exception as e:
        print(f"❌ Step 3 Failed: {e}")
        print("\nTroubleshooting:")
        print("- Make sure sentence-transformers is installed:")
        print("  pip install sentence-transformers")
        print("- Or use OpenAI embeddings (see indexer.py)")
        return False

    # ============================================
    # STEP 4: Test Retrieval
    # ============================================
    print_header("STEP 4: Test Retrieval")

    try:
        # Test with multiple queries
        test_queries = [
            "toxic work culture and burnout",
            "leadership and servant leadership",
            "judging people by actions"
        ]

        for query in test_queries:
            print(f"\n🔍 Query: '{query}'")
            print("-" * 60)
            indexer.test_retrieval(query, top_k=2)

        print("\n✅ Step 4 Complete: Retrieval tested successfully")
    except Exception as e:
        print(f"❌ Step 4 Failed: {e}")
        return False

    # ============================================
    # Summary
    # ============================================
    print_header("📊 PHASE 1 SUMMARY")

    stats = indexer.get_collection_stats()

    print("✅ All steps completed successfully!\n")
    print(f"📁 Data Location: data/clients/{CLIENT_ID}/{PERSONA_ID}/")
    print(f"   ├── raw/                  ({len(ADAM_GRANT_POSTS)} posts)")
    print(f"   ├── corpus.jsonl          ({stats['total_documents']} chunks)")
    print(f"   ├── corpus_metadata.json  (provenance)")
    print(f"   └── chroma_db/            (vector store)")

    print(f"\n📊 Corpus Statistics:")
    print(f"   Total posts: {len(ADAM_GRANT_POSTS)}")
    print(f"   Total chunks: {stats['total_documents']}")
    print(f"   Embedding model: {stats['embedding_model']}")

    print(f"\n📍 Chunk Position Distribution:")
    for position, count in stats['positions'].items():
        print(f"   {position}: {count} chunks")

    print_header("🎯 NEXT STEPS")

    print("Phase 1 is complete! You now have:")
    print("  ✅ Raw LinkedIn posts saved")
    print("  ✅ Text cleaned and chunked")
    print("  ✅ Vector embeddings created")
    print("  ✅ ChromaDB index built and tested")

    print_header("🎯 NEXT STEPS")

    print("Phase 1 is complete! You now have:")
    print("  ✅ Raw LinkedIn posts saved")
    print("  ✅ Text cleaned and chunked")
    print("  ✅ Vector embeddings created")
    print("  ✅ ChromaDB index built and tested")

    print("\nReady for Live Demo!")
    print("  → Run: streamlit run ui/app.py")
    print("  → Generate authentic LinkedIn posts")
    print("  → See RAG system in action")

    print("\n" + "=" * 70 + "\n")

    return True


def main():
    """Main execution."""
    success = run_phase1_complete()

    if success:
        print("🎉 Phase 1 completed successfully!")
        print("\nYou can now run the live demo!")
        print("Run: streamlit run ui/app.py")
    else:
        print("⚠️  Phase 1 completed with errors")
        print("Please check the error messages above and fix before proceeding")

    return 0 if success else 1


if __name__ == "__main__":
    exit(main())