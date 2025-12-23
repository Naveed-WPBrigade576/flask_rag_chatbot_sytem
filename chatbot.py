# import Libraries 
import os
import yaml
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# Constants
POLICY_DIR = "policy"
CHROMA_DB_PATH = "policy_db"

# Load YAML prompts
def load_prompts():
    """load prompts from prompts.yml"""
    if not os.path.exists("prompts.yml"):
        return {}
    with open("prompts.yml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

prompts = load_prompts()

# HuggingFace Embeddings
embedding_function = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

def get_groq_llm(streaming=True):
    """GROQ Model llm"""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set in .env file")
    return ChatGroq(
        model="openai/gpt-oss-120b",
        groq_api_key=api_key,
        temperature=0.6,
        streaming=streaming
    )

def get_vectorstore():
    """Load existing Chroma vectorstore ready for llm"""
    return Chroma(persist_directory=CHROMA_DB_PATH, embedding_function=embedding_function)

def load_text_from_file(filepath):
    """Read content from a text file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

def sync_policy_db():
    """Check for new policy files and embed them into ChromaDB if not already present."""
    if not os.path.exists(POLICY_DIR):
        os.makedirs(POLICY_DIR)

    vectordb = get_vectorstore()
    
    # Get existing embedded data from chormadb 
    existing_data = vectordb.get()
    existing_sources = set()
    if existing_data and existing_data['metadatas']:
        for meta in existing_data['metadatas']:
            if meta and 'source' in meta:
                existing_sources.add(meta['source'])
    
    # Check for new files
    new_files = []
    
    if os.path.exists(POLICY_DIR):
        all_files = [f for f in os.listdir(POLICY_DIR) if f.endswith(".txt")]
    else:
        all_files = []
    
    for file in all_files:
        if file not in existing_sources:
            new_files.append(file)
            
    if not new_files:
        print("✅ Policy DB is up to date.")
        return vectordb

    print(f"🔄 Found {len(new_files)} new policy files. Embedding...")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1200,
        chunk_overlap=150,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    
    texts = []
    metadatas = []
    
    for file in new_files:
        path = os.path.join(POLICY_DIR, file)
        try:
            content = load_text_from_file(path)
            chunks = text_splitter.split_text(content)
            texts.extend(chunks)
            metadatas.extend([{"source": file}] * len(chunks))
        except Exception as e:
            print(f"⚠️ Failed to process {file}: {e}")
        
    if texts:
        vectordb.add_texts(texts=texts, metadatas=metadatas)
        print(f"✅ Added {len(new_files)} new files to Policy DB.")
    
    return vectordb

# Initialize/Update DB on import (or handle explicitly)
sync_policy_db()

def retrieve_context(query, k=3):
    """Retrieve relevant documents from vectorstore."""
    vectordb = get_vectorstore()
    docs = vectordb.similarity_search(query, k=k)
    return docs

def generate_prompt(query, docs):
    """Construct the system and user prompt."""
    if not docs:
        return None
    
    context = "\n\n".join([d.page_content for d in docs])
    prompt_template = prompts.get("policy_prompt_template", "Context:\n{{context}}\n\nQuestion:\n{{question}}")
    system_instruction = prompts.get("system_prompt", "You are a helpful assistant.")
    
    user_content = prompt_template.replace("{{context}}", context).replace("{{question}}", query)
    
    return [
        SystemMessage(content=system_instruction),
        HumanMessage(content=user_content)
    ]

def ask_chatbot(query: str, stream: bool = False):
    """
    Unified function to get response from chatbot.
    
    Args:
        query (str): The user's question.
        stream (bool): If True, returns a generator yielding chunks. If False, returns the full string.
    
    Returns:
        str or Generator: The response.
    """
    try:
        docs = retrieve_context(query)
        messages = generate_prompt(query, docs)
        
        # Fallback if no docs found
        if not docs:
            msg = "Sorry, I don’t have information about that — please ask about company policies only."
            # streaming flow true 
            if stream:
                # generator function used yield to return a sequence of values 
                def _gen(): yield msg
                return _gen()
            return msg

        llm = get_groq_llm(streaming=stream)
        #llm stream flow 
        if stream:
            response_stream = llm.stream(messages)
            def _stream_generator():
                for chunk in response_stream:
                    token = getattr(chunk, "content", "")
                    if token:
                        yield token
            return _stream_generator()
        else:
        # non streaming flow   
            response = llm.invoke(messages)
            return getattr(response, "content", str(response))
            
    except Exception as e:
        error_msg = f"Sorry, an error occurred: {str(e)}"
        print(f"⚠️ Chatbot Error: {e}")
        if stream:
            def _err_gen(): yield error_msg
            return _err_gen()
        return error_msg
