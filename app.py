import os
import tempfile
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import (
    extract_action_items,
    extract_key_decisions,
    extract_questions,
)
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

# ------------------------------------------------------------------ #
# Page config
# ------------------------------------------------------------------ #
st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ #
# Custom CSS
# ------------------------------------------------------------------ #
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* Hide default Streamlit chrome */
    #MainMenu, footer { visibility: hidden; }
    .block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }

    /* Hero */
    .hero {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #ec4899 100%);
        border-radius: 20px;
        padding: 2.2rem 2.5rem;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px rgba(99, 102, 241, 0.25);
    }
    .hero h1 { margin: 0; font-size: 2.2rem; font-weight: 800; letter-spacing: -0.5px; }
    .hero p  { margin: .4rem 0 0 0; opacity: .92; font-size: 1.05rem; }

    /* Result title */
    .result-title {
        font-size: 1.7rem; font-weight: 800; margin: .2rem 0 1rem 0;
        background: linear-gradient(90deg, #6366f1, #ec4899);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }

    /* Metric cards */
    .metric-card {
        background: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-radius: 14px;
        padding: 1rem 1.2rem;
        text-align: center;
    }
    .metric-card .num { font-size: 1.6rem; font-weight: 700; color: #8b5cf6; }
    .metric-card .lbl { font-size: .8rem; opacity: .7; text-transform: uppercase; letter-spacing: .06em; }

    /* Content cards */
    .content-card {
        background: rgba(128, 128, 128, 0.06);
        border: 1px solid rgba(128, 128, 128, 0.18);
        border-left: 4px solid #8b5cf6;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        line-height: 1.7;
    }
    .card-actions   { border-left-color: #10b981; }
    .card-decisions { border-left-color: #f59e0b; }
    .card-questions { border-left-color: #ef4444; }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] { gap: 6px; }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px 10px 0 0;
        padding: 10px 18px;
        font-weight: 600;
    }

    /* Primary button */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #6366f1, #8b5cf6);
        border: none; border-radius: 12px; font-weight: 600;
        padding: .6rem 1rem; transition: transform .15s ease, box-shadow .15s ease;
    }
    .stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 18px rgba(99, 102, 241, 0.4);
    }

    /* Empty state */
    .empty-state {
        text-align: center; padding: 3rem 1rem; opacity: .85;
        border: 2px dashed rgba(128,128,128,.3); border-radius: 18px;
    }
    .empty-state .big { font-size: 3.2rem; }
    .step-pill {
        display: inline-block; background: rgba(139,92,246,.15); color: #8b5cf6;
        border-radius: 999px; padding: .25rem .8rem; margin: .2rem;
        font-size: .85rem; font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ #
# Session state
# ------------------------------------------------------------------ #
if "result" not in st.session_state:
    st.session_state.result = None
if "messages" not in st.session_state:
    st.session_state.messages = []


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #
def build_report(result: dict) -> str:
    """Markdown report for download."""
    return f"""# {result['title']}

_Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}_

## 📋 Summary
{result['summary']}

## ✅ Action Items
{result['action_items']}

## 🔑 Key Decisions
{result['key_decisions']}

## ❓ Open Questions
{result['open_questions']}

---

## 📝 Full Transcript
{result['transcript']}
"""


def run_pipeline_ui(source: str, language: str) -> dict:
    """Same pipeline as before, but with live progress in the UI."""
    with st.status("🚀 Processing your video...", expanded=True) as status:
        st.write("🎧 Audio download / processing...")
        chunks = process_input(source)

        st.write("📝 Transcribing audio...")
        transcript = transcribe_all(chunks, language)

        st.write("🏷️ Generating title...")
        title = generate_title(transcript)

        st.write("📋 Writing summary...")
        summary = summarize(transcript)

        st.write("✅ Extracting action items...")
        action_items = extract_action_items(transcript)

        st.write("🔑 Extracting key decisions...")
        decisions = extract_key_decisions(transcript)

        st.write("❓ Finding open questions...")
        questions = extract_questions(transcript)

        st.write("🧠 Building chat index (RAG)...")
        rag_chain = build_rag_chain(transcript)

        status.update(label="✅ All done!", state="complete", expanded=False)

    return {
        "title": title,
        "transcript": transcript,
        "summary": summary,
        "action_items": action_items,
        "key_decisions": decisions,
        "open_questions": questions,
        "rag_chain": rag_chain,
    }


# ------------------------------------------------------------------ #
# Sidebar
# ------------------------------------------------------------------ #
with st.sidebar:
    st.markdown("## ⚙️ Input")

    input_mode = st.radio(
        "Source",
        ["🔗 YouTube URL", "📁 Upload file"],
        horizontal=True,
        label_visibility="collapsed",
    )

    source = None
    uploaded = None
    if input_mode == "🔗 YouTube URL":
        source = st.text_input(
            "YouTube URL",
            placeholder="https://www.youtube.com/watch?v=...",
        ).strip()
    else:
        uploaded = st.file_uploader(
            "Audio / Video file",
            type=["mp3", "wav", "m4a", "mp4", "mkv", "webm", "mov"],
        )

    language = st.selectbox(
        "🌐 Language",
        ["english", "hinglish"],
        help="Hinglish = Hindi + English mix",
    )

    process_btn = st.button(
        "✨ Analyze", type="primary", use_container_width=True
    )

    if st.session_state.result:
        st.divider()
        if st.button("🗑️ Clear / New video", use_container_width=True):
            st.session_state.result = None
            st.session_state.messages = []
            st.rerun()

    st.divider()
    st.caption("Built with Streamlit • LangChain • RAG")

# ------------------------------------------------------------------ #
# Hero
# ------------------------------------------------------------------ #
st.markdown(
    """
    <div class="hero">
        <h1>🎬 AI Video Assistant</h1>
        <p>Kisi bhi video ya meeting ko upload karo — summary, action items,
        decisions aur chat sab kuch ek jagah.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ #
# Run pipeline
# ------------------------------------------------------------------ #
if process_btn:
    if input_mode == "🔗 YouTube URL" and not source:
        st.warning("Pehle YouTube URL daalo.")
    elif input_mode == "📁 Upload file" and uploaded is None:
        st.warning("Pehle koi file upload karo.")
    else:
        tmp_path = None
        try:
            if uploaded is not None:
                suffix = os.path.splitext(uploaded.name)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(uploaded.getbuffer())
                    tmp_path = tmp.name
                source = tmp_path

            st.session_state.messages = []
            st.session_state.result = run_pipeline_ui(source, language)
        except Exception as e:
            st.session_state.result = None
            st.error(f"❌ Kuch gadbad ho gayi: {e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

# ------------------------------------------------------------------ #
# Results
# ------------------------------------------------------------------ #
result = st.session_state.result

if result is None:
    st.markdown(
        """
        <div class="empty-state">
            <div class="big">📹</div>
            <h3>Shuru karne ke liye sidebar me video add karo</h3>
            <p>
                <span class="step-pill">1. Link / File</span>
                <span class="step-pill">2. Language</span>
                <span class="step-pill">3. Analyze ✨</span>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(f'<div class="result-title">📌 {result["title"]}</div>', unsafe_allow_html=True)

    # Metrics
    words = len(result["transcript"].split())
    read_min = max(1, round(words / 200))
    c1, c2, c3, c4 = st.columns(4)
    for col, num, lbl in [
        (c1, f"{words:,}", "Words"),
        (c2, f"~{read_min} min", "Read time"),
        (c3, language.title(), "Language"),
        (c4, len(st.session_state.messages) // 2, "Questions asked"),
    ]:
        col.markdown(
            f'<div class="metric-card"><div class="num">{num}</div>'
            f'<div class="lbl">{lbl}</div></div>',
            unsafe_allow_html=True,
        )

    st.write("")

    tab_sum, tab_act, tab_dec, tab_q, tab_tr, tab_chat = st.tabs(
        [
            "📋 Summary",
            "✅ Action Items",
            "🔑 Decisions",
            "❓ Open Questions",
            "📝 Transcript",
            "💬 Chat",
        ]
    )

    with tab_sum:
        with st.container(border=True):
            st.markdown(result["summary"])

    with tab_act:
        with st.container(border=True):
            st.markdown(result["action_items"])

    with tab_dec:
        with st.container(border=True):
            st.markdown(result["key_decisions"])

    with tab_q:
        with st.container(border=True):
            st.markdown(result["open_questions"])

    with tab_tr:
        search = st.text_input("🔍 Transcript me search karo", placeholder="keyword...")
        text = result["transcript"]
        if search:
            hits = [
                line for line in text.split("\n") if search.lower() in line.lower()
            ]
            st.caption(f"{len(hits)} matching line(s)")
            for h in hits:
                st.markdown(f"- {h}")
        else:
            st.text_area("Full transcript", text, height=400, label_visibility="collapsed")

    with tab_chat:
        st.caption("Is video / meeting ke baare me kuch bhi poocho.")

        # history
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"], avatar="🧑‍💻" if msg["role"] == "user" else "🤖"):
                st.markdown(msg["content"])

        if prompt := st.chat_input("Apna sawaal likho..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user", avatar="🧑‍💻"):
                st.markdown(prompt)

            with st.chat_message("assistant", avatar="🤖"):
                with st.spinner("Soch raha hoon..."):
                    try:
                        answer = ask_question(result["rag_chain"], prompt)
                    except Exception as e:
                        answer = f"❌ Error: {e}"
                st.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.rerun()

    # Download
    st.write("")
    st.download_button(
        "⬇️ Download full report (.md)",
        data=build_report(result),
        file_name="video_report.md",
        mime="text/markdown",
    )
