from __future__ import annotations

import numpy as np
import pandas as pd
import xgboost as xgb


def compute_top_shap_reasons(
    model: xgb.XGBClassifier,
    input_df: pd.DataFrame,
    raw_values: dict,
    top_k: int = 4,
) -> list[dict]:
    """
    Compute exact TreeSHAP feature contributions using XGBoost's native pred_contribs.
    Groups derived features (e.g. amount/amount_log/amount_zscore/is_high_value) into
    clean business drivers so explanations are concise and readable.
    """
    booster = model.get_booster()
    dmatrix = xgb.DMatrix(input_df)
    contribs = booster.predict(dmatrix, pred_contribs=True)[0]
    feature_contribs = dict(zip(input_df.columns, contribs[:-1]))

    amount_val = float(raw_values.get("amount", 0.0))
    auth_attempts = int(raw_values.get("authentication_attempt_count", 1))
    hour = int(raw_values.get("hour_of_day", 12))
    session_dur = float(raw_values.get("session_duration", 0.0))
    velocity = float(raw_values.get("transaction_velocity", 0.0))
    failed_cnt = int(raw_values.get("failed_transaction_count", 0))
    vs_hist = float(raw_values.get("amount_vs_sender_history", 1.0))
    is_collect = int(raw_values.get("is_collection_request", 0))
    is_pasted = int(raw_values.get("is_pin_pasted", 0))

    grouped = [
        (
            "authentication_attempt_count",
            f"Authentication attempts ({auth_attempts})",
            float(feature_contribs.get("authentication_attempt_count", 0.0)),
        ),
        (
            "amount",
            f"Transaction amount (₹{amount_val:,.0f})",
            float(
                feature_contribs.get("amount", 0.0)
                + feature_contribs.get("amount_log", 0.0)
                + feature_contribs.get("is_high_value", 0.0)
                + feature_contribs.get("amount_zscore", 0.0)
            ),
        ),
        (
            "is_collection_request",
            "UPI Collect Request" if is_collect else "Direct UPI Payment",
            float(feature_contribs.get("is_collection_request", 0.0)),
        ),
        (
            "is_pin_pasted",
            "Pasted PIN/credentials" if is_pasted else "Manual PIN entry",
            float(feature_contribs.get("is_pin_pasted", 0.0)),
        ),
        (
            "time_of_day",
            f"Transaction time ({hour:02d}:00 hrs)",
            float(
                feature_contribs.get("hour_of_day", 0.0)
                + feature_contribs.get("is_night", 0.0)
            ),
        ),
        (
            "session_duration",
            f"Session duration ({session_dur:.0f}s)",
            float(feature_contribs.get("session_duration", 0.0)),
        ),
        (
            "amount_vs_sender_history",
            f"Amount vs user average ({vs_hist:.1f}x)",
            float(feature_contribs.get("amount_vs_sender_history", 0.0)),
        ),
        (
            "transaction_velocity",
            f"Recent transaction velocity ({velocity:.0f})",
            float(feature_contribs.get("transaction_velocity", 0.0)),
        ),
        (
            "failed_transaction_count",
            f"Recent failed transactions ({failed_cnt})",
            float(feature_contribs.get("failed_transaction_count", 0.0)),
        ),
    ]

    grouped.sort(key=lambda item: abs(item[2]), reverse=True)

    reasons = []
    for key, label, impact in grouped[:top_k]:
        reasons.append(
            {
                "feature": key,
                "label": label,
                "shap_impact": round(float(impact), 4),
                "direction": "increases_risk" if impact >= 0 else "decreases_risk",
            }
        )
    return reasons
