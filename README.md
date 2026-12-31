# 🎬 AI Video Assistant

Turn any video or meeting recording into a structured summary, action items, key decisions, open questions and a searchable transcript, then **chat with the video** and get answers grounded in what was actually said.

**Live demo:** [https://ai-video-assistant-n9lcwljgzckfqcvb8yqqn8.streamlit.app/]
(On the hosted demo, use **Upload file**. YouTube blocks downloads from cloud servers, so YouTube links work when you run the app locally.)

![App screenshot](<img width="1366" height="700" alt="image" src="https://github.com/user-attachments/assets/23edb1c9-3326-455a-b115-fe225313d53c" />
)


## ✨ Features

- **Two inputs:** a YouTube link or an uploaded audio/video file (mp3, wav, m4a, mp4, mkv, webm, mov)
- **Transcription:** Whisper (local, English) and Sarvam AI (Hinglish, and used on the cloud)
- **AI summary** of the whole video
- **Action items, key decisions and open questions** extracted automatically
- **Searchable transcript** with keyword filter
- **Chat with the video** using RAG (retrieval-augmented generation)
- **Download the full report** as Markdown
- **Pluggable LLM:** Gemini (default), Groq, Mistral or local Ollama, chosen with one setting

## 🧠 How it works

```
YouTube link / file
        │
        ▼
 yt-dlp + FFmpeg  →  WAV, split into 10-minute chunks
        │
        ▼
 Whisper / Sarvam AI  →  full transcript
        │
        ├──► LLM (Gemini via LangChain) → title, summary, action items,
        │                                  decisions, open questions
        │
        └──► split into chunks → embeddings (FastEmbed) → ChromaDB
                                                  │
                                    question → retrieve top chunks → LLM → answer
```

## 🛠️ Tech stack

Python · Streamlit · LangChain · Google Gemini · Sarvam AI · OpenAI Whisper · ChromaDB · FastEmbed · yt-dlp · FFmpeg · pydub

## 📁 Project structure

```
├── app.py                 # Streamlit app (main UI)
├── core/
│   ├── llm.py             # chooses the LLM provider
│   ├── transcriber.py     # Whisper / Sarvam AI transcription
│   ├── summarizer.py      # title and summary
│   ├── extractor.py       # action items, decisions, open questions
│   ├── vector_store.py    # chunking, embeddings, ChromaDB
│   └── rag_engine.py      # RAG chain for chat
├── utils/
│   └── audio_processor.py # download, convert and chunk audio
├── requirements.txt
└── packages.txt           # system packages for Streamlit Cloud (ffmpeg, nodejs)
```

## 🚀 Run locally

**1. Clone and install**

```bash
git clone https://github.com/shivani-pal7/AI-Video-Assistant.git
cd AI-Video-Assistant
pip install -r requirements.txt
```

Python 3.11 or 3.12 is recommended.

**2. Install FFmpeg**

- Windows: `winget install ffmpeg`
- macOS: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`

For YouTube links, also install a JavaScript runtime such as Deno (`winget install DenoLand.Deno`) so yt-dlp can read all formats.

**3. (Optional) Local Whisper for English**

```bash
pip install openai-whisper
```

Without it, all transcription goes through Sarvam AI.

**4. Create a `.env` file**

```env
SARVAM_API_KEY=your_sarvam_key
GOOGLE_API_KEY=your_gemini_key

# Optional
# LLM_PROVIDER=gemini        # gemini (default) | groq | mistral | ollama
# GROQ_API_KEY=your_groq_key # used as a fallback when Gemini is busy
# WHISPER_MODEL=small
```

Free keys: [Google AI Studio](https://aistudio.google.com) for Gemini, [Sarvam AI dashboard](https://dashboard.sarvam.ai) for transcription.

**5. Start the app**

```bash
python -m streamlit run app.py
```

## ☁️ Deploy on Streamlit Community Cloud

1. Push the repo to GitHub (never commit `.env`).
2. On [share.streamlit.io](https://share.streamlit.io) create an app with `app.py` as the main file and Python 3.11.
3. Add your keys under **Settings → Secrets**:

```toml
SARVAM_API_KEY = "your_sarvam_key"
GOOGLE_API_KEY = "your_gemini_key"
```

`packages.txt` installs FFmpeg and Node.js automatically.

## ⚠️ Known limitations

- **YouTube links on the hosted demo:** YouTube blocks downloads from cloud servers. Upload a file there, or run locally. Passing browser cookies (`YT_COOKIES` secret or `YT_COOKIES_FILE`) can help but is not guaranteed.
- **Free-tier limits:** Gemini and Sarvam have rate limits, so very long videos can be slow or hit temporary errors. The app retries and can fall back to another model.
- **Memory:** the free cloud tier has limited RAM, so keep hosted tests to short or medium videos.

## 🗺️ Ideas for the future

- Timestamps in the transcript and in chat answers
- Speaker labels
- Support for more languages
- Export to PDF

## 🙌 Feedback

Found a bug or have an idea? Open an issue or send a pull request.
