"""Single place to choose the LLM.

Pick the provider with LLM_PROVIDER (in .env locally, in Secrets on Streamlit Cloud):

    LLM_PROVIDER=gemini   (default)  needs GOOGLE_API_KEY   -> aistudio.google.com
    LLM_PROVIDER=groq                needs GROQ_API_KEY     -> console.groq.com
    LLM_PROVIDER=mistral             needs MISTRAL_API_KEY  (API needs a paid plan)
    LLM_PROVIDER=ollama              local only, no key

Optional model overrides:
    GEMINI_MODEL, GROQ_MODEL, MISTRAL_MODEL, OLLAMA_MODEL
"""
import os

from dotenv import load_dotenv

load_dotenv()


def get_llm(temperature: float = 0.0):
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()

    if provider == "ollama":
        # Imported only when needed, so cloud deploys don't need langchain-ollama
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "gemma2:2b"),
            temperature=temperature,
        )

    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=temperature,
            max_retries=6,
            timeout=120,
        )

    if provider == "mistral":
        from langchain_mistralai import ChatMistralAI

        return ChatMistralAI(
            model=os.getenv("MISTRAL_MODEL", "mistral-small-latest"),
            temperature=temperature,
            max_retries=6,
            timeout=120,
        )

    # Default: Google Gemini
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
        temperature=temperature,
        google_api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"),
        max_retries=6,
        timeout=120,
    )
