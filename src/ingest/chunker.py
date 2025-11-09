"""
Text Chunker for LinkedIn Posts

Chunks posts using paragraph-level strategy with metadata preservation.

Strategy:
- Primary: Split by paragraphs (Adam Grant uses 2-3 paragraph structure)
- Fallback: If paragraph >80 words, split into sentences
- Overlap: Single sentence overlap between chunks (preserves context)
"""

import re
from typing import List, Dict
from datetime import datetime


class LinkedInChunker:
    """Chunk LinkedIn posts into semantically meaningful pieces."""

    def __init__(self, max_chunk_words: int = 80, overlap_sentences: int = 1):
        """
        Initialize chunker.

        Args:
            max_chunk_words: Max words per chunk before splitting
            overlap_sentences: Number of sentences to overlap between chunks
        """
        self.max_chunk_words = max_chunk_words
        self.overlap_sentences = overlap_sentences

    def chunk_post(self, post: Dict) -> List[Dict]:
        """
        Chunk a single post into smaller pieces.

        Args:
            post: Post dictionary with metadata

        Returns:
            List of chunk dictionaries
        """
        text = post["post_text"]

        # Step 1: Split by paragraphs (Adam Grant's natural structure)
        paragraphs = self._split_paragraphs(text)

        chunks = []
        chunk_position = 0

        for para_idx, paragraph in enumerate(paragraphs):
            word_count = len(paragraph.split())

            # If paragraph is short enough, keep as single chunk
            if word_count <= self.max_chunk_words:
                chunk = self._create_chunk(
                    text=paragraph,
                    post=post,
                    chunk_idx=chunk_position,
                    position=self._get_position(para_idx, len(paragraphs)),
                )
                chunks.append(chunk)
                chunk_position += 1

            else:
                # Paragraph too long - split into sentences with overlap
                sub_chunks = self._split_long_paragraph(paragraph, post, chunk_position)
                chunks.extend(sub_chunks)
                chunk_position += len(sub_chunks)

        return chunks

    def _split_paragraphs(self, text: str) -> List[str]:
        """Split text by paragraph breaks."""
        paragraphs = text.split("\n\n")
        return [p.strip() for p in paragraphs if p.strip()]

    def _split_long_paragraph(
        self, paragraph: str, post: Dict, start_idx: int
    ) -> List[Dict]:
        """
        Split a long paragraph into sentence-based chunks with overlap.

        Args:
            paragraph: Long paragraph text
            post: Original post metadata
            start_idx: Starting chunk index

        Returns:
            List of chunk dictionaries
        """
        # Split into sentences
        sentences = self._split_sentences(paragraph)

        chunks = []
        i = 0
        chunk_idx = start_idx

        while i < len(sentences):
            # Take 3 sentences (or remaining)
            window_size = min(3, len(sentences) - i)
            chunk_sentences = sentences[i : i + window_size]
            chunk_text = " ".join(chunk_sentences)

            chunk = self._create_chunk(
                text=chunk_text,
                post=post,
                chunk_idx=chunk_idx,
                position="middle",  # Long paragraphs are typically middle content
            )
            chunks.append(chunk)

            # Move forward by (window_size - overlap)
            i += max(1, window_size - self.overlap_sentences)
            chunk_idx += 1

        return chunks

    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.

        Simple sentence splitter (good enough for clean LinkedIn posts).
        """
        # Split on period, exclamation, question mark followed by space/end
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return [s.strip() for s in sentences if s.strip()]

    def _create_chunk(
        self, text: str, post: Dict, chunk_idx: int, position: str
    ) -> Dict:
        """
        Create a chunk dictionary with full metadata.

        Args:
            text: Chunk text
            post: Original post metadata
            chunk_idx: Chunk index within post
            position: Position in post (start/middle/end)

        Returns:
            Chunk dictionary
        """
        return {
            "chunk_id": f"post_{post['post_id']:03d}_chunk_{chunk_idx:03d}",
            "post_id": post["post_id"],
            "post_date": post["post_date"],
            "post_url": post["post_url"],
            "chunk_text": text,
            "chunk_index": chunk_idx,
            "position": position,
            "word_count": len(text.split()),
            "char_count": len(text),
            "created_at": datetime.now().isoformat(),
            # Engagement metrics (inherited from post)
            "post_reactions": post["reactions"],
            "post_comments": post["comments"],
            "post_reposts": post["reposts"],
        }

    def _get_position(self, para_idx: int, total_paras: int) -> str:
        """
        Determine chunk position in post.

        Args:
            para_idx: Paragraph index (0-based)
            total_paras: Total number of paragraphs

        Returns:
            Position string: 'start', 'middle', or 'end'
        """
        if total_paras == 1:
            return "single"
        elif para_idx == 0:
            return "start"
        elif para_idx == total_paras - 1:
            return "end"
        else:
            return "middle"

    def chunk_corpus(self, posts: List[Dict]) -> List[Dict]:
        """
        Chunk entire corpus of posts.

        Args:
            posts: List of post dictionaries

        Returns:
            List of all chunks
        """
        all_chunks = []

        for post in posts:
            chunks = self.chunk_post(post)
            all_chunks.extend(chunks)

        return all_chunks

    def get_corpus_stats(self, chunks: List[Dict]) -> Dict:
        """
        Calculate statistics for chunked corpus.

        Args:
            chunks: List of chunk dictionaries

        Returns:
            Statistics dictionary
        """
        total_words = sum(c["word_count"] for c in chunks)

        stats = {
            "total_chunks": len(chunks),
            "total_words": total_words,
            "avg_words_per_chunk": round(total_words / len(chunks), 1),
            "min_words": min(c["word_count"] for c in chunks),
            "max_words": max(c["word_count"] for c in chunks),
            "position_distribution": {
                "start": sum(1 for c in chunks if c["position"] == "start"),
                "middle": sum(1 for c in chunks if c["position"] == "middle"),
                "end": sum(1 for c in chunks if c["position"] == "end"),
                "single": sum(1 for c in chunks if c["position"] == "single"),
            },
        }

        return stats


# Example usage and testing
if __name__ == "__main__":
    # Test with sample Adam Grant post
    sample_post = {
        "post_id": 1,
        "post_text": """In toxic cultures, being a workaholic is normalized and sacrificing sleep is glorified. The best way to get ahead is to burn out.

In healthy cultures, quality of life is expected and having a life is celebrated. You're encouraged to put your well-being above your work.""",
        "post_date": "2025-11-08",
        "post_url": "https://www.linkedin.com/in/adammgrant/",
        "reactions": 1388,
        "comments": 51,
        "reposts": 85,
        "word_count": 50,
    }

    print("=" * 60)
    print("Text Chunker - Test")
    print("=" * 60)

    chunker = LinkedInChunker(max_chunk_words=80)

    print("\n📝 Original Post:")
    print("-" * 60)
    print(sample_post["post_text"])
    print(f"\nWord count: {sample_post['word_count']}")

    chunks = chunker.chunk_post(sample_post)

    print(f"\n✂️  Generated {len(chunks)} chunks:")
    print("-" * 60)

    for i, chunk in enumerate(chunks, 1):
        print(f"\nChunk {i}:")
        print(f"  ID: {chunk['chunk_id']}")
        print(f"  Position: {chunk['position']}")
        print(f"  Words: {chunk['word_count']}")
        print(f"  Text: {chunk['chunk_text'][:100]}...")

    print("\n" + "=" * 60)
    print("✓ Chunking Strategy:")
    print("  - Split by paragraphs (Adam Grant uses 2-3 paragraph structure)")
    print("  - Each paragraph becomes a chunk (all under 80 words)")
    print("  - Preserves rhetorical flow and contrast structure")