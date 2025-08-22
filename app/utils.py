import sys
import os

# Add project root to sys.path (so backend can be imported)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.orchestrator import process_study_query

def handle_query(query: str, mode: str = "easy") -> dict:
    """Handle a user query through the orchestrator."""
    context = {"mode": mode}
    return process_study_query(query, context)

def render_answer(result: dict, st):
    """Display the orchestrator's output with RAG visualization and reranked chunks."""
    
    # Display the final answer
    st.subheader("🎯 Final Answer")
    st.markdown(result.get("answer", "⚠️ No answer found."))
    
    # Display citations
    if result.get("citations"):
        st.subheader("📖 Citations")
        for citation in result["citations"]:
            st.write(f"- {citation}")
    
    # Display RAG pipeline visualization
    st.subheader("🔄 RAG Pipeline Flow")
    st.markdown("""
    ```
    User Query → Retriever → Reranker → Academic Agent → Personalization → Final Answer
    ```
    """)
    
    # Display reranked chunks
    if result.get("reranked_chunks"):
        st.subheader("📊 Reranked Data")
        st.info("🔄 **Reranked: Yes** - These chunks were reordered by the reranker agent for optimal relevance.")
        
        # Show top 3 reranked chunks in collapsible panels
        for i, chunk in enumerate(result["reranked_chunks"][:3], 1):
            with st.expander(f"Chunk {i} (Score: {chunk.get('score', 'N/A')})"):
                st.write("**Content:**")
                st.write(chunk.get("content", "No content available"))
                
                if chunk.get("metadata"):
                    metadata = chunk["metadata"]
                    st.write("**Metadata:**")
                    st.write(f"- **Filename:** {metadata.get('filename', 'Unknown')}")
                    st.write(f"- **Page:** {metadata.get('page', 'N/A')}")
                    st.write(f"- **Unit:** {metadata.get('unit', 'N/A')}")
                    st.write(f"- **Module:** {metadata.get('module', 'N/A')}")
    
    # Display orchestrator information
    st.caption(f"🤖 Orchestrated by: {result.get('orchestrator_name', 'StudyBuddyOrchestrator')}")
    
    # Display status if available
    if result.get("status"):
        status_color = "🟢" if result["status"] == "success" else "🟡"
        st.caption(f"{status_color} Status: {result['status']}")
