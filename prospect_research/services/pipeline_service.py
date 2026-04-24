import logging
import os
from typing import Optional, Tuple

from dotenv import load_dotenv

from ..core.graph import build_graph
from ..core.prospect import ProspectInfo
from ..core.state import ProspectState
from ..core.utils import find_cached_output, save_prospect_output
from ..core.prospect import ProspectInfo


load_dotenv()

logger = logging.getLogger(__name__)

_graph_app = build_graph()


def validate_env() -> list[str]:
    required = ["PDL_API_KEY", "ENRICH_API_KEY", "SERPAPI_API_KEY"]
    return [key for key in required if not os.getenv(key)]


def run_pipeline(
    payload,
    *,
    save_output: bool = True,
) -> Tuple[ProspectState, Optional[dict]]:
    """
    Mirror notebook flow:
    - Build ProspectInfo and ProspectState
    - Invoke graph
    - Optionally save output to JSON/Markdown
    """
    cached = find_cached_output(payload)
    if cached:
        logger.info("Cache hit for prospect '%s' (source=%s)", payload.name, cached["json_path"])
        data = cached["data"]
        prospect_input = data.get("prospect_input", {}) if isinstance(data, dict) else {}
        prospect = ProspectInfo(
            name=prospect_input.get("name") or payload.name,
            title=prospect_input.get("title") or payload.title,
            company=prospect_input.get("company") or payload.company,
            email=getattr(payload, "email", "") or "",
            company_website=prospect_input.get("company_website")
            or getattr(payload, "company_website", "")
            or "",
            linkedin_url=prospect_input.get("linkedin_url")
            or getattr(payload, "linkedin_url", "")
            or "",
        )

        state = ProspectState(
            prospect_info=prospect,
            search_results=data.get("search_results", []) or [],
            summary_text=data.get("summary"),
            profile_enrichment=data.get("profile_enrichment"),
            evaluation=data.get("evaluation"),
            confidence_score=data.get("confidence_score"),
            missing_fields=data.get("missing_fields", []) or [],
            retry_count=data.get("retry_count", 0) or 0,
        )

        output_files = (
            {"json_path": cached["json_path"], "md_path": cached["md_path"]}
            if save_output
            else None
        )

        return state, output_files
    missing = validate_env()
    if missing:
        logger.warning("Missing env vars: %s", ", ".join(missing))

    logger.info("Starting prospect pipeline for %s", payload.name)

    prospect = ProspectInfo(
        name=payload.name,
        title=payload.title,
        company=payload.company,
        email=payload.email,
        company_website=payload.company_website,
        linkedin_url=payload.linkedin_url,
    )
    state = ProspectState(prospect_info=prospect)
    final_state = _graph_app.invoke(state)

    output_files = None
    if save_output:
        output_files = save_prospect_output(final_state)
        logger.info("Saved outputs: %s", output_files)

    logger.info(
        "Finished execution. Evaluation=%s Confidence=%s",
        final_state.evaluation,
        final_state.confidence_score,
    )

    return final_state, output_files
