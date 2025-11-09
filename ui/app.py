"""
Streamlit UI for LinkedIn Post Generator

Simple web interface for generating LinkedIn posts using RAG.
Shows retrieved chunks and generation results.
"""

import streamlit as st
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.retrieve.query_builder import QueryBuilder
from src.retrieve.retriever import MMRRetriever
from src.prompting.prompt_builder import PromptBuilder
from src.generate.generator import LinkedInGenerator
from src.checks.post_checks import PostChecker
from src.memory.memory_manager import MemoryManager


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="LinkedIn RAG Generator",
        page_icon="💼",
        layout="wide"
    )

    st.title("💼 LinkedIn RAG Post Generator")
    st.markdown("*Powered by Retrieval-Augmented Generation*")

    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Persona selection (for future multi-persona support)
        persona_options = ["Adam Grant (Organizational Psychologist)"]
        selected_persona = st.selectbox("Persona", persona_options, index=0)

        # LLM Provider selection
        provider_options = ["OpenAI GPT-4", "Google Gemini"]
        selected_provider = st.selectbox("LLM Provider", provider_options, index=0)
        provider = "openai" if "OpenAI" in selected_provider else "gemini"

        # Generation parameters
        temperature = st.slider("Creativity", 0.0, 1.0, 0.7, 0.1)
        max_retries = st.slider("Max Retries", 1, 3, 2)

        # MMR parameters
        lambda_param = st.slider("Relevance vs Diversity", 0.0, 1.0, 0.6, 0.1,
                                help="0.0 = pure diversity, 1.0 = pure relevance")

        st.markdown("---")
        st.markdown("**About:** This tool generates authentic LinkedIn posts by retrieving style cues from real posts and grounding the AI in proven writing patterns.")

    # Main content
    col1, col2 = st.columns([1, 1])

    with col1:
        st.header("📝 Input")

        # Topic input
        st.subheader("Topic & Requirements")
        company_profile = st.text_input(
            "Company/Industry Context (optional)",
            placeholder="e.g., Tech startup in AI, 50 employees"
        )

        # Bullet points
        st.subheader("Key Points to Cover")
        bullets_text = st.text_area(
            "Enter 2-3 bullet points (one per line)",
            height=120,
            placeholder="""• How to build psychological safety in remote teams
• Importance of feedback culture
• Managing team dynamics during change""",
            help="Each bullet becomes a key topic in the generated post"
        )

        # Custom instructions
        custom_instructions = st.text_area(
            "Additional Instructions (optional)",
            height=80,
            placeholder="e.g., Focus on research-backed insights, include specific examples"
        )

        # Generate button
        generate_button = st.button("🚀 Generate Post", type="primary", use_container_width=True)

    with col2:
        st.header("📊 Results")

        # Results will appear here
        results_placeholder = st.empty()

    # Generation logic
    if generate_button:
        if not bullets_text.strip():
            st.error("Please enter at least one bullet point")
            return

        # Parse bullets
        bullets = [b.strip() for b in bullets_text.split('\n') if b.strip()]

        if len(bullets) < 2:
            st.warning("Consider adding 2-3 bullet points for better results")
        elif len(bullets) > 4:
            st.warning("Too many bullets - consider consolidating to 2-3 key points")

        with st.spinner("🤖 Generating post..."):
            try:
                # Initialize components
                query_builder = QueryBuilder()
                retriever = MMRRetriever(lambda_param=lambda_param)
                prompt_builder = PromptBuilder()
                generator = LinkedInGenerator(
                    temperature=temperature,
                    provider=provider,
                    model="gpt-4" if provider == "openai" else "gemini-2.0-flash",
                    api_key=None  # Let it read from env
                )
                checker = PostChecker()
                memory = MemoryManager()

                # Step 1: Build query
                query = query_builder.build_query(bullets)

                # Step 2: Retrieve chunks
                retrieved_chunks = retriever.retrieve(query)

                # Step 3: Build prompt
                memory_context = memory.get_context_for_prompt()
                prompt = prompt_builder.build_prompt(
                    bullets,
                    retrieved_chunks,
                    company_profile,
                    custom_instructions
                )

                # Step 4: Generate post
                generation_result = generator.generate_post(prompt, retries=max_retries)

                if not generation_result["success"]:
                    st.error(f"Generation failed: {generation_result.get('error', 'Unknown error')}")
                    return

                post_text = generation_result["post_text"]

                # Step 5: Validate post
                validation = checker.check_post(post_text, retrieved_chunks)

                # Step 6: Save to memory
                memory.add_output(post_text, bullets, validation["overall_pass"])

                # Display results
                with results_placeholder.container():
                    # Success indicator
                    if validation["overall_pass"]:
                        st.success("✅ Post generated successfully!")
                    else:
                        st.warning("⚠️ Post generated but has some issues")

                    # Generated post
                    st.subheader("📄 Generated Post")
                    st.text_area(
                        "Post Content",
                        post_text,
                        height=200,
                        disabled=True,
                        key="generated_post"
                    )

                    # Statistics
                    col_stats1, col_stats2, col_stats3 = st.columns(3)
                    with col_stats1:
                        st.metric("Word Count", generation_result["word_count"])
                    with col_stats2:
                        st.metric("Tokens Used", generation_result["tokens_used"])
                    with col_stats3:
                        cost = generator.estimate_cost(
                            generation_result["prompt_tokens"],
                            generation_result["completion_tokens"]
                        )
                        st.metric("Cost", f"${cost}")

                    # Validation results
                    st.subheader("🔍 Quality Check")

                    if validation["issues"]:
                        st.error("Issues Found:")
                        for issue in validation["issues"]:
                            st.write(f"• {issue}")
                    else:
                        st.success("All quality checks passed!")

                    if validation["suggestions"]:
                        st.info("Suggestions:")
                        for suggestion in validation["suggestions"]:
                            st.write(f"• {suggestion}")

                    # Retrieved chunks
                    with st.expander("🎯 Retrieved Style Examples", expanded=False):
                        st.markdown("**Query used:** " + query)
                        st.markdown("**Chunks retrieved:** " + str(len(retrieved_chunks)))

                        for i, chunk in enumerate(retrieved_chunks, 1):
                            with st.container():
                                st.markdown(f"**Example {i}** (Position: {chunk['position']})")
                                st.text(chunk['chunk_text'])
                                st.caption(f"Similarity: {chunk.get('similarity_score', 0):.3f}")
                                if i < len(retrieved_chunks):
                                    st.divider()

                    # Technical details
                    with st.expander("🔧 Technical Details", expanded=False):
                        st.json({
                            "model": generation_result["model"],
                            "temperature": generation_result["temperature"],
                            "chunks_used": len(retrieved_chunks),
                            "validation_passed": validation["overall_pass"]
                        })

            except Exception as e:
                st.error(f"Error during generation: {str(e)}")
                st.exception(e)

    # Footer
    st.markdown("---")
    st.markdown("*Built with RAG for authentic style replication*")


if __name__ == "__main__":
    main()