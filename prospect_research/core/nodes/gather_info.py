from ..state import ProspectState
from ..utils import (
    build_prospect_query,
    execute_serp_search,
    format_organic_results,
    fetch_person_enrichment,
)

import os
from dotenv import load_dotenv

load_dotenv()
SERPAPI_API_KEY = os.environ.get("SERPAPI_API_KEY")

def gather_basic_info(state: ProspectState) -> ProspectState:
    """Gather real info with priority enrichment."""

    state.retry_count += 1
    retry = state.retry_count

    prospect = state.prospect_info

    # ---------------------------
    # Step 1: Try People Data Labs enrichment
    # ---------------------------
    if retry == 1:

        try:
            profile = fetch_person_enrichment(prospect)

            data = profile.get("data", {})

            if data:
                state.linkedin_found = True

                state.bio_text = (
                    data.get("summary")
                    or data.get("job_title")
                    or data.get("headline")
                )

                state.search_results.append(
                    f"PDL profile found for {data.get('full_name')}"
                )

                state.web_mentions.append(
                    f"{data.get('job_title')} at {data.get('job_company_name')}"
                )

                return state

        except Exception as e:
            state.search_results.append(f"PDL enrichment failed: {str(e)}")

    # ---------------------------
    # Step 2: Fallback to SerpAPI
    # ---------------------------
    query = build_prospect_query(prospect)

    if retry == 2:
        search_query = f"{query} site:linkedin.com"
    elif retry >= 3 and prospect.company_website:
        domain = prospect.company_website.replace("https://","").replace("http://","").split("/")[0]
        search_query = f"{query} site:{domain}"
    else:
        search_query = query

    try:
        search_result = execute_serp_search(search_query, SERPAPI_API_KEY, max_results=5)
        snippets = search_result.get("snippets", [])

        state.search_results.extend(snippets)
        state.web_mentions.extend(snippets)

    except Exception as e:
        state.search_results.append(f"Search failed: {str(e)}")

    return state
