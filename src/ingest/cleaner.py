"""
Text Cleaner for LinkedIn Posts

Cleans raw LinkedIn post text by:
- Normalizing whitespace
- Removing artifacts (see more buttons, etc.)
- Fixing encoding issues
- Preserving paragraph structure
"""

import re
from typing import Dict


class LinkedInCleaner:
    """Clean LinkedIn post text while preserving structure."""

    def __init__(self):
        """Initialize cleaner with LinkedIn-specific patterns."""

        # LinkedIn artifacts to remove
        self.artifacts = [
            r"\.\.\.\s*see more",
            r"\.\.\.\s*See More",
            r"see less",
            r"See Less",
            r"\[photo\]",
            r"\[video\]",
            r"\[link\]",
            r"👍\s*\d+",  # Reaction counts
            r"❤️\s*\d+",
            r"💡\s*\d+",
        ]

        # Compile patterns for efficiency
        self.artifact_pattern = re.compile("|".join(self.artifacts), re.IGNORECASE)

    def clean_post(self, text: str) -> str:
        """
        Clean a single LinkedIn post.

        Args:
            text: Raw post text

        Returns:
            Cleaned text
        """
        # Step 1: Remove LinkedIn artifacts
        text = self.artifact_pattern.sub("", text)

        # Step 2: Normalize whitespace
        text = self._normalize_whitespace(text)

        # Step 3: Fix common encoding issues
        text = self._fix_encoding(text)

        # Step 4: Clean up punctuation
        text = self._clean_punctuation(text)

        # Step 5: Final trim
        text = text.strip()

        return text

    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace while preserving paragraph breaks."""
        # Replace multiple spaces with single space
        text = re.sub(r" +", " ", text)

        # Normalize line breaks (keep paragraph structure)
        text = re.sub(r"\n{3,}", "\n\n", text)  # Max 2 newlines (paragraph break)
        text = re.sub(r"\n ", "\n", text)  # Remove space after newline
        text = re.sub(r" \n", "\n", text)  # Remove space before newline

        return text

    def _fix_encoding(self, text: str) -> str:
        """Fix common encoding issues."""
        # Smart quotes
        text = text.replace(
            """, "'")
        text = text.replace(""",
            "'",
        )
        text = text.replace('"', '"')
        text = text.replace('"', '"')

        # Em dash / en dash
        text = text.replace("—", "--")
        text = text.replace("–", "-")

        # Ellipsis
        text = text.replace("…", "...")

        return text

    def _clean_punctuation(self, text: str) -> str:
        """Clean up punctuation issues."""
        # Remove multiple periods (but keep ellipsis)
        text = re.sub(r"\.{4,}", "...", text)

        # Ensure space after period (sentence boundary)
        text = re.sub(r"\.([A-Z])", r". \1", text)

        # Remove space before punctuation
        text = re.sub(r" ([.,!?;:])", r"\1", text)

        return text

    def clean_post_dict(self, post: Dict) -> Dict:
        """
        Clean a post dictionary (with metadata).

        Args:
            post: Post dictionary with 'post_text' key

        Returns:
            Post dictionary with cleaned text
        """
        cleaned_post = post.copy()
        cleaned_post["post_text"] = self.clean_post(post["post_text"])

        # Recalculate word count after cleaning
        cleaned_post["word_count"] = len(cleaned_post["post_text"].split())

        return cleaned_post

    def validate_cleaning(self, original: str, cleaned: str) -> Dict:
        """
        Validate that cleaning didn't damage content.

        Args:
            original: Original text
            cleaned: Cleaned text

        Returns:
            Validation results
        """
        original_words = len(original.split())
        cleaned_words = len(cleaned.split())

        # Check for significant word loss (>5% is suspicious)
        word_loss_pct = ((original_words - cleaned_words) / original_words) * 100

        results = {
            "original_words": original_words,
            "cleaned_words": cleaned_words,
            "word_loss_pct": round(word_loss_pct, 1),
            "passed": word_loss_pct < 5.0,  # Less than 5% loss is OK
            "warnings": [],
        }

        if word_loss_pct > 5.0:
            results["warnings"].append(f"Significant word loss: {word_loss_pct:.1f}%")

        # Check for paragraph structure preservation
        original_paragraphs = original.count("\n\n")
        cleaned_paragraphs = cleaned.count("\n\n")

        if original_paragraphs != cleaned_paragraphs:
            results["warnings"].append(
                f"Paragraph count changed: {original_paragraphs} → {cleaned_paragraphs}"
            )

        return results


# Example usage and testing
if __name__ == "__main__":
    # Test with sample Adam Grant post
    sample_post = """In toxic cultures, being a workaholic is normalized and sacrificing sleep is glorified. The best way to get ahead is to burn out.

In healthy cultures, quality of life is expected and having a life is celebrated. You're encouraged to put your well-being above your work."""

    print("=" * 60)
    print("Text Cleaner - Test")
    print("=" * 60)

    cleaner = LinkedInCleaner()

    print("\n📝 Original Text:")
    print("-" * 60)
    print(sample_post)

    cleaned = cleaner.clean_post(sample_post)

    print("\n✨ Cleaned Text:")
    print("-" * 60)
    print(cleaned)

    validation = cleaner.validate_cleaning(sample_post, cleaned)

    print("\n✅ Validation Results:")
    print("-" * 60)
    print(f"Original words: {validation['original_words']}")
    print(f"Cleaned words: {validation['cleaned_words']}")
    print(f"Word loss: {validation['word_loss_pct']}%")
    print(f"Passed: {validation['passed']}")

    if validation["warnings"]:
        print("\n⚠️  Warnings:")
        for warning in validation["warnings"]:
            print(f"  - {warning}")
    else:
        print("\n✓ No warnings - cleaning successful!")

    print("\n" + "=" * 60)
    print("Note: Adam Grant's posts are already very clean!")
    print("Minimal cleaning needed for this persona.")