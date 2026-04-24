import logging

from ..state import ProspectState
from ..utils import (
    fetch_pdl_profile,
    fetch_enrich_profile,
    normalize_profile,
)

logger = logging.getLogger(__name__)

def profile_enrichment(state: ProspectState) -> ProspectState:

    logger.info("Running profile enrichment")

    prospect = state.prospect_info

    
    # ---------- TRY PDL ----------
    try:
        pdl_data = fetch_pdl_profile(prospect)

        if pdl_data and pdl_data.get("data"):
            normalized = normalize_profile(pdl_data["data"], "pdl")

            state.profile_enrichment = normalized
            state.linkedin_found = bool(normalized.get("linkedin_url"))

            logger.info("Profile found via PDL")
            return state

    except Exception as e:
        logger.warning(f"PDL failed: {e}")

    # ---------- FALLBACK ENRICH ----------
    try:
        enrich_data = fetch_enrich_profile(prospect)

        if enrich_data:
            normalized = normalize_profile(enrich_data, "enrich")

            state.profile_enrichment = normalized
            state.linkedin_found = bool(normalized.get("linkedin_url"))

            logger.info("Profile found via Enrich (fallback)")

    except Exception as e:
        logger.warning(f"Enrich failed: {e}")

    return state
