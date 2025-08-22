# LLM interaction logic with Groq
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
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
	return LLMChain(llm=llm, prompt=prompt)

def simple_ai_agent(prompt: str, model_name="llama3-8b-8192") -> str:
	"""Send a prompt to the LLM and return the response."""
	llm = get_llm(model_name)
	try:
		response = llm.invoke(prompt)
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
		return f"Error: {e}"
# LLM interaction logic with Groq

# Add your LLM chain and Groq API logic here
