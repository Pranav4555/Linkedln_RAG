"""
Prompt Builder for RAG Generation

Assembles complete prompts with system instructions, retrieved chunks,
persona context, and user requirements.
"""

from typing import List, Dict, Any
from pathlib import Path
import json


class PromptBuilder:
    """Builds structured prompts for LLM generation."""

    def __init__(self, client_id: str = "client_001", persona_id: str = "persona_adam_grant"):
        """
        Initialize prompt builder.

        Args:
            client_id: Client identifier
            persona_id: Persona identifier
        """
        self.client_id = client_id
        self.persona_id = persona_id

        # System prompt template
        self.system_prompt = self._get_system_prompt()

        # Persona-specific context
        self.persona_context = self._load_persona_context()

    def build_prompt(self, user_bullets: List[str], retrieved_chunks: List[Dict],
                    company_profile: str = "", custom_instructions: str = "") -> str:
        """
        Build complete prompt for generation.

        Args:
            user_bullets: Topic bullet points from user
            retrieved_chunks: Retrieved style chunks
            company_profile: Company/industry context
            custom_instructions: Additional instructions

        Returns:
            Complete prompt string
        """
        # Build context sections
        persona_section = self._build_persona_section()
        style_section = self._build_style_section(retrieved_chunks)
        requirements_section = self._build_requirements_section(user_bullets, company_profile)
        instructions_section = self._build_instructions_section(custom_instructions)

        # Assemble full prompt
        full_prompt = f"""{self.system_prompt}

{persona_section}

{style_section}

{requirements_section}

{instructions_section}

Generate the LinkedIn post:"""

        return full_prompt.strip()

    def _get_system_prompt(self) -> str:
        """Get the core system prompt with guardrails."""
        return """# LinkedIn Post Generator - RAG-Powered Style Replication

You are an AI assistant that generates authentic LinkedIn posts in the style of a specific persona. You must follow these rules:

## STYLE RULES
- Write in first person as the persona (use "I", "my", "me", "we", "our" extensively)
- Use their typical structure: Hook → Insight → Example → Reflection
- Match their vocabulary and tone exactly
- Keep posts 120-220 words (aim for 150-180)
- Use 0-4 hashtags maximum
- NEVER use emojis
- Be direct, evidence-based, and contrarian when appropriate

## CONTENT RULES
- Ground insights in psychological/sociological research
- Use concrete examples and data when possible
- Challenge common assumptions thoughtfully
- Focus on workplace dynamics and human behavior
- End with actionable reflection

## QUALITY RULES
- No plagiarism - rephrase all retrieved content
- No generic corporate speak
- No hype or exaggeration
- Stay authentic to persona's voice
- Be helpful and insightful, not preachy

## OUTPUT FORMAT
- Start directly with the post content
- No meta-commentary or explanations
- Clean, professional LinkedIn style
- IMPORTANT: Use first-person pronouns throughout (I, my, me, we, our, us)"""

    def _load_persona_context(self) -> Dict[str, Any]:
        """Load persona-specific context and memory."""
        try:
            memory_path = Path(f"data/clients/{self.client_id}/{self.persona_id}/memory.json")
            if memory_path.exists():
                with open(memory_path, 'r') as f:
                    return json.load(f)
        except:
            pass

        # Default context if memory not found
        return {
            "name": "Adam Grant",
            "title": "Organizational Psychologist",
            "company": "Wharton School, University of Pennsylvania",
            "voice": "Direct, research-informed, contrarian",
            "recurring_themes": ["leadership", "psychology", "work culture"],
            "banned_phrases": ["think outside the box", "disruptive innovation"]
        }

    def _build_persona_section(self) -> str:
        """Build persona context section."""
        context = self.persona_context

        return f"""## PERSONA CONTEXT
Name: {context.get('name', 'Unknown')}
Title: {context.get('title', 'Professional')}
Company: {context.get('company', 'Unknown')}
Voice: {context.get('voice', 'Professional')}
Recurring Themes: {', '.join(context.get('recurring_themes', []))}
Banned Phrases: {', '.join(context.get('banned_phrases', []))}"""

    def _build_style_section(self, retrieved_chunks: List[Dict]) -> str:
        """Build style examples section from retrieved chunks."""
        if not retrieved_chunks:
            return "## STYLE EXAMPLES\nNo style examples available - rely on persona context."

        examples = []
        for i, chunk in enumerate(retrieved_chunks[:5], 1):  # Top 5 examples
            example = f"""Example {i} (Position: {chunk.get('position', 'unknown')}):
"{chunk['chunk_text']}"


"""
            examples.append(example)

        return f"""## STYLE EXAMPLES
Use these examples from the persona's previous posts as style references:

{''.join(examples)}"""

    def _build_requirements_section(self, user_bullets: List[str], company_profile: str) -> str:
        """Build user requirements section."""
        bullets_text = '\n'.join(f'• {bullet}' for bullet in user_bullets)

        requirements = f"""## REQUIREMENTS
Write a LinkedIn post covering these points:
{bullets_text}"""

        if company_profile:
            requirements += f"""

Company Context: {company_profile}"""

        return requirements

    def _build_instructions_section(self, custom_instructions: str) -> str:
        """Build custom instructions section."""
        if not custom_instructions:
            return ""

        return f"""## ADDITIONAL INSTRUCTIONS
{custom_instructions}"""

    def get_prompt_metadata(self, prompt: str, retrieved_chunks: List[Dict]) -> Dict[str, Any]:
        """
        Get metadata about prompt construction.

        Args:
            prompt: Built prompt
            retrieved_chunks: Retrieved chunks used

        Returns:
            Metadata dictionary
        """
        return {
            "prompt_length": len(prompt.split()),
            "chunks_used": len(retrieved_chunks),
            "persona": self.persona_id,
            "system_prompt_version": "1.0",
            "style_examples_count": len(retrieved_chunks)
        }


# Example usage
if __name__ == "__main__":
    # Test prompt building
    builder = PromptBuilder()

    test_bullets = [
        "How to build psychological safety in remote teams",
        "Importance of feedback culture"
    ]

    test_chunks = [
        {
            "chunk_text": "In toxic cultures, being a workaholic is normalized...",
            "position": "start"
        },
        {
            "chunk_text": "Strong leaders ask how they can get better...",
            "position": "middle"
        }
    ]

    prompt = builder.build_prompt(test_bullets, test_chunks)
    metadata = builder.get_prompt_metadata(prompt, test_chunks)

    print("📝 Prompt Building Test")
    print("=" * 50)
    print(f"Prompt Length: {metadata['prompt_length']} words")
    print(f"Chunks Used: {metadata['chunks_used']}")
    print()
    print("Generated Prompt:")
    print("-" * 50)
    print(prompt[:500] + "..." if len(prompt) > 500 else prompt)