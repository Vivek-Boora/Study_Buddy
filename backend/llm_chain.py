# LLM interaction logic with Groq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def get_llm(model_name="llama3-8b-8192"):
    return ChatGroq(groq_api_key=GROQ_API_KEY, model_name=model_name)

def get_llm_chain(template: str, model_name="llama3-8b-8192"):
    llm = get_llm(model_name)
    prompt = PromptTemplate.from_template(template)
    chain = prompt | llm | StrOutputParser()
    return chain

def simple_ai_agent(prompt: str, model_name="llama3-8b-8192") -> str:
    """Send a prompt to the LLM and return the response."""
    # Check if API key is available
    if not GROQ_API_KEY:
        return "Error: GROQ_API_KEY environment variable is not set. Please set your Groq API key to use the AI features."
    
    try:
        print(f"DEBUG: Creating LLM with model: {model_name}")
        llm = get_llm(model_name)
        print(f"DEBUG: LLM created successfully, invoking with prompt length: {len(prompt)}")
        
        response = llm.invoke(prompt)
        print(f"DEBUG: Raw response type: {type(response)}, content: {str(response)[:100]}...")
        
        if hasattr(response, 'content'):
            return response.content
        if isinstance(response, dict) and 'content' in response:
            return response['content']
        resp_str = str(response)
        if resp_str.startswith('content='):
            content = resp_str.split('content=',1)[1].split('additional_kwargs',1)[0].strip().strip('"').strip("'")
            return content
        return resp_str
    except Exception as e:
        print(f"DEBUG: Exception in simple_ai_agent: {str(e)}")
        return f"Error: {e}"
