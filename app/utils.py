import sys
import os

# Add project root to sys.path (so backend can be imported)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.orchestrator import handle_query  # real orchestrator

def render_answer(result: dict, st):
    """Display the orchestrator's JSON output in a nice format."""
    st.subheader("Answer")
    st.markdown(result.get("answer", "⚠️ No answer found."))

    if result.get("citations"):
        st.subheader("📖 Sources")
        for c in result["citations"]:
            st.write(f"- {c}")

    st.caption(f"🤖 Answered by: {result.get('agent', 'unknown agent')}")
