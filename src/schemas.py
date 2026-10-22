from enum import Enum
from typing import Optional,Any
from datetime import datetime,timezone
from pydantic import BaseModel,Field,field_validator
from config.settings import MAX_TEXT_LENGTH,MAX_URL_LENGTH
class SourceType(str,Enum):
    EMAIL="EMAIL"; SMS="SMS"; TEXT="TEXT"; URL="URL"; MESSAGE_URL="MESSAGE_URL"; QR="QR"; MESSAGE_QR="MESSAGE_QR"; BROWSER="BROWSER"; API="API"; SIMULATOR="SIMULATOR"
class AnalysisInput(BaseModel):
    text: Optional[str]=None; url: Optional[str]=None; qr_image_base64: Optional[str]=None
    source_type: SourceType=SourceType.API; metadata: dict[str,Any]=Field(default_factory=dict)
    @field_validator("text")
    @classmethod
    def text_len(cls,v):
        if v is not None and len(v)>MAX_TEXT_LENGTH: raise ValueError("text exceeds limit")
        return v
    @field_validator("url")
    @classmethod
    def url_len(cls,v):
        if v is not None and len(v)>MAX_URL_LENGTH: raise ValueError("url exceeds limit")
        return v
class AnalysisResult(BaseModel):
    risk_score: Optional[float]=Field(None,ge=0,le=100); threat_level: Optional[str]=None
    text_analysis:dict[str,Any]=Field(default_factory=dict); url_analysis:dict[str,Any]=Field(default_factory=dict)
    cognitive_analysis:dict[str,Any]=Field(default_factory=dict); brand_analysis:dict[str,Any]=Field(default_factory=dict)
    domain_intelligence:dict[str,Any]=Field(default_factory=dict); qr_analysis:dict[str,Any]=Field(default_factory=dict)
    obfuscation_analysis:dict[str,Any]=Field(default_factory=dict); cais:dict[str,Any]=Field(default_factory=dict)
    explanations:list[str]=Field(default_factory=list); risk_contributions:dict[str,float]=Field(default_factory=dict)
    threat_graph:dict[str,Any]=Field(default_factory=dict); model_attribution:dict[str,Any]=Field(default_factory=dict)
    source_type:SourceType=SourceType.API; generated_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc)); warnings:list[str]=Field(default_factory=list)
