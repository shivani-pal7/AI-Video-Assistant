from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.llm import get_llm as _get_llm


# 1. LLM (Mistral by default, Ollama if LLM_PROVIDER=ollama)
def get_llm():
    return _get_llm(temperature=0.3)


# 2. Split transcript into chunks
def split_transcript(transcript: str) -> list:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=3000,
        chunk_overlap=200
    )

    return splitter.split_text(transcript)


# 3. Video summarization
def summarize(transcript: str) -> str:

    if not transcript.strip():
        return "No transcript available."

    llm = get_llm()

    map_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Summarize this transcript portion. "
         "Include only important information."),
        ("human", "{text}")
    ])

    map_chain = map_prompt | llm | StrOutputParser()

    chunks = split_transcript(transcript)

    chunk_summaries = [
        map_chain.invoke({"text": chunk})
        for chunk in chunks
    ]

    combined = "\n\n".join(chunk_summaries)

    final_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Combine these partial summaries into one clear, "
         "well-organized video summary. Use bullet points. "
         "Do not add information that is not present."),
        ("human", "{text}")
    ])

    final_chain = final_prompt | llm | StrOutputParser()

    return final_chain.invoke({"text": combined})


# 4. Generate video title
def generate_title(transcript: str) -> str:

    if not transcript.strip():
        return "Untitled Video"

    llm = get_llm()

    title_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Generate a short, meaningful video title "
         "in maximum 8 words. Return only the title."),
        ("human", "{text}")
    ])

    title_chain = title_prompt | llm | StrOutputParser()

    return title_chain.invoke({"text": transcript[:3000]})


# 5. Extract important points
def extract_key_points(transcript: str) -> str:

    if not transcript.strip():
        return "No transcript available."

    llm = get_llm()

    chunks = split_transcript(transcript)

    prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Extract the most important learning points from "
         "this video transcript. Use numbered bullet points. "
         "Keep them simple and clear. Do not invent facts."),
        ("human", "{text}")
    ])

    chain = prompt | llm | StrOutputParser()

    chunk_points = [
        chain.invoke({"text": chunk})
        for chunk in chunks
    ]

    combined = "\n\n".join(chunk_points)

    final_prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Combine these points, remove repetition, "
         "and return the most important points in order."),
        ("human", "{text}")
    ])

    final_chain = final_prompt | llm | StrOutputParser()

    return final_chain.invoke({"text": combined})


# 6. Generate questions and answers
def generate_qa(transcript: str) -> str:

    if not transcript.strip():
        return "No transcript available."

    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Create 5 useful questions and answers based only "
         "on the provided video transcript. "
         "Use this format:\n"
         "Q1: Question\n"
         "Answer: Answer\n"
         "Do not invent information."),
        ("human", "{text}")
    ])

    chain = prompt | llm | StrOutputParser()

    return chain.invoke({"text": transcript[:10000]})
