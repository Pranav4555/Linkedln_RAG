"""
Query Builder for RAG System

Builds semantic search queries from user inputs and persona context.
Combines topic bullets with persona-specific style keywords.
"""

from typing import List, Dict, Any
import re


class QueryBuilder:
    """Builds optimized queries for semantic retrieval."""

    def __init__(self, client_id: str = "client_001", persona_id: str = "persona_adam_grant"):
        """
        Initialize query builder.

        Args:
            client_id: Client identifier
            persona_id: Persona identifier
        """
        self.client_id = client_id
        self.persona_id = persona_id

        # Persona-specific keywords (expandable)
        self.persona_keywords = {
            "persona_adam_grant": [
                "leadership", "psychology", "organizational behavior",
                "work culture", "decision making", "emotional intelligence",
                "team dynamics", "motivation", "change management",
                "toxic cultures", "healthy cultures", "workaholic",
                "well-being", "success", "failure", "learning"
            ]
        }

    def build_query(self, user_bullets: List[str], persona_context: Dict = None) -> str:
        """
        Build semantic search query from user inputs.

        Args:
            user_bullets: List of topic bullet points
            persona_context: Optional persona memory/context

        Returns:
            Optimized query string for semantic search
        """
        # Extract key topics from bullets
        topics = self._extract_topics(user_bullets)

        # Add persona-specific style keywords
        style_keywords = self._get_persona_keywords()

        # Add memory-based keywords if available
        memory_keywords = []
        if persona_context and 'recurring_themes' in persona_context:
            memory_keywords = persona_context['recurring_themes'][:3]  # Top 3

        # Combine and deduplicate
        all_keywords = topics + style_keywords + memory_keywords
        unique_keywords = list(set(all_keywords))

        # Build query string
        query = self._construct_query_string(unique_keywords, user_bullets)

        return query

    def _extract_topics(self, bullets: List[str]) -> List[str]:
        """Extract key topics from user bullet points."""
        topics = []

        for bullet in bullets:
            # Clean and tokenize
            clean_bullet = re.sub(r'[^\w\s]', '', bullet.lower())
            words = clean_bullet.split()

            # Extract meaningful keywords (skip common words)
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those'}

            keywords = [word for word in words if len(word) > 3 and word not in stop_words]
            topics.extend(keywords[:3])  # Max 3 per bullet

        return list(set(topics))  # Deduplicate

    def _get_persona_keywords(self) -> List[str]:
        """Get persona-specific style keywords."""
        return self.persona_keywords.get(self.persona_id, [])

    def _construct_query_string(self, keywords: List[str], original_bullets: List[str]) -> str:
        """
        Construct final query string.

        Strategy: Combine top keywords with original bullet context
        """
        # Take top 5-7 keywords
        top_keywords = keywords[:7]

        # Add original bullet context (first bullet as base)
        base_context = original_bullets[0] if original_bullets else ""

        # Construct query
        query_parts = []

        # Add base context
        if base_context:
            query_parts.append(base_context)

        # Add relevant keywords
        if top_keywords:
            keyword_string = " ".join(top_keywords)
            query_parts.append(keyword_string)

        # Join with semantic connectors
        query = " ".join(query_parts)

        return query.strip()

    def get_query_metadata(self, query: str, user_bullets: List[str]) -> Dict[str, Any]:
        """
        Get metadata about query construction for transparency.

        Args:
            query: Built query string
            user_bullets: Original user inputs

        Returns:
            Metadata dictionary
        """
        return {
            "query": query,
            "user_bullets": user_bullets,
            "query_length": len(query.split()),
            "persona_used": self.persona_id,
            "construction_method": "semantic_combination"
        }


# Example usage
if __name__ == "__main__":
    # Test query building
    builder = QueryBuilder()

    test_bullets = [
        "How to build psychological safety in remote teams",
        "Importance of feedback culture",
        "Managing team dynamics during change"
    ]

    query = builder.build_query(test_bullets)
    metadata = builder.get_query_metadata(query, test_bullets)

    print("🔍 Query Building Test")
    print("=" * 50)
    print(f"User Bullets: {test_bullets}")
    print(f"Generated Query: '{query}'")
    print(f"Query Metadata: {metadata}")