# FinAssist AI — Intelligent Financial Document Assistant

An AI-powered financial assistant for banks, lenders, and finance teams.
Upload financial documents, ask questions by text or voice,
and get instant credit risk analysis.

## Features
- Voice input (Whisper) + Voice output (ElevenLabs)
- PDF financial document analysis
- RAG-powered Q&A on your own documents
- Credit risk signal extraction (DTI ratio, risk flag)
- FastAPI backend + Streamlit frontend

## Setup
1. Clone the repo
2. Copy .env.example to .env and fill your API keys
3. pip install -r requirements.txt
4. Run backend: uvicorn main:app --reload
5. Run frontend: streamlit run app.py

## Built by
Fintech AI Developer | MBA Finance + AI/ML