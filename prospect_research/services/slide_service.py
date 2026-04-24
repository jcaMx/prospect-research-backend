import json
import os
import re
from typing import Any
from urllib import error, request

from ..api.schemas import ProspectRequest


SLIDES_API_BASE_URL = os.getenv("SLIDES_API_BASE_URL", "http://localhost:8000")


class SlideServiceError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _coalesce(*values: Any) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
        if value not in (None, "", []):
            return str(value)
    return ""


def _get_nested(mapping: dict[str, Any] | None, *keys: str) -> Any:
    current: Any = mapping or {}
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _safe_name(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", ".", value.lower()).strip(".")
    return slug or "prospect"


def _fallback_email(name: str) -> str:
    return f"{_safe_name(name)}@local.invalid"


def _compact_location(value: Any) -> Any:
    if isinstance(value, str):
        return value
    if not isinstance(value, dict):
        return None

    compact: dict[str, Any] = {}
    for key in ("name", "locality", "city", "region", "country"):
        field = value.get(key)
        if field not in (None, ""):
            compact[key] = field
    return compact or None


def _compact_company(value: Any) -> Any:
    if isinstance(value, str):
        return value
    if not isinstance(value, dict):
        return None

    name = value.get("name")
    return {"name": name} if name else None


def _compact_school(value: Any) -> Any:
    if isinstance(value, str):
        return value
    if not isinstance(value, dict):
        return None

    name = value.get("name")
    return {"name": name} if name else None


def _compact_experience(experience: list[Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for item in experience[:4]:
        if not isinstance(item, dict):
            continue

        compact_item: dict[str, Any] = {}
        title = item.get("title")
        company = _compact_company(item.get("company"))
        start_date = item.get("start_date")
        end_date = item.get("end_date")

        if title:
            compact_item["title"] = title
        if company:
            compact_item["company"] = company
        if start_date:
            compact_item["start_date"] = start_date
        if end_date:
            compact_item["end_date"] = end_date
        if compact_item:
            items.append(compact_item)
    return items


def _compact_education(education: list[Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for item in education[:2]:
        if not isinstance(item, dict):
            continue

        compact_item: dict[str, Any] = {}
        school = _compact_school(item.get("school"))
        degree = item.get("degree")
        degrees = item.get("degrees") if isinstance(item.get("degrees"), list) else []
        majors = item.get("majors") if isinstance(item.get("majors"), list) else []

        if school:
            compact_item["school"] = school
        if degree:
            compact_item["degree"] = degree
        if degrees:
            compact_item["degrees"] = [str(value) for value in degrees[:3] if value]
        if majors:
            compact_item["majors"] = [str(value) for value in majors[:3] if value]
        if compact_item:
            items.append(compact_item)
    return items


def _build_source_snapshot(result: dict[str, Any]) -> dict[str, Any]:
    prospect_info = result.get("prospect_info") if isinstance(result.get("prospect_info"), dict) else {}
    profile = result.get("profile_enrichment") if isinstance(result.get("profile_enrichment"), dict) else {}
    company = result.get("company_enrichment") if isinstance(result.get("company_enrichment"), dict) else {}

    snapshot: dict[str, Any] = {}

    compact_prospect_info = {
        key: prospect_info.get(key)
        for key in ("name", "title", "company", "email", "company_website", "linkedin_url")
        if prospect_info.get(key) not in (None, "")
    }
    if compact_prospect_info:
        snapshot["prospect_info"] = compact_prospect_info

    compact_profile: dict[str, Any] = {}
    for key in ("full_name", "linkedin_url", "industry"):
        value = profile.get(key)
        if value not in (None, ""):
            compact_profile[key] = value

    location = _compact_location(profile.get("location"))
    if location:
        compact_profile["location"] = location

    skills = profile.get("skills") if isinstance(profile.get("skills"), list) else []
    if skills:
        compact_profile["skills"] = [str(skill) for skill in skills[:10] if skill]

    experience = _compact_experience(profile.get("experience") if isinstance(profile.get("experience"), list) else [])
    if experience:
        compact_profile["experience"] = experience

    education = _compact_education(profile.get("education") if isinstance(profile.get("education"), list) else [])
    if education:
        compact_profile["education"] = education

    if compact_profile:
        snapshot["profile_enrichment"] = compact_profile

    compact_company: dict[str, Any] = {}
    industry = company.get("industry")
    if industry not in (None, ""):
        compact_company["industry"] = industry

    company_location = _compact_location(company.get("location"))
    if company_location:
        compact_company["location"] = company_location

    if compact_company:
        snapshot["company_enrichment"] = compact_company

    summary = result.get("summary_text") or result.get("summary")
    if summary:
        snapshot["summary_text"] = summary

    return snapshot


def _summarize_experience(experience: list[Any]) -> str:
    highlights: list[str] = []
    for item in experience[:3]:
        if not isinstance(item, dict):
            continue
        title = _coalesce(_get_nested(item, "title", "name"), item.get("title"))
        company = _coalesce(_get_nested(item, "company", "name"), item.get("company"))
        start = _coalesce(item.get("start_date"))
        end = _coalesce(item.get("end_date"), "Present")

        parts = [part for part in [title, company] if part]
        if start or end:
            parts.append(f"{start or 'Unknown'} to {end}")
        if parts:
            highlights.append(" - ".join(parts))
    return "\n".join(highlights)


def _summarize_education(education: list[Any]) -> str:
    highlights: list[str] = []
    for item in education[:2]:
        if not isinstance(item, dict):
            continue
        school = _coalesce(_get_nested(item, "school", "name"), item.get("school"))
        degrees = item.get("degrees") if isinstance(item.get("degrees"), list) else []
        majors = item.get("majors") if isinstance(item.get("majors"), list) else []
        summary = ", ".join(part for part in [", ".join(degrees), ", ".join(majors), school] if part)
        if summary:
            highlights.append(summary)
    return "\n".join(highlights)


def build_slides_payload(prospect: ProspectRequest, result: dict[str, Any] | None = None) -> dict[str, Any]:
    result = result or {}
    prospect_info = result.get("prospect_info") if isinstance(result.get("prospect_info"), dict) else {}
    profile = result.get("profile_enrichment") if isinstance(result.get("profile_enrichment"), dict) else {}
    company = result.get("company_enrichment") if isinstance(result.get("company_enrichment"), dict) else {}

    name = _coalesce(prospect_info.get("name"), profile.get("full_name"), prospect.name)
    title = _coalesce(prospect_info.get("title"), prospect.title)
    company_name = _coalesce(prospect_info.get("company"), prospect.company)
    email = _coalesce(prospect_info.get("email"), prospect.email) or _fallback_email(name)
    linkedin_url = _coalesce(profile.get("linkedin_url"), prospect_info.get("linkedin_url"), prospect.linkedin_url)
    company_website = _coalesce(prospect_info.get("company_website"), prospect.company_website)
    summary = _coalesce(result.get("summary_text"), result.get("summary"))
    industry = _coalesce(profile.get("industry"), company.get("industry"))
    location = _coalesce(
        _get_nested(profile, "location", "name"),
        _get_nested(company, "location", "name"),
        _get_nested(profile, "location", "locality"),
    )
    skills = profile.get("skills") if isinstance(profile.get("skills"), list) else []
    experience = profile.get("experience") if isinstance(profile.get("experience"), list) else []
    education = profile.get("education") if isinstance(profile.get("education"), list) else []

    notes_parts = [
        f"Prospect: {name}",
        f"Title: {title or 'N/A'}",
        f"Company: {company_name or 'N/A'}",
        f"Industry: {industry or 'N/A'}",
        f"Location: {location or 'N/A'}",
        f"LinkedIn: {linkedin_url or 'N/A'}",
        f"Company website: {company_website or 'N/A'}",
    ]

    if skills:
        notes_parts.append("Top skills: " + ", ".join(str(skill) for skill in skills[:10]))

    experience_summary = _summarize_experience(experience)
    if experience_summary:
        notes_parts.append("Experience:\n" + experience_summary)

    education_summary = _summarize_education(education)
    if education_summary:
        notes_parts.append("Education:\n" + education_summary)

    return {
        "name": name,
        "email": email,
        "title": title,
        "company": company_name,
        "gender": "",
        "bio": summary or f"{name} is a prospect currently associated with {company_name}.",
        "notes": "\n\n".join(notes_parts),
        "linkedin_url": linkedin_url,
        "company_website": company_website,
        "source_result": _build_source_snapshot(result),
    }


def _json_request(method: str, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = request.Request(url, data=data, headers=headers, method=method)

    try:
        with request.urlopen(req, timeout=120) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"error": body or exc.reason}
        message = parsed.get("error") if isinstance(parsed, dict) else str(parsed)
        raise SlideServiceError(str(message), status_code=exc.code) from exc
    except error.URLError as exc:
        raise SlideServiceError(
            f"Could not reach slide generator at {SLIDES_API_BASE_URL}: {exc.reason}",
            status_code=502,
        ) from exc


def start_slide_generation(payload: dict[str, Any]) -> dict[str, Any]:
    return _json_request("POST", f"{SLIDES_API_BASE_URL}/api/presentation", payload)


def get_slide_status(request_id: str) -> dict[str, Any]:
    return _json_request("GET", f"{SLIDES_API_BASE_URL}/api/presentation/{request_id}")


def build_audio_download_path(request_id: str) -> str:
    return f"/prospect/slides/{request_id}/audio.zip"


def download_audio_zip(request_id: str) -> tuple[bytes, str, str]:
    req = request.Request(
        f"{SLIDES_API_BASE_URL}/api/presentation/{request_id}/audio.zip",
        headers={"Accept": "application/zip"},
        method="GET",
    )

    try:
        with request.urlopen(req, timeout=120) as response:
            body = response.read()
            content_type = response.headers.get_content_type() or "application/zip"
            disposition = response.headers.get("Content-Disposition", "")
            match = re.search(r'filename="?([^";]+)"?', disposition)
            filename = match.group(1) if match else f"{request_id}_audio_files.zip"
            return body, filename, content_type
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"error": body or exc.reason}
        message = parsed.get("error") if isinstance(parsed, dict) else str(parsed)
        raise SlideServiceError(str(message), status_code=exc.code) from exc
    except error.URLError as exc:
        raise SlideServiceError(
            f"Could not reach slide generator at {SLIDES_API_BASE_URL}: {exc.reason}",
            status_code=502,
        ) from exc
