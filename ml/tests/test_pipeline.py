import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from train import (  # noqa: E402
    FEATURE_NAMES,
    add_train_derived_features,
    build_base_features,
    find_optimal_threshold,
    recall_at_max_fpr,
)


def test_build_base_features_produces_clean_columns():
    sample = pd.DataFrame(
        [
            {
                "amount": 1500.0,
                "session_duration": 35.0,
                "authentication_attempt_count": 1,
                "transaction_time_of_day": 14,
                "transaction_type": "payment",
                "pin_entry_method": "manual",
                "transaction_velocity": 0,
                "failed_transaction_count": 0,
                "transaction_amount_vs_sender_history": 0.9,
            },
            {
                "amount": 48000.0,
                "session_duration": 10.0,
                "authentication_attempt_count": 4,
                "transaction_time_of_day": 2,
                "transaction_type": "collection_request",
                "pin_entry_method": "pasted",
                "transaction_velocity": 3,
                "failed_transaction_count": 2,
                "transaction_amount_vs_sender_history": 8.2,
            },
        ]
    )
    base = build_base_features(sample)
    assert list(base["is_night"]) == [0, 1]
    assert list(base["is_collection_request"]) == [0, 1]
    assert list(base["is_pin_pasted"]) == [0, 1]

    derived = add_train_derived_features(base, amount_q95=10000.0, amount_mean=5000.0, amount_std=2500.0)
    assert list(derived.columns) == FEATURE_NAMES
    assert list(derived["is_high_value"]) == [0, 1]


def test_threshold_and_fpr_helpers():
    y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    y_proba = np.array([0.05, 0.1, 0.2, 0.25, 0.7, 0.8, 0.9, 0.95])
    thresh, f1 = find_optimal_threshold(y_true, y_proba)
    assert 0.25 <= thresh <= 0.75
    assert f1 == 1.0

    rec_info = recall_at_max_fpr(y_true, y_proba, max_fpr=0.05)
    assert rec_info["fpr"] <= 0.05
    assert rec_info["recall"] == 1.0


def test_saved_metadata_contract():
    meta_path = ML_DIR / "models" / "model_metadata.json"
    assert meta_path.exists()
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta["feature_count"] == 13
    assert meta["test_metrics"]["roc_auc"] > 0.90
    assert meta["test_metrics"]["pr_auc"] > 0.85

    triage_meta_path = ML_DIR / "models" / "complaint_triage_metadata.json"
    assert triage_meta_path.exists()
    triage_meta = json.loads(triage_meta_path.read_text(encoding="utf-8"))
    assert triage_meta["dataset_size"] >= 100
    assert triage_meta["holdout_test"]["accuracy"] >= 0.75
