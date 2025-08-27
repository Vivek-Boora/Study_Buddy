# Backend package for Study Buddy RAG System
"""
Study Buddy Backend Package

This package provides the core backend functionality for the Study Buddy RAG system,
including conversation management, document processing, and orchestration.

Main components:
- conversation_manager: Handles conversation history and user management
- chroma_manager: Manages ChromaDB vector database operations
- orchestrator: Coordinates between different AI agents
- data_loader: Handles PDF and document ingestion
"""

# Define what gets imported when someone does "from backend import *"
__all__ = [
    'conversation_manager',
    'chroma_manager', 
    'orchestrator',
    'data_loader'
]

# Version information
__version__ = "1.0.0"
