import sys
from pathlib import Path
from fastapi import FastAPI, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
from nlp_engine import process_query
from document_parser import parse_financial_doc
import os
# Ensure project root is in path
sys.path.insert(0, str(Path(__file__).parent))

app = FastAPI()
os.makedirs("audio_files", exist_ok=True)
app.mount("/audio", StaticFiles(directory="audio_files"), name="audio")


# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
def root():
    return {"message": "Hello, Finassit AI!"}
# Input model
class Query(BaseModel):
    text: str | None = None
    audio: UploadFile | None = None
    document: UploadFile | None = None

# Main query route
@app.post("/ask")
async def ask_question(
    text: str = Form(None),
    audio: UploadFile = None,
    document: UploadFile = None
):
    response = await process_query(text=text, audio_file=audio, doc_file=document)
    return response
    # credit_signals now included automatically in response dict

# Document-only parsing endpoint (optional)
@app.post("/parse-doc")
async def parse_doc(document: UploadFile):
    return await parse_financial_doc(document)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
