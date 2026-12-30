"""Single place to choose the LLM.

Pick the provider with LLM_PROVIDER (in .env locally, in Secrets on Streamlit Cloud):

    LLM_PROVIDER=gemini   (default)  needs GOOGLE_API_KEY   -> aistudio.google.com
    LLM_PROVIDER=groq                needs GROQ_API_KEY     -> console.groq.com
    LLM_PROVIDER=mistral             needs MISTRAL_API_KEY  (API needs a paid plan)
    LLM_PROVIDER=ollama              local only, no key

With Gemini, temporary errors (like 503 "high demand") are retried, then the
app falls back to a second Gemini model, and to Groq if GROQ_API_KEY is set.

Optional model overrides:
    GEMINI_MODEL, GEMINI_FALLBACK_MODEL, GROQ_MODEL, MISTRAL_MODEL, OLLAMA_MODEL
"""
import os

from dotenv import load_dotenv

load_dotenv()


def _gemini(model: str, temperature: float):
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=model,
        temperature=temperature,
        google_api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"),
        max_retries=2,
        timeout=120,
    )


def _groq(temperature: float):
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=temperature,
        max_retries=6,
        timeout=120,
    )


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
        return _groq(temperature)

    if provider == "mistral":
        from langchain_mistralai import ChatMistralAI

        return ChatMistralAI(
            model=os.getenv("MISTRAL_MODEL", "mistral-small-latest"),
            temperature=temperature,
            max_retries=6,
            timeout=120,
        )

    # Default: Google Gemini, with retries and fallbacks for busy servers
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    primary = _gemini(model, temperature).with_retry(
        stop_after_attempt=4, wait_exponential_jitter=True
    )

    fallbacks = []

    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-flash-lite-latest")
    if fallback_model and fallback_model != model:
        fallbacks.append(
            _gemini(fallback_model, temperature).with_retry(
                stop_after_attempt=3, wait_exponential_jitter=True
            )
        )

    if os.getenv("GROQ_API_KEY"):
        fallbacks.append(_groq(temperature))

    return primary.with_fallbacks(fallbacks) if fallbacks else primary