# evaluator.py

import json
from pathlib import Path
from typing import List
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

# Resolve prompt path relative to this script
PROMPT_PATH = Path(__file__).parent / "prompts" / "evaluate_information.md"

if not PROMPT_PATH.exists():
    raise FileNotFoundError(f"Prompt file not found: {PROMPT_PATH}")

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY not set in environment or .env file")


def load_prompt() -> ChatPromptTemplate:
    template = PROMPT_PATH.read_text()

    return ChatPromptTemplate.from_messages([
        ("system", "You are an analyst deciding whether enough information has been gathered."),
        ("human", template),
    ])


def build_evaluator(
    model: str = "gpt-4o-mini",
    temperature: float = 0,
):
    llm = ChatOpenAI(
        model=model,
        temperature=temperature,
        # API key is automatically read from OPENAI_API_KEY env var
    )

    prompt = load_prompt()

    # LCEL Runnable
    return prompt | llm


def evaluate(summary: str, sources: List[str]) -> dict:
    evaluator = build_evaluator()

    response = evaluator.invoke({
        "summary": summary,
        "sources": "\n".join(sources),
    })

    try:
        return json.loads(response.content)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"LLM returned invalid JSON:\n{response.content}"
        ) from e
