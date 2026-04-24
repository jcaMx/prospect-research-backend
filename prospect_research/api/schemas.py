from typing import Optional

from pydantic import BaseModel, Field


class ProspectRequest(BaseModel):
    name: str = Field(..., min_length=1)
    title: str = ""
    company: str = ""
    email: str = ""
    company_website: str = ""
    linkedin_url: str = ""

    class Config:
        extra = "ignore"


class OutputFiles(BaseModel):
    json_path: str
    md_path: str


class ProspectResponse(BaseModel):
    result: dict
    output_files: Optional[OutputFiles] = None


class SlidesRequest(ProspectRequest):
    result: Optional[dict] = None

    def to_prospect_request(self) -> ProspectRequest:
        return ProspectRequest.model_validate(
            self.model_dump(exclude={"result"})
        )
