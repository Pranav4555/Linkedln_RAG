"""
Memory Manager for Persona Patterns

Manages persona-specific memory including themes, hashtags,
banned phrases, and prior outputs for style consistency.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


class MemoryManager:
    """Manages persona memory for style consistency."""

    def __init__(self, client_id: str = "client_001", persona_id: str = "persona_adam_grant"):
        """
        Initialize memory manager.

        Args:
            client_id: Client identifier
            persona_id: Persona identifier
        """
        self.client_id = client_id
        self.persona_id = persona_id

        # Memory file path
        self.base_path = Path(f"data/clients/{client_id}/{persona_id}")
        self.memory_path = self.base_path / "memory.json"

        # Load or initialize memory
        self.memory = self._load_memory()

    def _load_memory(self) -> Dict[str, Any]:
        """Load memory from file or create default."""
        if self.memory_path.exists():
            try:
                with open(self.memory_path, 'r') as f:
                    return json.load(f)
            except:
                pass

        # Default memory structure
        return {
            "persona_id": self.persona_id,
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "recurring_themes": [
                "leadership", "psychology", "work culture",
                "decision making", "emotional intelligence"
            ],
            "preferred_hashtags": [
                "#leadership", "#psychology", "#workplace",
                "#emotionalintelligence", "#decisionmaking"
            ],
            "banned_phrases": [
                "think outside the box",
                "disruptive innovation",
                "game-changing",
                "revolutionary"
            ],
            "voice_characteristics": {
                "tone": "direct, research-informed, contrarian",
                "structure": "Hook → Insight → Example → Reflection",
                "avg_paragraphs": 2,
                "avg_words": 150
            },
            "prior_outputs": [],
            "style_patterns": {
                "starts_with_question": 0.6,
                "uses_data": 0.8,
                "contrarian_statements": 0.7,
                "personal_anecdotes": 0.3
            }
        }

    def save_memory(self):
        """Save memory to file."""
        self.memory["last_updated"] = datetime.now().isoformat()

        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.memory_path, 'w') as f:
            json.dump(self.memory, f, indent=2, ensure_ascii=False)

    def add_output(self, post_text: str, topics: List[str] = None,
                  performance_score: float = None):
        """
        Add a generated output to memory for learning.

        Args:
            post_text: Generated post text
            topics: Topics covered
            performance_score: Quality score (0-1)
        """
        output_record = {
            "timestamp": datetime.now().isoformat(),
            "post_text": post_text,
            "word_count": len(post_text.split()),
            "topics": topics or [],
            "performance_score": performance_score,
            "hashtags_used": self._extract_hashtags(post_text)
        }

        self.memory["prior_outputs"].append(output_record)

        # Keep only last 10 outputs
        if len(self.memory["prior_outputs"]) > 10:
            self.memory["prior_outputs"] = self.memory["prior_outputs"][-10:]

        # Update patterns
        self._update_patterns(post_text)

        self.save_memory()

    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text."""
        import re
        return re.findall(r'#\w+', text)

    def _update_patterns(self, post_text: str):
        """Update style patterns based on new output."""
        patterns = self.memory["style_patterns"]

        # Update question starts
        if "starts_with_question" not in patterns:
            patterns["starts_with_question"] = 0.6  # Default value

        if post_text.strip().startswith(('What', 'Why', 'How', 'When')):
            patterns["starts_with_question"] = self._update_average(
                patterns["starts_with_question"], 1.0, len(self.memory["prior_outputs"])
            )
        else:
            patterns["starts_with_question"] = self._update_average(
                patterns["starts_with_question"], 0.0, len(self.memory["prior_outputs"])
            )

        # Update data usage (rough heuristic)
        if "uses_data" not in patterns:
            patterns["uses_data"] = 0.8  # Default value

        data_indicators = ['study', 'research', 'found', 'data', 'percent', '%']
        has_data = any(word in post_text.lower() for word in data_indicators)
        patterns["uses_data"] = self._update_average(
            patterns["uses_data"], 1.0 if has_data else 0.0, len(self.memory["prior_outputs"])
        )

    def _update_average(self, current_avg: float, new_value: float, n: int) -> float:
        """Update running average."""
        return round((current_avg * (n - 1) + new_value) / n, 2)

    def get_context_for_prompt(self) -> Dict[str, Any]:
        """
        Get memory context for prompt building.

        Returns:
            Context dictionary for prompt assembly
        """
        return {
            "recurring_themes": self.memory.get("recurring_themes", []),
            "preferred_hashtags": self.memory.get("preferred_hashtags", []),
            "banned_phrases": self.memory.get("banned_phrases", []),
            "voice_characteristics": self.memory.get("voice_characteristics", {}),
            "recent_outputs": self.memory.get("prior_outputs", [])[-3:],  # Last 3
            "style_patterns": self.memory.get("style_patterns", {})
        }

    def update_themes(self, new_themes: List[str]):
        """Add new recurring themes."""
        current = set(self.memory["recurring_themes"])
        current.update(new_themes)
        self.memory["recurring_themes"] = list(current)
        self.save_memory()

    def add_banned_phrase(self, phrase: str):
        """Add a banned phrase."""
        if phrase not in self.memory["banned_phrases"]:
            self.memory["banned_phrases"].append(phrase)
            self.save_memory()

    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        outputs = self.memory.get("prior_outputs", [])

        return {
            "total_outputs": len(outputs),
            "avg_word_count": round(sum(o.get("word_count", 0) for o in outputs) / max(len(outputs), 1)),
            "avg_performance": round(sum(o.get("performance_score", 0) for o in outputs) / max(len(outputs), 1), 2),
            "themes_count": len(self.memory.get("recurring_themes", [])),
            "banned_phrases_count": len(self.memory.get("banned_phrases", [])),
            "preferred_hashtags_count": len(self.memory.get("preferred_hashtags", []))
        }


# Example usage
if __name__ == "__main__":
    # Test memory management
    memory = MemoryManager()

    print("🧠 Memory Manager Test")
    print("=" * 50)

    # Show current memory
    stats = memory.get_memory_stats()
    print(f"Memory Stats: {stats}")
    print()

    context = memory.get_context_for_prompt()
    print("Prompt Context:")
    print(f"  Themes: {context['recurring_themes'][:3]}...")
    print(f"  Hashtags: {context['preferred_hashtags'][:3]}...")
    print(f"  Banned: {context['banned_phrases'][:2]}...")
    print()

    # Add a test output
    test_post = """What if the best leaders aren't the ones who talk the most?

Research shows that in team meetings, the most competent people often speak less. They listen first, then contribute precisely when it matters.

I've learned this the hard way. Early in my career, I dominated discussions, thinking volume equaled value. Now I prioritize quality over quantity.

#leadership #communication #psychology"""

    memory.add_output(test_post, ["leadership", "communication"], 0.85)

    print("✅ Added test output to memory")
    print(f"Updated stats: {memory.get_memory_stats()}")