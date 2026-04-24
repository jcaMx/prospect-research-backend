from typing import Optional, List, Any, Dict

from pydantic import BaseModel, Field, field_validator

from .prospect import ProspectInfo


class ProspectState(BaseModel):
    # Core input
    prospect_info: ProspectInfo
    

    @field_validator("prospect_info", mode="before")
    @classmethod
    def coerce_prospect_info(cls, value: Any) -> Any:
        # Accept equivalent Pydantic models imported from a different module path.
        if isinstance(value, BaseModel) and not isinstance(value, ProspectInfo):
            return value.model_dump()
        return value

    # Search process
    search_queries: List[str] = Field(default_factory=list)
    search_results: List[str] = Field(default_factory=list)

    summary_text: Optional[str] = None  # ✅ NEW

    retry_count: int = 0
    max_retries: int = 3

    
    # Collected evidence
    bio_text: Optional[str] = None
    linkedin_found: bool = False
    web_mentions: List[str] = Field(default_factory=list)

    # Person enrichment
    profile_enrichment: Optional[Dict] = None

    # Company enrichment
    company_enrichment: Optional[Dict] = None
    company_industry: Optional[str] = None
    company_size: Optional[str] = None
    company_level: Optional[str] = None
    company_domain: Optional[str] = None
    company_linkedin: Optional[str] = None

    # Evaluation (LLM-driven)
    evaluation: Optional[str] = None
    confidence_score: Optional[float] = None
    missing_fields: List[str] = Field(default_factory=list)
    ambiguity_flag: bool = False
    justification: Optional[str] = None

    # Final decision
    enough_information: Optional[bool] = None
    decision_reason: Optional[str] = None


REQUIRED_STATE_FIELDS = {
    "prospect_info",
    "retry_count",
    "max_retries",
    "linkedin_found",
    "bio_text",
    "search_results",
    "web_mentions",
    "profile_enrichment",
    "company_enrichment",
    "summary_text",
    "evaluation",
    "confidence_score",
    "enough_information",
    "missing_fields",
    "ambiguity_flag",
    "justification",
    "decision_reason",
}


def validate_state_schema(required_fields: Optional[set[str]] = None) -> None:
    """Fail fast if ProspectState is missing fields expected by core nodes."""
    required = required_fields or REQUIRED_STATE_FIELDS
    missing = sorted(set(required) - set(ProspectState.model_fields))
    if missing:
        raise AttributeError(
            "ProspectState missing required fields: " + ", ".join(missing)
        )
