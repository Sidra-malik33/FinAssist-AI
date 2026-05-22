import streamlit as st
import requests
from audio_recorder_streamlit import audio_recorder
import base64
import os
from datetime import datetime
import requests
import time
from typing import Optional, Dict, Any
from streamlit.runtime.uploaded_file_manager import UploadedFile
# Configuration
BACKEND_URL = "http://127.0.0.1:8000"
st.set_page_config(page_title="FinAssist AI", layout="wide")

# Custom CSS (enhanced)
st.markdown("""
<style>
    .chat-message {
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        line-height: 1.6;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    .user-message {
        background-color: #f8f9fa;
        border-left: 4px solid #2e86de;
        margin-right: 10%;
    }
    .ai-message {
        background-color: #e3f2fd;
        border-left: 4px solid #4caf50;
        margin-left: 10%;
    }
    .audio-player {
        width: 100%;
        margin: 1rem 0;
    }
    .stButton>button {
        transition: all 0.3s;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
    }
    @media (max-width: 768px) {
        .user-message, .ai-message {
            margin: 0 5% !important;
        }
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "conversation" not in st.session_state:
    st.session_state.conversation = []

# --- Core Functions ---
def send_to_backend(
    text: Optional[str] = None,
    audio: Optional[bytes] = None,
    document: Optional[UploadedFile] = None,
    max_retries: int = 3,
    initial_timeout: int = 10
) -> Optional[Dict[str, Any]]:
    """
    Enhanced backend communication with retries and adaptive timeouts
    
    Args:
        text: Text query
        audio: Audio bytes
        document: Streamlit UploadedFile
        max_retries: Maximum retry attempts
        initial_timeout: Initial timeout in seconds (doubles with each retry)
    
    Returns:
        JSON response or None if all retries fail
    """
    files = {}
    data = {}
    
    # Prepare payload
    if audio:
        files["audio"] = ("voice_query.mp3", audio, "audio/mp3")
    if document:
        files["document"] = (document.name, document.getvalue(), document.type)
    if text:
        data["text"] = text
    
    # Retry logic with exponential backoff
    for attempt in range(max_retries):
        current_timeout = initial_timeout * (2 ** attempt)  # Exponential backoff
        
        try:
            response = requests.post(
                f"{BACKEND_URL}/ask",
                data=data,
                files=files,
                timeout=current_timeout
            )
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.Timeout:
            if attempt == max_retries - 1:
                st.error("Backend timeout - Try a simpler query or check server status")
                return None
            time.sleep(1 * (attempt + 1))  # Wait before retry
            
        except requests.exceptions.RequestException as e:
            st.error(f"Backend error (attempt {attempt + 1}/{max_retries}): {str(e)}")
            if attempt == max_retries - 1:
                return None
            time.sleep(1 * (attempt + 1))
    
    return None
def display_ai_response(response):
    """Render AI response components"""
    if not response:
        return
    
    with st.container():
        # Text Response
        st.markdown(
            f"""
            <div class="chat-message ai-message">
                <strong>AI:</strong> {response.get('text_response', 'No response')}
            </div>
            """,
            unsafe_allow_html=True
        )
        
        # Credit Risk Signals — show when document is uploaded
        credit_signals = response.get("credit_signals", {})
        if credit_signals:
            with st.expander("🏦 Credit Risk Analysis", expanded=True):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(
                        "Total Credits",
                        f"${credit_signals.get('total_credits', 0):,.2f}"
                    )
                with col2:
                    st.metric(
                        "Total Debits", 
                        f"${credit_signals.get('total_debits', 0):,.2f}"
                    )
                with col3:
                    dti = credit_signals.get('debt_to_income_ratio', 0)
                    st.metric("DTI Ratio", f"{dti:.0%}" if dti else "N/A")
                
                # Risk flag with color
                risk = credit_signals.get('risk_flag', '')
                if risk == "LOW":
                    st.success(f"✅ Credit Risk: LOW — Strong financial position")
                elif risk == "MEDIUM":
                    st.warning(f"⚠️ Credit Risk: MEDIUM — Monitor closely")
                elif risk == "HIGH":
                    st.error(f"🔴 Credit Risk: HIGH — Significant risk detected")
        
        # Audio Player
        if response.get("audio_url"):
            try:
                audio_response = requests.get(f"{BACKEND_URL}{response['audio_url']}")
                st.audio(audio_response.content, format="audio/mp3")
            except:
                pass
        
        # Sources
        if response.get("sources"):
            with st.expander("🔍 Sources"):
                for source in response["sources"]:
                    st.caption(source[:200] + "...")
# --- UI Layout ---
st.title("💰 FinAssist AI")
st.markdown("Your AI-powered financial assistant")

with st.sidebar:
    st.header("Controls")
    if st.button("🧹 Clear Conversation", use_container_width=True):
        st.session_state.conversation = []
        st.rerun()
    
    st.download_button(
        label="💾 Export Chat",
        data="\n".join([f"{msg['type']}: {msg['content']}" for msg in st.session_state.conversation]),
        file_name="finassist_chat.txt",
        use_container_width=True
    )
    
    # Sample document download
    with open("assets/sec-guide-to-mutual-funds.pdf", "rb") as f:
        st.download_button(
            label="📄 Get Sample Document",
            data=f,
            file_name="sample_statement.pdf",
            use_container_width=True
        )

# Main Chat Interface
with st.form("query_form", clear_on_submit=True):
    col1, col2 = st.columns([5, 1])
    
    with col1:
        text_input = st.text_input(
            "Ask a financial question",
            placeholder="What's the difference between ETF and mutual funds?",
            label_visibility="collapsed"
        )
    
    with col2:
        voice_input = audio_recorder(
            text="🎤",
            pause_threshold=5.0,
            sample_rate=44100,
            key="voice_recorder"
        )
    
    uploaded_file = st.file_uploader(
        "Upload financial document",
        type=["pdf", "csv"],
        label_visibility="collapsed"
    )
    
    submitted = st.form_submit_button("Get Answer", type="primary")

# --- Processing Logic ---
if submitted or voice_input:
    with st.spinner("Analyzing your request..."):
        # Store user message
        user_content = ""
        
        if voice_input:
            try:
                # Directly send audio to backend
                backend_response = send_to_backend(audio=voice_input)
                user_content = "Voice query"
            except:
                st.error("Voice processing failed")
                backend_response = None
        else:
            user_content = text_input
            backend_response = send_to_backend(text=text_input, document=uploaded_file)
        
        if user_content:
            st.session_state.conversation.append({
                "type": "user",
                "content": user_content,
                "timestamp": datetime.now().strftime("%H:%M")
            })
        
        if backend_response:
            st.session_state.conversation.append({
                "type": "ai",
                "content": backend_response.get("text_response", ""),
                "audio": backend_response.get("audio_url"),
                "data": backend_response.get("data_table"),
                "sources": backend_response.get("sources"),
                "credit_signals": backend_response.get("credit_signals", {}),
                "timestamp": datetime.now().strftime("%H:%M")
            })

# Display conversation history
for message in st.session_state.conversation:
    if message["type"] == "user":
        st.markdown(
            f"""
            <div class="chat-message user-message">
                <strong>You:</strong> {message['content']}
                <div class="timestamp">{message['timestamp']}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        display_ai_response({
        "text_response": message.get("content", ""),
        "audio_url": message.get("audio"),
        "data_table": message.get("data"),
        "sources": message.get("sources"),
        "credit_signals": message.get("credit_signals", {})
        })