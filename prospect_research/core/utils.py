# utils.py
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

from .prospect import ProspectInfo

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)

PDL_API_KEY = os.getenv("PDL_API_KEY")

ENRICH_API_KEY = os.getenv("ENRICH_API_KEY")


SERPAPI_SEARCH_URL = "https://serpapi.com/search.json"


# --------------------------
# SerpAPI helper functions
# --------------------------
def build_prospect_query(prospect) -> str:
    name_part = f'"{prospect.name}"'
    title_part = f'"{prospect.title}"' if prospect.title else ""
    company_part = f'"{prospect.company}"' if prospect.company else ""

    base_query = " ".join(
        part for part in [name_part, title_part, company_part] if part
    )

    # Optional domain restriction
    if getattr(prospect, "website", None):
        domain = (
            prospect.website
            .replace("http://", "")
            .replace("https://", "")
            .split("/")[0]
        )
        if domain:
            return f"{base_query} site:{domain}"

    return base_query


def execute_serp_search(
    query: str,
    api_key: str,
    *,
    max_results: int = 10,
    engine: str = "google",
    timeout_s: int = 30,
) -> Dict[str, Any]:
    """Run a SerpAPI search and return snippets + raw response metadata."""
    params = {
        "q": query,
        "api_key": api_key,
        "engine": engine,
        "num": max_results,
    }
    response = requests.get(SERPAPI_SEARCH_URL, params=params, timeout=timeout_s)
    response.raise_for_status()
    data = response.json()
    snippets = [
        result.get("snippet")
        for result in data.get("organic_results", [])[:max_results]
        if result.get("snippet")
    ]
    return {
        "snippets": snippets,
        "raw_response": data,
        "search_url": data.get("search_metadata", {}).get("google_url"),
    }


def format_organic_results(data: Dict[str, Any], max_results: int = 5) -> List[Dict[str, str]]:
    """Extract the top organic results into a friendly list for display."""
    formatted: List[Dict[str, str]] = []
    for result in data.get("organic_results", [])[:max_results]:
        formatted.append(
            {
                "title": result.get("title", ""),
                "link": result.get("link", ""),
                "snippet": result.get("snippet", ""),
            }
        )
    return formatted

# --------------------------
# Prompt helpers
# --------------------------
def escape_literal_braces(template_str: str) -> str:
    """Escape literal braces for LangChain templates while preserving variables."""
    var_pattern = re.compile(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}")
    escaped = []
    last_index = 0
    for match in var_pattern.finditer(template_str):
        start, end = match.span()
        escaped.append(template_str[last_index:start].replace("{", "{{").replace("}", "}}"))
        escaped.append(match.group(0))
        last_index = end
    escaped.append(template_str[last_index:].replace("{", "{{").replace("}", "}}"))
    return "".join(escaped)


def get_prompt_from_markdown(file_path: str, prompt_name: str) -> str:
    """Extract a prompt section (### Heading) from markdown and escape braces."""
    with open(file_path, "r", encoding="utf-8") as handle:
        content = handle.read()

    pattern = rf"(### {re.escape(prompt_name)}\n)([\s\S]*?)(?=\n### |\Z)"
    match = re.search(pattern, content)
    if not match:
        raise ValueError(f"Prompt section '{prompt_name}' not found in {file_path}")
    return escape_literal_braces(match.group(2).strip())


def load_prompts_from_markdown(file_path: str) -> Dict[str, str]:
    """Load all prompt sections from a markdown file into a dict."""
    with open(file_path, "r", encoding="utf-8") as handle:
        content = handle.read()

    sections = re.split(r"\n### ", content)
    prompts: Dict[str, str] = {}
    for section in sections[1:]:
        title, _, body = section.partition("\n")
        prompts[title.strip()] = escape_literal_braces(body.strip())
    return prompts


def load_prompt_messages_template(file_path: str, prompt_name: str, role: str = "system"):
    """Load a markdown prompt into a LangChain ChatPromptTemplate."""
    from langchain_core.prompts import ChatPromptTemplate

    raw_template = get_prompt_from_markdown(file_path, prompt_name)
    return ChatPromptTemplate.from_messages([(role, raw_template)])

# PROFILE ENRICHMENT
def normalize_profile(data: dict, source: str) -> dict:
    """
    Normalize PDL or Enrich response into a unified schema
    """

    if source == "pdl":
        return {
            "full_name": data.get("full_name"),
            "linkedin_url": data.get("linkedin_url"),
            "industry": data.get("industry"),
            "skills": data.get("skills", []),
            "experience": data.get("experience", []),
            "education": data.get("education", []),
            "source": "pdl"
        }

    elif source == "enrich":
        return {
            "full_name": data.get("full_name"),
            "linkedin_url": data.get("linkedin_url"),
            "industry": data.get("industry"),
            "skills": [],  # Enrich usually doesn't have this
            "experience": [],
            "education": [],
            "source": "enrich"
        }

    return {}

def fetch_enrich_profile(prospect): #ENRICH.SO

    endpoint = "https://api.enrich.so/v1/person"

    params = {
        "api_key": ENRICH_API_KEY,
        "name": prospect.name,
        "company": prospect.company,
        "email": prospect.email
    }

    params = {k: v for k, v in params.items() if v}

    response = requests.get(endpoint, params=params, timeout=30)
    response.raise_for_status()

    return response.json()

def fetch_pdl_profile(prospect):
    """
    Fetch enriched person data from People Data Labs.
    Uses multiple identifiers to improve matching.
    """

    endpoint = "https://api.peopledatalabs.com/v5/person/enrich"

    params = {
        "api_key": PDL_API_KEY,
        "profile": prospect.linkedin_url,
        "name": prospect.name,
        "company": prospect.company,
        "title": prospect.title,
        "company_domain": prospect.company_website
    }

    # Remove empty values
    params = {k: v for k, v in params.items() if v}

    response = requests.get(endpoint, params=params, timeout=30)
    response.raise_for_status()

    return response.json()


# compatibility alias used by gather_info

def fetch_person_enrichment(prospect):
    """Wrapper giving a generic name for the PDL enrichment function.
    Existing callers expect ``fetch_person_enrichment``; keep it working.
    """
    return fetch_pdl_profile(prospect)


# COMPANNY ENRICHMENT

def clean_domain(url):
    return (
        url.replace("https://", "")
        .replace("http://", "")
        .replace("www.", "")
        .split("/")[0]
    )

def classify_company_level(employee_count: int) -> str:
    """
    Classify company size level using employee count.
    """

    if not employee_count:
        return "unknown"

    if employee_count <= 5:
        return "sole_proprietor"

    if employee_count <= 50:
        return "small_business"

    if employee_count <= 250:
        return "mid_market"

    if employee_count <= 1000:
        return "upper_mid_market"

    return "enterprise"

def fetch_company_enrichment(prospect):    
    """
        Fetch enriched person data from People Data Labs.
        Uses multiple identifiers to improve matching.
        """
    endpoint = "https://api.peopledatalabs.com/v5/company/enrich"

    raw_company_website = prospect.company_website
    if raw_company_website:
        prospect.company_website = clean_domain(raw_company_website)
        
    params = {"api_key": PDL_API_KEY}

    if prospect.company_website:
        params["website"] = prospect.company_website

    elif prospect.company:
        params["name"] = prospect.company

    # Remove empty values
    params = {k: v for k, v in params.items() if v}

    response = requests.get(endpoint, params=params, timeout=30)
    response.raise_for_status()

    return response.json()


import json
from pathlib import Path

CACHE_FILE = BASE_DIR / "cache" / "company_cache.json"


def load_company_cache():
    if not CACHE_FILE.exists():
        return {}

    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_company_cache(cache):
    CACHE_FILE.parent.mkdir(exist_ok=True)

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def normalize_domain(domain: str) -> str:
    """
    Normalize company domains to avoid duplicate cache entries.
    """
    if not domain:
        return ""

    domain = domain.lower()
    domain = domain.replace("https://", "")
    domain = domain.replace("http://", "")
    domain = domain.replace("www.", "")
    return domain.split("/")[0]

def smart_title(text: str) -> str:
    """
    Capitalizes text while preserving acronyms like AI/ML.
    """
    if not text:
        return "N/A"

    words = text.split()

    formatted = []
    for w in words:
        # Keep acronyms (AI, ML, CEO, etc.)
        if w.isupper():
            formatted.append(w)
        elif "/" in w:
            # Handle AI/ML
            parts = w.split("/")
            formatted.append("/".join(p.upper() if len(p) <= 3 else p.capitalize() for p in parts))
        else:
            formatted.append(w.capitalize())

    return " ".join(formatted)

def save_prospect_output(
    state: Any,
    output_path: Optional[str] = None,
    *,
    filename: Optional[str] = None,
) -> str:
    """
    Save prospect output as BOTH:
    - JSON (raw data)
    - Markdown (human-readable)

    Returns:
        dict with paths:
        {
            "json_path": "...",
            "md_path": "..."
        }
    """
    if filename is not None:
        if output_path is not None:
            raise ValueError("Provide only one of 'output_path' or 'filename'.")
        output_path = filename

    if output_path is None:
        # Default filename: safe name + timestamp
        safe_name = state.prospect_info.name.replace(" ", "_")
        output_path = BASE_DIR / "output" / f"{safe_name}_prospect_output.json"

    json_path = Path(output_path)
    json_path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "prospect_input": {
            "name": state.prospect_info.name,
            "title": state.prospect_info.title,
            "company": state.prospect_info.company,
            "linkedin_url": getattr(state.prospect_info, "linkedin_url", None),
            "company_website": getattr(state.prospect_info, "company_website", None),
        },
        "summary": getattr(state, "summary_text", None),
        "search_results": getattr(state, "search_results", []),
        "profile_enrichment": getattr(state, "profile_enrichment", None),
        "evaluation": getattr(state, "evaluation", None),
        "confidence_score": getattr(state, "confidence_score", None),
        "missing_fields": getattr(state, "missing_fields", []),
        "retry_count": getattr(state, "retry_count", 0)
    }

 # ---------- SAVE JSON ----------
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # ---------- GENERATE MARKDOWN ----------
    try:
        md_output = generate_markdown_prospect(data)
    except Exception as e:
        md_output = f"# Error generating markdown\n\n{str(e)}"

    # ---------- SAVE MARKDOWN ----------
    md_path = json_path.with_suffix(".md")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_output)

    # ---------- RETURN PATHS ----------
    return {
        "json_path": str(json_path),
        "md_path": str(md_path),
    }


def generate_markdown_prospect(data: dict) -> str:
    """
    Clean Markdown generator for People Data Labs-style JSON.
    Handles nested structures safely.
    """

    # ---------- SAFE ACCESS ----------
    prospect = data.get("prospect_input", {})
    profile = data.get("profile_enrichment") or {}

    name = prospect.get("name", "N/A")
    role = prospect.get("title", "N/A")
    company = prospect.get("company", "N/A")

    industry = profile.get("industry", "N/A")
    location = profile.get("location_name") or "N/A"
    linkedin = profile.get("linkedin_url") or prospect.get("linkedin_url") or "N/A"

    summary = data.get("summary") or "No summary available."

    # ---------- SKILLS ----------
    skills = profile.get("skills", [])
    skills_md = "\n".join(f"- {smart_title(s)}" for s in skills[:7]) if skills else "- N/A"

    # ---------- EXPERIENCE ----------
    experiences = profile.get("experience", [])

    exp_lines = []
    for exp in experiences[:5]:
        title = smart_title(exp.get("title", {}).get("name", "N/A"))
        company_name = smart_title(exp.get("company", {}).get("name", "N/A"))

        start = exp.get("start_date") or ""
        end = exp.get("end_date") or "Present"

        exp_lines.append(f"- **{title}** — {company_name} ({start} – {end})")

    experience_md = "\n".join(exp_lines) if exp_lines else "- N/A"

    # ---------- EDUCATION ----------
    educations = profile.get("education", [])

    edu_lines = []
    seen = set()

    for edu in educations:
        school = smart_title(edu.get("school", {}).get("name", "N/A"))

        degrees = edu.get("degrees", [])
        degree_str = smart_title(", ".join(degrees)) if degrees else "N/A"

        majors = edu.get("majors", [])
        major_str = smart_title(", ".join(majors)) if majors else ""

        start = edu.get("start_date") or ""
        end = edu.get("end_date") or ""

        key = f"{school}-{degree_str}"
        if key in seen:
            continue
        seen.add(key)

        if major_str:
            edu_lines.append(f"- **{degree_str}** in {major_str} — {school} ({start} – {end})")
        else:
            edu_lines.append(f"- **{degree_str}** — {school} ({start} – {end})")

    education_md = "\n".join(edu_lines) if edu_lines else "- N/A"

    # ---------- MARKDOWN ----------
    return f"""# 👤 Prospect Profile: {name}

##  Basic Information
- **Name:** {name}  
- **Role:** {role}  
- **Company:** {company}  
- **Industry:** {industry}  
- **Location:** {location}  

---

##  Summary
{summary}

---

##  Key Skills
{skills_md}

---

##  Career Highlights
{experience_md}

---

##  Education
{education_md}

---

##  Online Presence
- LinkedIn: {linkedin}

---

##  Key Takeaways
- Experienced professional in **{industry}**
- Strong background in **operations, strategy, or technology**
- Relevant leadership and cross-industry experience
"""




# --------------------------
# Output caching helpers
# --------------------------
OUTPUT_DIR = BASE_DIR / "output"


def _normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""
    return " ".join(value.strip().lower().split())


def _normalize_url(value: Optional[str]) -> str:
    if not value:
        return ""
    v = value.strip().lower()
    v = v.replace('"', "").replace("'", "").replace(",", "").replace("\\", "")
    v = v.replace("https://", "").replace("http://", "").replace("www.", "")
    return v.rstrip("/")


def build_cache_key(
    *,
    name: Optional[str],
    title: Optional[str],
    company: Optional[str],
    linkedin_url: Optional[str],
    company_website: Optional[str],
) -> str:
    parts = [
        _normalize_text(name),
        _normalize_text(title),
        _normalize_text(company),
        _normalize_url(linkedin_url),
        _normalize_url(company_website),
    ]
    return "|".join(parts)


def build_cache_key_from_payload(payload: Any) -> str:
    return build_cache_key(
        name=getattr(payload, "name", None),
        title=getattr(payload, "title", None),
        company=getattr(payload, "company", None),
        linkedin_url=getattr(payload, "linkedin_url", None),
        company_website=getattr(payload, "company_website", None),
    )


def build_cache_key_from_output(data: dict) -> str:
    prospect = data.get("prospect_input", {}) if isinstance(data, dict) else {}
    return build_cache_key(
        name=prospect.get("name"),
        title=prospect.get("title"),
        company=prospect.get("company"),
        linkedin_url=prospect.get("linkedin_url"),
        company_website=prospect.get("company_website"),
    )


def _build_cache_fields_from_payload(payload: Any) -> dict:
    return {
        "name": _normalize_text(getattr(payload, "name", None)),
        "title": _normalize_text(getattr(payload, "title", None)),
        "company": _normalize_text(getattr(payload, "company", None)),
        "linkedin_url": _normalize_url(getattr(payload, "linkedin_url", None)),
        "company_website": _normalize_url(getattr(payload, "company_website", None)),
    }


def _build_cache_fields_from_output(data: dict) -> dict:
    prospect = data.get("prospect_input", {}) if isinstance(data, dict) else {}
    return {
        "name": _normalize_text(prospect.get("name")),
        "title": _normalize_text(prospect.get("title")),
        "company": _normalize_text(prospect.get("company")),
        "linkedin_url": _normalize_url(prospect.get("linkedin_url")),
        "company_website": _normalize_url(prospect.get("company_website")),
    }


def _is_cache_match(payload_fields: dict, output_fields: dict) -> bool:
    """
    Match only on fields provided in the payload (non-empty values).
    This allows a name-only search to match a cached record with extra details.
    """
    if not payload_fields.get("name"):
        return False

    for key, value in payload_fields.items():
        if not value:
            continue
        if value != output_fields.get(key, ""):
            return False

    return True


def find_cached_output(payload: Any) -> Optional[dict]:
    """
    Look for a cached output JSON whose prospect_input matches the payload.
    Returns a dict with loaded data and file paths if found.
    """
    if not OUTPUT_DIR.exists():
        logger.info("Cache lookup skipped: output dir missing (%s)", OUTPUT_DIR)
        return None

    payload_fields = _build_cache_fields_from_payload(payload)
    if not payload_fields.get("name"):
        logger.info("Cache lookup skipped: missing name in payload")
        return None

    logger.info("Cache lookup: %s", payload_fields)

    json_files = list(OUTPUT_DIR.glob("*.json"))
    if not json_files:
        logger.info("Cache lookup: no json files in %s", OUTPUT_DIR)
        return None

    for json_path in json_files:
        try:
            with open(json_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            continue

        output_fields = _build_cache_fields_from_output(data)
        if not _is_cache_match(payload_fields, output_fields):
            continue

        md_path = json_path.with_suffix(".md")
        logger.info("Cache hit: %s", json_path)
        return {
            "data": data,
            "json_path": str(json_path),
            "md_path": str(md_path),
        }

    logger.info("Cache miss after scanning %d file(s).", len(json_files))
    return None
