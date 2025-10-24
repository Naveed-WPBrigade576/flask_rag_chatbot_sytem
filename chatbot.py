# chatbot.py
import os
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from dotenv import load_dotenv
load_dotenv()
SYSTEM_PROMPT = SystemMessage(content=(
    "You are a helpful, friendly AI assistant. "
    "Answer naturally and concisely in a ChatGPT-like tone. "
    "Use markdown formatting for readability when suitable."
))
# LLM CALL
def get_groq_llm():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set in .env file")
    return ChatGroq(
        model="groq/compound",      
        groq_api_key=api_key,
        temperature=0.7
    )
def get_bot_reply(text: str) -> str:
    try:
        llm = get_groq_llm()
        out = llm.invoke([SYSTEM_PROMPT, HumanMessage(content=text)])
        return getattr(out, "content", str(out))
    except Exception as e:
        print("LLM error:", e)
        return "Sorry, I'm currently having trouble generating a response. Please try again later."

