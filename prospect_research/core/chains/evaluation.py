import json
from pathlib import Path

from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)

prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "evaluate_information.md"
prompt = PromptTemplate(
    input_variables=["summary", "sources"],
    template=prompt_path.read_text(encoding="utf-8"),
)

evaluation_chain = prompt | llm
