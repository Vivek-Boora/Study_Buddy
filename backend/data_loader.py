# PDF ingestion + Chroma indexing (example: simple AI agent)

import os

from langchain_groq import ChatGroq
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Get the LLM API key from environment
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def simple_ai_agent(prompt: str) -> str:
    """Send a prompt to the LLM and return the response."""
    if not GROQ_API_KEY:
        return "GROQ_API_KEY not found in environment."
    
    llm = ChatGroq(groq_api_key=GROQ_API_KEY, model_name="llama3-8b-8192")
    
    try:
        response = llm.invoke(prompt)  # Send prompt to Groq LLM
        return response
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    print("Simple AI Agent (type 'exit' to quit)")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break
        answer = simple_ai_agent(user_input)
        print(f"AI: {answer}\n")
