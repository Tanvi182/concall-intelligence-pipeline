# (Enforces the exact JSON structure required by your assignment.) 
from pydantic import BaseModel, Field


class SegmentPerformance(BaseModel):
    segment: str
    notes: str


class KeyMetric(BaseModel):
    metric: str
    value: str
    context: str


class NotableQA(BaseModel):
    question: str
    answer: str
    asked_by: str = "Analyst"


class ConcallSummary(BaseModel):
    company: str
    scrip_code: str = ""
    nse_symbol: str = ""
    quarter: str = ""
    call_date: str = ""
    source: str  # "NSE" or "BSE"
    source_url: str
    tldr: list[str] = Field(default_factory=list)
    management_commentary: list[str] = Field(default_factory=list)
    guidance: list[str] = Field(default_factory=list)
    segment_performance: list[SegmentPerformance] = Field(default_factory=list)
    key_metrics: list[KeyMetric] = Field(default_factory=list)
    notable_qa: list[NotableQA] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    markdown_summary: str = ""