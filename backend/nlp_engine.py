from llama_index.core import VectorStoreIndex, ServiceContext, SimpleDirectoryReader
from llama_index.llms.groq import Groq
from llama_index.embeddings.fastembed import FastEmbedEmbedding
from llama_index.core import Settings 
from elevenlabs.client import ElevenLabs
import whisper
import os
from document_parser import parse_financial_doc, extract_credit_signals
from dotenv import load_dotenv
load_dotenv()

# Load environment variables
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
ELEVEN_API_KEY = os.getenv("ELEVENLABS_API_KEY")

# ElevenLabs setup
elabs_client = ElevenLabs(api_key=ELEVEN_API_KEY)

# Whisper model (fastest option)
whisper_model = whisper.load_model("tiny")

# Groq LLM setup
llm = Groq(
    model="llama-3.3-70b-versatile",  
    api_key=GROQ_API_KEY
)

# Replace HuggingFaceEmbedding with FastEmbedEmbedding
embed_model = FastEmbedEmbedding(model_name="BAAI/bge-small-en-v1.5")  # or try "all-MiniLM-L6-v2"

# Load sample documents into index
from pathlib import Path
ASSETS_DIR = Path(__file__).parent.parent / "frontend" / "assets"
documents = SimpleDirectoryReader(str(ASSETS_DIR)).load_data()
Settings.llm = llm
Settings.embed_model = embed_model

index = VectorStoreIndex.from_documents(documents) 
query_engine = index.as_query_engine()
async def process_query(text=None, audio_file=None, doc_file=None):
    import os
    os.makedirs("audio_files", exist_ok=True)

    # Step 1: Convert audio to text
    if audio_file:
        try:
            with open("temp_audio.mp3", "wb") as f:
                f.write(await audio_file.read())
            result = whisper_model.transcribe("temp_audio.mp3")
            text = result["text"]
        except Exception as e:
            text = "Could not transcribe audio."

    # Step 2: Parse document context
    doc_context = ""
    credit_signals = {}
    if doc_file:
        try:
            doc_context = await parse_financial_doc(doc_file)
            from document_parser import extract_credit_signals
            credit_signals = extract_credit_signals(str(doc_context))
        except Exception as e:
            doc_context = ""

    # Step 3: Build query
    full_query = text if text else "Summarize this document."
    # Step 4: Run query
    try:
        if doc_context:
            # Query against uploaded document directly — not the assets index
            from llama_index.core import VectorStoreIndex
            from llama_index.core.schema import Document as LlamaDocument
        
            # Build a temporary index from the uploaded document
            temp_doc = LlamaDocument(text=str(doc_context))
            temp_index = VectorStoreIndex.from_documents([temp_doc])
            temp_engine = temp_index.as_query_engine()
            response = temp_engine.query(full_query)
            response_text = str(response)
        else:
            response = llm.complete(full_query)
            response_text = response.text if hasattr(response, 'text') else str(response)

        if not response_text or response_text.strip() == "":
            response_text = "I could not generate a response. Please try again."

    except Exception as e:
        response_text = f"Error generating response: {str(e)}"
    # Step 5: Try voice — skip silently if it fails
    audio_url = None
    try:
        audio_chunks = elabs_client.text_to_speech.convert(
            voice_id="21m00Tcm4TlvDq8ikWAM",
            text=response_text,
            model_id="eleven_turbo_v2"
        )
        audio_path = "audio_files/response_audio.mp3"
        with open(audio_path, "wb") as f:
            for chunk in audio_chunks:
                f.write(chunk)
        audio_url = f"/audio/response_audio.mp3"
    except Exception:
        pass  # Audio is optional — app works fine without it

    return {
        "text_response": response_text,
        "audio_url": audio_url,
        "sources": [],
        "credit_signals": credit_signals
    }
