"""
LLM Generator for LinkedIn Posts

Generates posts using OpenAI GPT-4 or Google Gemini with RAG context.
Handles API calls, error handling, and response parsing.
"""

import os
import openai
from typing import Dict, Any, Optional
from pathlib import Path
import json
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Try to import Google Gemini
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class LinkedInGenerator:
    """Generates LinkedIn posts using OpenAI GPT-4 or Google Gemini."""

    def __init__(self, model: str = "gpt-4", temperature: float = 0.7,
                 max_tokens: int = 500, api_key: Optional[str] = None,
                 provider: str = "openai"):
        """
        Initialize generator.

        Args:
            model: Model to use (gpt-4, gemini-pro, etc.)
            temperature: Generation temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            api_key: API key (reads from env if None)
            provider: "openai" or "gemini"
        """
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.provider = provider.lower()

        # Initialize based on provider
        if self.provider == "openai":
            if api_key:
                openai.api_key = api_key
            else:
                openai.api_key = os.getenv("OPENAI_API_KEY")

            # Only require OpenAI key if actually using OpenAI
            if not openai.api_key:
                raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY environment variable.")

        elif self.provider == "gemini":
            if not GEMINI_AVAILABLE:
                raise ImportError("Google Generative AI not installed. Run: pip install google-generativeai")

            if api_key:
                genai.configure(api_key=api_key)
            else:
                gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
                if not gemini_key:
                    raise ValueError("Gemini API key not found. Set GEMINI_API_KEY or GOOGLE_API_KEY environment variable.")
                genai.configure(api_key=gemini_key)

            # Set up Gemini model - use gemini-2.0-flash (stable and available)
            self.model = "gemini-2.0-flash"  # Use stable model
            self.gemini_model = genai.GenerativeModel(self.model)

        else:
            raise ValueError(f"Unsupported provider: {provider}. Use 'openai' or 'gemini'.")

    def generate_post(self, prompt: str, retries: int = 3) -> Dict[str, Any]:
        """
        Generate a LinkedIn post from the prompt.

        Args:
            prompt: Complete prompt with context
            retries: Number of retry attempts

        Returns:
            Generation result with post and metadata
        """
        for attempt in range(retries):
            try:
                if self.provider == "openai":
                    return self._generate_openai(prompt, attempt)
                elif self.provider == "gemini":
                    return self._generate_gemini(prompt, attempt)
                else:
                    return self._error_result(f"Unsupported provider: {self.provider}", attempt + 1)

            except Exception as e:
                if attempt < retries - 1:
                    print(f"Error (attempt {attempt + 1}): {e}")
                    time.sleep(1)
                    continue
                else:
                    return self._error_result(f"Generation failed: {str(e)}", attempt + 1)

        return self._error_result("All retry attempts failed", retries)

    def _generate_openai(self, prompt: str, attempt: int) -> Dict[str, Any]:
        """Generate using OpenAI API."""
        response = openai.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a LinkedIn post generator."},
                {"role": "user", "content": prompt}
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            top_p=0.9,
            frequency_penalty=0.3,
            presence_penalty=0.3
        )

        # Extract generated text
        generated_text = response.choices[0].message.content.strip()

        # Get usage stats
        usage = response.usage

        return {
            "post_text": generated_text,
            "word_count": len(generated_text.split()),
            "model": self.model,
            "provider": "openai",
            "temperature": self.temperature,
            "tokens_used": usage.total_tokens,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "success": True,
            "attempt": attempt + 1
        }

    def _generate_gemini(self, prompt: str, attempt: int) -> Dict[str, Any]:
        """Generate using Google Gemini API."""
        # Use the stable gemini-2.0-flash model that passed all tests
        model = self.gemini_model  # Already initialized with gemini-2.0-flash

        # Configure generation parameters
        generation_config = genai.types.GenerationConfig(
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            top_p=0.9,
        )

        # Generate response
        response = model.generate_content(
            prompt,
            generation_config=generation_config
        )

        generated_text = response.text.strip()

        # Estimate token usage (Gemini doesn't provide exact counts)
        prompt_tokens_est = len(prompt.split()) * 1.3  # Rough estimate
        completion_tokens_est = len(generated_text.split()) * 1.3

        return {
            "post_text": generated_text,
            "word_count": len(generated_text.split()),
            "model": self.model,
            "provider": "gemini",
            "temperature": self.temperature,
            "tokens_used": int(prompt_tokens_est + completion_tokens_est),
            "prompt_tokens": int(prompt_tokens_est),
            "completion_tokens": int(completion_tokens_est),
            "success": True,
            "attempt": attempt + 1
        }

    def _error_result(self, error_msg: str, attempts: int) -> Dict[str, Any]:
        """Create error result dictionary."""
        return {
            "post_text": "",
            "word_count": 0,
            "error": error_msg,
            "success": False,
            "attempts": attempts,
            "model": self.model
        }

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """
        Estimate API cost based on provider.

        Args:
            prompt_tokens: Tokens in prompt
            completion_tokens: Tokens in completion

        Returns:
            Estimated cost in USD
        """
        if self.provider == "openai":
            # GPT-4 pricing (as of 2024)
            prompt_cost_per_1k = 0.03
            completion_cost_per_1k = 0.06
        elif self.provider == "gemini":
            # Gemini pricing (as of 2024) - much cheaper
            prompt_cost_per_1k = 0.00025  # $0.00025 per 1K input chars (roughly tokens)
            completion_cost_per_1k = 0.0005  # $0.0005 per 1K output chars
        else:
            return 0.0

        prompt_cost = (prompt_tokens / 1000) * prompt_cost_per_1k
        completion_cost = (completion_tokens / 1000) * completion_cost_per_1k

        return round(prompt_cost + completion_cost, 4)

    def validate_generation(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate generated post meets basic requirements.

        Args:
            result: Generation result

        Returns:
            Validation results
        """
        if not result.get("success", False):
            return {"valid": False, "reason": "Generation failed"}

        text = result.get("post_text", "")
        word_count = result.get("word_count", 0)

        issues = []

        # Check word count
        if word_count < 100:
            issues.append("Too short (<100 words)")
        elif word_count > 250:
            issues.append("Too long (>250 words)")

        # Check for emojis
        if any(ord(char) > 127 for char in text):
            issues.append("Contains emojis or special characters")

        # Check first person
        first_person_words = ['i', 'my', 'me', 'we', 'our', 'us']
        has_first_person = any(word.lower() in first_person_words for word in text.split())
        if not has_first_person:
            issues.append("Not written in first person")

        # Check hashtags (max 4)
        hashtag_count = text.count('#')
        if hashtag_count > 4:
            issues.append(f"Too many hashtags ({hashtag_count} > 4)")

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "word_count": word_count,
            "hashtag_count": hashtag_count,
            "has_first_person": has_first_person
        }


# Example usage and testing
if __name__ == "__main__":
    # Test generation (requires API key)
    generator = LinkedInGenerator(temperature=0.7)

    test_prompt = """Generate a LinkedIn post about leadership in 150 words.

Style: Direct, research-based, contrarian
Structure: Hook → Insight → Example → Reflection
No emojis, max 4 hashtags, first person.

Topic: How servant leadership builds better teams"""

    print("🤖 Generation Test")
    print("=" * 50)

    try:
        result = generator.generate_post(test_prompt)

        if result["success"]:
            print("✅ Generation successful!")
            print(f"Model: {result['model']}")
            print(f"Temperature: {result['temperature']}")
            print(f"Word count: {result['word_count']}")
            print(f"Tokens used: {result['tokens_used']}")
            print(f"Estimated cost: ${generator.estimate_cost(result['prompt_tokens'], result['completion_tokens'])}")
            print()
            print("Generated Post:")
            print("-" * 50)
            print(result["post_text"])
            print()

            # Validate
            validation = generator.validate_generation(result)
            print("Validation Results:")
            print(f"Valid: {validation['valid']}")
            if validation['issues']:
                print("Issues:", validation['issues'])

        else:
            print(f"❌ Generation failed: {result.get('error', 'Unknown error')}")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        print("Make sure OPENAI_API_KEY is set in .env file")