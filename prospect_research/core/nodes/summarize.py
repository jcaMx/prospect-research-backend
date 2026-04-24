from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import logging
from ..state import ProspectState
import json 



logger = logging.getLogger(__name__)


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

prompt = ChatPromptTemplate.from_messages([
    ("system",
     """You are a research assistant summarizing a business prospect.

Use the sources to produce a concise summary describing:
- who the person is
- their role and company
- what the company does
- notable insights about the company or industry

Return one clear paragraph."""),
    
    ("user", "Sources:\n{sources}")
])
def summarize_sources(state: ProspectState) -> ProspectState:
    logger.info("Summarizing sources with LLM")

    sources = []

    # Web search results
    if state.search_results:
        sources.extend(state.search_results)

    # Person enrichment
    if state.profile_enrichment:
        sources.append(
            "Profile enrichment:\n" +
            json.dumps(state.profile_enrichment, indent=2)
        )

    # Company enrichment
    if state.company_enrichment:
        sources.append(
            "Company enrichment:\n" +
            json.dumps(state.company_enrichment, indent=2)
        )

    # Bio text
    if state.bio_text:
        sources.append(
            "Bio:\n" +
            json.dumps(state.bio_text, indent=2)
        )

    if not sources:
        logger.info("No sources available for summarization.")
        return state

    response = llm.invoke(
        prompt.format_messages(
            sources="\n\n".join(sources)
        )
    )

    state.summary_text = response.content.strip()

    return state
