from pydantic import BaseModel, Field
from typing import Literal, Optional, Union


class TransactionInput(BaseModel):
    amount: float = Field(..., gt=0, description="Transaction amount in INR")
    transaction_type: Optional[Union[int, str]] = Field(
        default=0,
        description="0 or 'payment' for normal payment; 1 or 'collection_request' for collect request",
    )
    pin_entry_method: Optional[Union[int, str]] = Field(
        default=0,
        description="0 or 'manual' for manual entry; 1 or 'pasted' for pasted credentials",
    )
    is_collection_request: Optional[int] = Field(default=None, ge=0, le=1)
    is_pin_pasted: Optional[int] = Field(default=None, ge=0, le=1)
    session_duration: Optional[float] = Field(default=30.0, ge=0)
    authentication_attempt_count: Optional[int] = Field(default=1, ge=1, le=20)
    hour_of_day: Optional[int] = Field(default=12, ge=0, le=23)
    is_night: Optional[int] = Field(default=None, ge=0, le=1)
    transaction_velocity: Optional[float] = Field(default=0.0, ge=0)
    failed_transaction_count: Optional[float] = Field(default=0.0, ge=0)
    amount_vs_sender_history: Optional[float] = Field(default=None, ge=0)

    # Backward-compatible optional fields accepted from older clients
    device_id: Optional[int] = 0
    location: Optional[int] = 0
    authentication_status: Optional[int] = 1
    day_of_week: Optional[int] = 0
    is_weekend: Optional[int] = 0
    month: Optional[int] = 1
    amount_log: Optional[float] = None
    is_high_value: Optional[int] = None
    amount_zscore: Optional[float] = None
    user_tx_count: Optional[int] = 1
    user_tx_mean_amount: Optional[float] = None
    amount_vs_user_mean: Optional[float] = None


class ShapReason(BaseModel):
    feature: str
    label: str
    shap_impact: float
    direction: Literal["increases_risk", "decreases_risk"]


class PredictionResponse(BaseModel):
    is_fraud: bool
    decision: Literal["ALLOW", "FLAG_REVIEW", "BLOCK"]
    fraud_probability: float
    risk_score: int
    risk_tier: str
    threshold_used: float
    anomaly_score: Optional[float] = None
    top_reasons: list[ShapReason]
    latency_ms: float
    recommendations: list[str]
