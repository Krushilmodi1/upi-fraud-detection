from contextlib import asynccontextmanager
import json
import os
import time

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from schemas.complaints import ComplaintTriageInput, ComplaintTriageResponse
from schemas.transactions import PredictionResponse, TransactionInput
from utils.explain import compute_top_shap_reasons
from utils.recommendations import get_recommendations
from utils.risk_score import get_decision, get_risk_score, get_risk_tier

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.getenv("MODEL_DIR", os.path.join(BASE_DIR, "..", "ml", "models"))

ml_model = None
ml_scaler = None
ml_iso_forest = None
ml_features = None
ml_metadata = None
ml_complaint_triage = None
ml_complaint_meta = None


def load_artifacts():
    global ml_model, ml_scaler, ml_iso_forest, ml_features, ml_metadata, ml_complaint_triage, ml_complaint_meta
    ml_model = joblib.load(os.path.join(MODEL_DIR, "xgboost_model.pkl"))
    ml_scaler = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))
    iso_path = os.path.join(MODEL_DIR, "isolation_forest.pkl")
    ml_iso_forest = joblib.load(iso_path) if os.path.exists(iso_path) else None
    triage_path = os.path.join(MODEL_DIR, "complaint_triage.pkl")
    ml_complaint_triage = joblib.load(triage_path) if os.path.exists(triage_path) else None
    with open(os.path.join(MODEL_DIR, "features.json"), encoding="utf-8") as f:
        ml_features = json.load(f)
    meta_path = os.path.join(MODEL_DIR, "model_metadata.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            ml_metadata = json.load(f)
    else:
        ml_metadata = {}
    triage_meta_path = os.path.join(MODEL_DIR, "complaint_triage_metadata.json")
    if os.path.exists(triage_meta_path):
        with open(triage_meta_path, encoding="utf-8") as f:
            ml_complaint_meta = json.load(f)
    else:
        ml_complaint_meta = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Loading ML models...")
    load_artifacts()
    print(f"Model loaded | Features: {len(ml_features)}")
    yield
    print("Shutting down...")


app = FastAPI(
    title="UPI FraudGuard ML API",
    description="Real-time UPI fraud detection using XGBoost with TreeSHAP explainability",
    version="2.0.0",
    lifespan=lifespan,
)

cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cors_origins],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _resolve_binary_flag(explicit_flag, raw_value, positive_tokens: tuple[str, ...]) -> int:
    if explicit_flag is not None:
        return int(explicit_flag)
    if isinstance(raw_value, str):
        return 1 if raw_value.strip().lower() in positive_tokens else 0
    if raw_value is not None:
        return 1 if int(raw_value) == 1 else 0
    return 0


def prepare_features(transaction: TransactionInput) -> tuple[pd.DataFrame, dict]:
    train_stats = (ml_metadata or {}).get("train_stats", {})
    amount_q95 = float(train_stats.get("amount_q95", 45000.0))
    amount_mean = float(train_stats.get("amount_mean", 4865.0))
    amount_std = float(train_stats.get("amount_std", 5000.0)) or 1.0

    amount = float(transaction.amount)
    hour = int(transaction.hour_of_day if transaction.hour_of_day is not None else 12)
    is_night = (
        int(transaction.is_night)
        if transaction.is_night is not None
        else (1 if (hour >= 22 or hour <= 5) else 0)
    )
    is_collection_request = _resolve_binary_flag(
        transaction.is_collection_request,
        transaction.transaction_type,
        ("collection_request", "collect", "1"),
    )
    is_pin_pasted = _resolve_binary_flag(
        transaction.is_pin_pasted,
        transaction.pin_entry_method,
        ("pasted", "paste", "1"),
    )

    vs_history = (
        transaction.amount_vs_sender_history
        if transaction.amount_vs_sender_history is not None
        else (
            transaction.amount_vs_user_mean
            if transaction.amount_vs_user_mean is not None
            else 1.0
        )
    )

    row = {
        "amount": amount,
        "amount_log": float(np.log1p(max(amount, 0.0))),
        "is_high_value": 1 if amount > amount_q95 else 0,
        "amount_zscore": (amount - amount_mean) / amount_std,
        "session_duration": float(transaction.session_duration or 0.0),
        "authentication_attempt_count": float(transaction.authentication_attempt_count or 1),
        "hour_of_day": float(hour),
        "is_night": is_night,
        "is_collection_request": is_collection_request,
        "is_pin_pasted": is_pin_pasted,
        "transaction_velocity": float(transaction.transaction_velocity or 0.0),
        "failed_transaction_count": float(transaction.failed_transaction_count or 0.0),
        "amount_vs_sender_history": float(vs_history),
    }

    input_df = pd.DataFrame([{f: row.get(f, 0.0) for f in ml_features}])
    input_df = input_df.replace([np.inf, -np.inf], 0.0).fillna(0.0)
    return input_df, row


@app.get("/")
def root():
    return {
        "message": "UPI FraudGuard ML API",
        "status": "running",
        "version": "2.0.0",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": ml_model is not None,
        "anomaly_detector_loaded": ml_iso_forest is not None,
        "features_count": len(ml_features) if ml_features else 0,
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(transaction: TransactionInput):
    if ml_model is None or ml_features is None:
        raise HTTPException(status_code=503, detail="ML model artifacts not loaded")
    try:
        start_time = time.perf_counter()
        input_df, raw_values = prepare_features(transaction)

        fraud_proba = float(ml_model.predict_proba(input_df)[0][1])
        threshold = float(
            (ml_metadata or {}).get("test_metrics", {}).get("threshold", 0.5)
        )
        is_fraud = fraud_proba >= threshold
        decision = get_decision(fraud_proba, threshold)
        risk_score = get_risk_score(fraud_proba)
        risk_tier = get_risk_tier(fraud_proba, threshold)

        anomaly_score = None
        if ml_iso_forest is not None and ml_scaler is not None:
            scaled = ml_scaler.transform(input_df)
            anomaly_score = round(float(-ml_iso_forest.decision_function(scaled)[0]), 4)

        top_reasons = compute_top_shap_reasons(ml_model, input_df, raw_values, top_k=4)
        recommendations = get_recommendations(risk_tier)
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return PredictionResponse(
            is_fraud=is_fraud,
            decision=decision,
            fraud_probability=round(fraud_proba, 4),
            risk_score=risk_score,
            risk_tier=risk_tier,
            threshold_used=round(threshold, 4),
            anomaly_score=anomaly_score,
            top_reasons=top_reasons,
            latency_ms=latency_ms,
            recommendations=recommendations,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recommendations/{risk_tier}")
def recommendations(risk_tier: str):
    if risk_tier not in ["Low", "Medium", "High"]:
        raise HTTPException(
            status_code=400, detail="risk_tier must be Low, Medium, or High"
        )
    return {
        "risk_tier": risk_tier,
        "recommendations": get_recommendations(risk_tier),
    }


INTENT_REPLY_TEMPLATES = {
    "unauthorized_fraud": (
        "URGENT FRAUD ESCALATION:\n"
        "• Call Cybercrime Helpline 1930 immediately and file a report at cybercrime.gov.in.\n"
        "• Freeze your UPI handle / debit card via your bank's official helpline.\n"
        "• Preserve UTR numbers, SMS alerts, and caller details for your bank fraud desk."
    ),
    "money_debited_pending": (
        "PENDING / FAILED DEBIT GUIDANCE:\n"
        "• Failed UPI debits typically auto-reverse within 24-48 hours.\n"
        "• Save the 12-digit UTR number and raise a dispute on npci.org.in (1800-120-1740) if unresolved after 48 hours."
    ),
    "wrong_transfer": (
        "WRONG UPI TRANSFER RECOVERY:\n"
        "• Contact your bank immediately with the UTR number to initiate a wrong-credit recall request.\n"
        "• If unresponsive after 5 business days, escalate via NPCI Dispute Redressal / RBI Ombudsman."
    ),
    "refund_dispute": (
        "MERCHANT REFUND TRACKING:\n"
        "• Obtain the Refund ARN / UTR from the merchant and allow 5-7 business days for settlement.\n"
        "• Raise a chargeback dispute with your issuing bank if timelines are exceeded."
    ),
    "account_kyc_help": (
        "UPI ACCOUNT & SECURITY GUIDANCE:\n"
        "• Never share your UPI PIN, OTP, or screen-sharing access (AnyDesk/TeamViewer).\n"
        "• Manage UPI PIN resets and daily caps directly inside your verified banking app."
    ),
}


@app.post("/triage-complaint", response_model=ComplaintTriageResponse)
def triage_complaint(payload: ComplaintTriageInput):
    if ml_complaint_triage is None:
        raise HTTPException(status_code=503, detail="Complaint triage model not loaded")
    try:
        start_time = time.perf_counter()
        combined_text = f"{payload.subject.strip()} {payload.description.strip()}"
        probas = ml_complaint_triage.predict_proba([combined_text])[0]
        classes = list(ml_complaint_triage.classes_)
        best_idx = int(np.argmax(probas))
        intent = str(classes[best_idx])
        confidence = round(float(probas[best_idx]), 4)

        priority_map = (ml_complaint_meta or {}).get("intent_priority_map", {})
        priority = priority_map.get(intent, "medium")

        amount = float(payload.amount or 0.0)
        if amount > 50000 or payload.category == "fraud" or intent == "unauthorized_fraud":
            priority = "high"
        elif amount > 5000 and priority == "low":
            priority = "medium"

        auto_resolvable = priority == "low" and payload.category != "fraud"
        suggested_reply = INTENT_REPLY_TEMPLATES.get(
            intent, INTENT_REPLY_TEMPLATES["account_kyc_help"]
        )
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return ComplaintTriageResponse(
            predicted_intent=intent,
            confidence=confidence,
            recommended_priority=priority,
            auto_resolvable=auto_resolvable,
            suggested_reply=suggested_reply,
            latency_ms=latency_ms,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/model-info")
def model_info():
    test_metrics = (ml_metadata or {}).get("test_metrics", {})
    return {
        "model_type": (ml_metadata or {}).get("model_type", "XGBoost Classifier"),
        "features": ml_features,
        "feature_count": len(ml_features) if ml_features else 0,
        "dataset": (ml_metadata or {}).get("dataset", {}),
        "cv_5fold_stratified_group": (ml_metadata or {}).get(
            "cv_5fold_stratified_group", {}
        ),
        "test_metrics": test_metrics,
        "comparison": (ml_metadata or {}).get("comparison", {}),
        "isolation_forest_anomaly": (ml_metadata or {}).get(
            "isolation_forest_anomaly", {}
        ),
        "feature_importances": (ml_metadata or {}).get("feature_importances", {}),
        "complaint_triage_nlp": ml_complaint_meta or {},
        # Backward-compatible flat percentage fields for existing consumers
        "accuracy": round(float(test_metrics.get("accuracy", 0.0)) * 100, 2),
        "precision": round(float(test_metrics.get("precision", 0.0)) * 100, 2),
        "recall": round(float(test_metrics.get("recall", 0.0)) * 100, 2),
        "f1_score": round(float(test_metrics.get("f1_score", 0.0)) * 100, 2),
        "roc_auc": test_metrics.get("roc_auc", 0.0),
        "pr_auc": test_metrics.get("pr_auc", 0.0),
    }
