# prospect.py
from dataclasses import dataclass, field
from typing import Optional
from typing import List
from pydantic import BaseModel, Field

class ProspectInfo(BaseModel):
    name: str
    title: str
    company: str
    email: str = ""
    company_website: str = ""
    linkedin_url: str = ""
    company_enrichment: Optional[dict] = None
    company_level: Optional[str] = None
    summary: str = ""
    sources: List[str] = Field(default_factory=list)
