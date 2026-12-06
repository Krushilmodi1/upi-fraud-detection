import sys
from pathlib import Path

from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parents[1]
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from main import app  # noqa: E402


def test_root_and_health():
    with TestClient(app) as client:
        root_res = client.get("/")
        assert root_res.status_code == 200
        assert root_res.json()["status"] == "running"

        health_res = client.get("/health")
        assert health_res.status_code == 200
        payload = health_res.json()
        assert payload["status"] == "healthy"
        assert payload["model_loaded"] is True
        assert payload["anomaly_detector_loaded"] is True
        assert payload["features_count"] == 13


def test_model_info_returns_verified_metrics():
    with TestClient(app) as client:
        res = client.get("/model-info")
        assert res.status_code == 200
        data = res.json()
        assert data["feature_count"] == 13
        assert data["roc_auc"] > 0.90
        assert data["pr_auc"] > 0.85
        assert "cv_5fold_stratified_group" in data
        assert "test_metrics" in data


def test_predict_safe_transaction():
    with TestClient(app) as client:
        res = client.post(
            "/predict",
            json={
                "amount": 1250,
                "transaction_type": 0,
                "pin_entry_method": 0,
                "session_duration": 42,
                "authentication_attempt_count": 1,
                "hour_of_day": 14,
                "transaction_velocity": 0,
                "failed_transaction_count": 0,
                "amount_vs_sender_history": 0.8,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["is_fraud"] is False
        assert data["decision"] == "ALLOW"
        assert data["risk_tier"] == "Low"
        assert 0 <= data["risk_score"] <= 100
        assert len(data["top_reasons"]) == 4
        assert data["latency_ms"] >= 0
        assert data["anomaly_score"] is not None


def test_predict_high_risk_fraud_transaction():
    with TestClient(app) as client:
        res = client.post(
            "/predict",
            json={
                "amount": 42000,
                "transaction_type": 1,
                "pin_entry_method": 1,
                "session_duration": 12,
                "authentication_attempt_count": 4,
                "hour_of_day": 2,
                "transaction_velocity": 4,
                "failed_transaction_count": 2,
                "amount_vs_sender_history": 9.5,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["is_fraud"] is True
        assert data["decision"] == "BLOCK"
        assert data["risk_tier"] == "High"
        assert any(r["direction"] == "increases_risk" for r in data["top_reasons"])


def test_predict_supports_string_categories_and_legacy_aliases():
    with TestClient(app) as client:
        res = client.post(
            "/predict",
            json={
                "amount": 25000,
                "transaction_type": "collection_request",
                "pin_entry_method": "pasted",
                "authentication_attempt_count": 3,
                "hour_of_day": 23,
                "amount_vs_user_mean": 5.0,
            },
        )
        assert res.status_code == 200
        assert res.json()["is_fraud"] is True


def test_predict_rejects_non_positive_amount():
    with TestClient(app) as client:
        res = client.post("/predict", json={"amount": -50})
        assert res.status_code == 422


def test_recommendations_endpoint():
    with TestClient(app) as client:
        ok_res = client.get("/recommendations/High")
        assert ok_res.status_code == 200
        assert len(ok_res.json()["recommendations"]) > 0

        bad_res = client.get("/recommendations/Critical")
        assert bad_res.status_code == 400


def test_triage_complaint_fraud_and_low_priority():
    with TestClient(app) as client:
        fraud_res = client.post(
            "/triage-complaint",
            json={
                "subject": "OTP scam stole money",
                "description": "Someone called pretending to be bank support and took ₹25000",
                "category": "fraud",
                "amount": 25000,
            },
        )
        assert fraud_res.status_code == 200
        fraud_data = fraud_res.json()
        assert fraud_data["predicted_intent"] == "unauthorized_fraud"
        assert fraud_data["recommended_priority"] == "high"
        assert fraud_data["auto_resolvable"] is False
        assert 0.0 <= fraud_data["confidence"] <= 1.0

        refund_res = client.post(
            "/triage-complaint",
            json={
                "subject": "Order cancelled refund pending",
                "description": "Cancelled my e-commerce order last week, UPI refund still not credited",
                "category": "other",
                "amount": 1200,
            },
        )
        assert refund_res.status_code == 200
        refund_data = refund_res.json()
        assert refund_data["predicted_intent"] == "refund_dispute"
        assert refund_data["recommended_priority"] == "low"
        assert refund_data["auto_resolvable"] is True
