from typing import Literal, Optional
from pydantic import BaseModel, Field


class ComplaintTriageInput(BaseModel):
    subject: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    category: Optional[str] = "other"
    amount: Optional[float] = Field(default=0.0, ge=0)


class ComplaintTriageResponse(BaseModel):
    predicted_intent: str
    confidence: float
    recommended_priority: Literal["low", "medium", "high"]
    auto_resolvable: bool
    suggested_reply: str
    latency_ms: float
