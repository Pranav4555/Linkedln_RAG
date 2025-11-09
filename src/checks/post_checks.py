"""
Post-Generation Checks

Validates generated posts against rubric and quality requirements.
Includes plagiarism detection and style compliance checks.
"""

import re
from typing import Dict, List, Any
from difflib import SequenceMatcher


class PostChecker:
    """Validates generated LinkedIn posts."""

    def __init__(self):
        """Initialize checker with validation rules."""
        # Rubric requirements
        self.min_words = 120
        self.max_words = 220
        self.max_hashtags = 4

        # Banned elements
        self.banned_phrases = [
            "think outside the box",
            "disruptive innovation",
            "game-changing",
            "revolutionary",
            "cutting-edge",
            "next-level",
            "world-class",
            "best in class",
            "industry-leading"
        ]

    def check_post(self, post_text: str, retrieved_chunks: List[Dict] = None) -> Dict[str, Any]:
        """
        Run all validation checks on a generated post.

        Args:
            post_text: Generated post text
            retrieved_chunks: Retrieved chunks for plagiarism check

        Returns:
            Validation results dictionary
        """
        results = {
            "overall_pass": True,
            "checks": {},
            "issues": [],
            "suggestions": []
        }

        # Run individual checks
        checks = [
            ("word_count", self._check_word_count(post_text)),
            ("first_person", self._check_first_person(post_text)),
            ("hashtags", self._check_hashtags(post_text)),
            ("emojis", self._check_emojis(post_text)),
            ("banned_phrases", self._check_banned_phrases(post_text)),
            ("structure", self._check_structure(post_text)),
        ]

        if retrieved_chunks:
            checks.append(("plagiarism", self._check_plagiarism(post_text, retrieved_chunks)))

        # Process results
        for check_name, check_result in checks:
            results["checks"][check_name] = check_result
            if not check_result["pass"]:
                results["overall_pass"] = False
                results["issues"].extend(check_result.get("issues", []))
                results["suggestions"].extend(check_result.get("suggestions", []))

        return results

    def _check_word_count(self, text: str) -> Dict[str, Any]:
        """Check word count requirements."""
        word_count = len(text.split())

        if self.min_words <= word_count <= self.max_words:
            return {"pass": True, "word_count": word_count}
        else:
            issues = []
            suggestions = []

            if word_count < self.min_words:
                issues.append(f"Too short: {word_count} words (minimum {self.min_words})")
                suggestions.append(f"Add {self.min_words - word_count} more words with examples or insights")
            else:
                issues.append(f"Too long: {word_count} words (maximum {self.max_words})")
                suggestions.append(f"Remove {word_count - self.max_words} words by condensing examples")

            return {
                "pass": False,
                "word_count": word_count,
                "issues": issues,
                "suggestions": suggestions
            }

    def _check_first_person(self, text: str) -> Dict[str, Any]:
        """Check if post is written in first person."""
        first_person_indicators = ['i', 'my', 'me', 'we', 'our', 'us', 'i\'m', 'i\'ve', 'we\'re']

        words = text.lower().split()
        has_first_person = any(word in first_person_indicators for word in words)

        if has_first_person:
            return {"pass": True, "has_first_person": True}
        else:
            return {
                "pass": False,
                "has_first_person": False,
                "issues": ["Post not written in first person"],
                "suggestions": ["Rewrite using 'I' or 'we' instead of third person"]
            }

    def _check_hashtags(self, text: str) -> Dict[str, Any]:
        """Check hashtag count."""
        hashtags = re.findall(r'#\w+', text)
        count = len(hashtags)

        if count <= self.max_hashtags:
            return {"pass": True, "hashtag_count": count, "hashtags": hashtags}
        else:
            return {
                "pass": False,
                "hashtag_count": count,
                "hashtags": hashtags,
                "issues": [f"Too many hashtags: {count} (maximum {self.max_hashtags})"],
                "suggestions": [f"Remove {count - self.max_hashtags} hashtags"]
            }

    def _check_emojis(self, text: str) -> Dict[str, Any]:
        """Check for emojis and special characters."""
        # Check for emoji ranges
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # emoticons
            "\U0001F300-\U0001F5FF"  # symbols & pictographs
            "\U0001F680-\U0001F6FF"  # transport & map symbols
            "\U0001F1E0-\U0001F1FF"  # flags (iOS)
            "\U00002700-\U000027BF"  # dingbats
            "\U0001f926-\U0001f937"  # gestures
            "\U00010000-\U0010ffff"  # other unicode
            "\u2640-\u2642"  # gender symbols
            "\u2600-\u2B55"  # misc symbols
            "\u200d"  # zero width joiner
            "\u23cf"  # eject symbol
            "\u23e9"  # fast forward
            "\u231a"  # watch
            "\ufe0f"  # variation selector
            "\u3030"  # wavy dash
            "]+",
            flags=re.UNICODE
        )

        has_emojis = bool(emoji_pattern.search(text))

        if not has_emojis:
            return {"pass": True, "has_emojis": False}
        else:
            return {
                "pass": False,
                "has_emojis": True,
                "issues": ["Post contains emojis"],
                "suggestions": ["Remove all emojis - LinkedIn posts should be text-only"]
            }

    def _check_banned_phrases(self, text: str) -> Dict[str, Any]:
        """Check for banned corporate buzzwords."""
        text_lower = text.lower()
        found_phrases = []

        for phrase in self.banned_phrases:
            if phrase in text_lower:
                found_phrases.append(phrase)

        if not found_phrases:
            return {"pass": True, "banned_phrases_found": []}
        else:
            return {
                "pass": False,
                "banned_phrases_found": found_phrases,
                "issues": [f"Contains banned phrases: {', '.join(found_phrases)}"],
                "suggestions": ["Replace buzzwords with more authentic language"]
            }

    def _check_structure(self, text: str) -> Dict[str, Any]:
        """Check post structure (hook, insight, example, reflection)."""
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

        issues = []
        suggestions = []

        # Check paragraph count (Adam Grant typically uses 2-3)
        if len(paragraphs) < 2:
            issues.append("Post should have at least 2 paragraphs")
            suggestions.append("Add a second paragraph with examples or insights")

        # Check for question/hook in first paragraph
        first_para = paragraphs[0] if paragraphs else ""
        has_hook = '?' in first_para or any(word in first_para.lower() for word in ['what', 'why', 'how', 'when'])

        if not has_hook:
            suggestions.append("Consider starting with a question or contrarian statement")

        # Basic structure check passed if we have paragraphs
        structure_ok = len(paragraphs) >= 2

        return {
            "pass": structure_ok,
            "paragraph_count": len(paragraphs),
            "has_hook": has_hook,
            "issues": issues if not structure_ok else [],
            "suggestions": suggestions
        }

    def _check_plagiarism(self, text: str, retrieved_chunks: List[Dict],
                         window_size: int = 25) -> Dict[str, Any]:
        """
        Check for plagiarism against retrieved chunks.

        Args:
            text: Generated post text
            retrieved_chunks: Retrieved style chunks
            window_size: Word window for plagiarism detection

        Returns:
            Plagiarism check results
        """
        text_words = text.lower().split()
        max_similarity = 0.0
        suspicious_phrases = []

        for chunk in retrieved_chunks:
            chunk_text = chunk.get('chunk_text', '').lower()
            chunk_words = chunk_text.split()

            # Check sliding windows
            for i in range(len(text_words) - window_size + 1):
                window = text_words[i:i + window_size]

                # Compare against chunk
                for j in range(len(chunk_words) - window_size + 1):
                    chunk_window = chunk_words[j:j + window_size]

                    # Calculate similarity
                    similarity = SequenceMatcher(None, window, chunk_window).ratio()
                    if similarity > max_similarity:
                        max_similarity = similarity

                    # Flag high similarity
                    if similarity > 0.8:  # 80% similar
                        phrase = ' '.join(window)
                        suspicious_phrases.append({
                            "phrase": phrase,
                            "similarity": similarity,
                            "chunk_id": chunk.get('chunk_id', 'unknown')
                        })

        # Determine pass/fail
        plagiarism_threshold = 0.9  # Very strict
        has_plagiarism = max_similarity > plagiarism_threshold

        result = {
            "pass": not has_plagiarism,
            "max_similarity": max_similarity,
            "suspicious_phrases": suspicious_phrases[:3]  # Top 3
        }

        if has_plagiarism:
            result["issues"] = [f"Potential plagiarism detected (similarity: {max_similarity:.2f})"]
            result["suggestions"] = ["Rephrase content to be more original"]

        return result


# Example usage
if __name__ == "__main__":
    checker = PostChecker()

    # Test post
    test_post = """In toxic cultures, being a workaholic is normalized and sacrificing sleep is glorified. The best way to get ahead is to burn out.

In healthy cultures, quality of life is expected and having a life is celebrated. You're encouraged to put your well-being above your work.

#leadership #workculture"""

    results = checker.check_post(test_post)

    print("🔍 Post Validation Test")
    print("=" * 50)
    print(f"Overall Pass: {results['overall_pass']}")
    print(f"Word Count: {results['checks']['word_count']['word_count']}")
    print()
    print("Check Results:")
    for check_name, check_result in results['checks'].items():
        status = "✅" if check_result['pass'] else "❌"
        print(f"  {status} {check_name}")

    if results['issues']:
        print()
        print("Issues Found:")
        for issue in results['issues']:
            print(f"  - {issue}")

    if results['suggestions']:
        print()
        print("Suggestions:")
        for suggestion in results['suggestions']:
            print(f"  - {suggestion}")