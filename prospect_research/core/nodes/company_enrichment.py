import logging

from ..state import ProspectState
from ..utils import fetch_company_enrichment  # your PDL fetch helper
from ..utils import classify_company_level
from ..utils import load_company_cache, save_company_cache, normalize_domain

logger = logging.getLogger(__name__)


def company_enrichment(state: ProspectState) -> ProspectState:

    logger.info("Running People Data Labs enrichment for Company")

    prospect = state.prospect_info

    domain = normalize_domain(prospect.company_website)

    cache = load_company_cache()

    # ---- 1️⃣ Check Cache ----
    if domain and domain in cache:
        logger.info(f"Company found in cache: {domain}")

        cached_data = cache[domain]

        state.company_enrichment = cached_data
        state.company_level = classify_company_level(
            cached_data.get("employee_count")
        )

        return state

    # ---- 2️⃣ Guard if no company data ----
    if not prospect.company and not domain:
        logger.info("No company info available for enrichment.")
        return state

    try:
        data = fetch_company_enrichment(prospect)
        company = data.get("data", {})

        if not company:
            logger.info("No enrichment data returned.")
            return state

        location = company.get("location", {})

        filtered_company = {
            "name": company.get("display_name") or company.get("name"),
            "industry": company.get("industry_v2") or company.get("industry"),
            "company_type": company.get("type"),
            "company_size": company.get("size"),
            "employee_count": company.get("employee_count"),
            "revenue_range": company.get("inferred_revenue"),
            "founded": company.get("founded"),
            "headline": company.get("headline"),
            "summary": company.get("summary"),
            "website": company.get("website"),
            "linkedin_url": company.get("linkedin_url"),
            "linkedin_followers": company.get("linkedin_follower_count"),
            "location": {
                "city": location.get("locality"),
                "region": location.get("region"),
                "country": location.get("country"),
            },
            "tags": company.get("tags", [])[:6],
        }

        # ---- Save to state ----
        state.company_enrichment = filtered_company
        state.company_level = classify_company_level(
            filtered_company.get("employee_count")
        )

        # ---- 3️⃣ Save to Cache ----
        if domain:
            cache[domain] = filtered_company
            save_company_cache(cache)

        logger.info(
            f"Company enrichment success: {filtered_company.get('name')}"
        )

    except Exception as e:
        logger.warning(f"Company enrichment failed: {e}")

    return state
