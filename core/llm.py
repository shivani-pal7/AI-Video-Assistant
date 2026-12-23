"""Single place to choose the LLM.

Default: Mistral API (works locally and on Streamlit Cloud).
To use local Ollama instead, put this in your .env:
    LLM_PROVIDER=ollama
Optional:
    MISTRAL_MODEL=mistral-small-latest
    OLLAMA_MODEL=gemma2:2b
"""
import os

from dotenv import load_dotenv

load_dotenv()


def get_llm(temperature: float = 0.0):
    provider = os.getenv("LLM_PROVIDER", "mistral").strip().lower()

    if provider == "ollama":
        # Imported only when needed, so cloud deploys don't need langchain-ollama
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "gemma2:2b"),
            temperature=temperature,
        )

    from langchain_mistralai import ChatMistralAI

    # Reads MISTRAL_API_KEY from env (.env locally, Secrets on Streamlit Cloud)
    return ChatMistralAI(
        model=os.getenv("MISTRAL_MODEL", "mistral-small-latest"),
        temperature=temperature,
        max_retries=6,   # retries on free-tier rate limits (429)
        timeout=120,
    )
