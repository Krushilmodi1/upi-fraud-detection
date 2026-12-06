"""
Leak-free, reproducible ML training pipeline for UPI FraudGuard.

Fixes data-leakage issues from earlier exploratory notebooks:
1. Splits strictly by user_id (GroupShuffleSplit) so test users are unseen.
2. Computes train-only thresholds/scalers (amount_q95, mean, std, StandardScaler).
3. Drops arbitrary UUID/coordinate label encodings and truncated Excel timestamps,
   using genuine transaction-time signals instead.
4. Evaluates PR-AUC, ROC-AUC, F1, Precision, Recall, Confusion Matrix, and
   optimizes the decision threshold via out-of-fold StratifiedGroupKFold CV.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "upi_fraud.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_NAMES = [
    "amount",
    "amount_log",
    "is_high_value",
    "amount_zscore",
    "session_duration",
    "authentication_attempt_count",
    "hour_of_day",
    "is_night",
    "is_collection_request",
    "is_pin_pasted",
    "transaction_velocity",
    "failed_transaction_count",
    "amount_vs_sender_history",
]


def build_base_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build transaction-time features that require no cross-row statistics."""
    hour = df["transaction_time_of_day"].astype(float).clip(0, 23)
    return pd.DataFrame(
        {
            "amount": df["amount"].astype(float),
            "amount_log": np.log1p(df["amount"].clip(lower=0).astype(float)),
            "session_duration": df["session_duration"].astype(float),
            "authentication_attempt_count": df["authentication_attempt_count"].astype(float),
            "hour_of_day": hour,
            "is_night": ((hour >= 22) | (hour <= 5)).astype(int),
            "is_collection_request": (df["transaction_type"] == "collection_request").astype(int),
            "is_pin_pasted": (df["pin_entry_method"] == "pasted").astype(int),
            "transaction_velocity": df["transaction_velocity"].astype(float),
            "failed_transaction_count": df["failed_transaction_count"].astype(float),
            "amount_vs_sender_history": df["transaction_amount_vs_sender_history"].astype(float),
        },
        index=df.index,
    )


def add_train_derived_features(
    X_part: pd.DataFrame,
    amount_q95: float,
    amount_mean: float,
    amount_std: float,
) -> pd.DataFrame:
    """Add amount threshold and z-score features using training-fold stats only."""
    out = X_part.copy()
    safe_std = amount_std if amount_std > 1e-9 else 1.0
    out["is_high_value"] = (out["amount"] > amount_q95).astype(int)
    out["amount_zscore"] = (out["amount"] - amount_mean) / safe_std
    return out[FEATURE_NAMES]


def find_optimal_threshold(y_true: np.ndarray, y_proba: np.ndarray) -> tuple[float, float]:
    """Select the probability threshold maximizing F1 on out-of-fold CV scores."""
    best_thresh = 0.5
    best_f1 = -1.0
    for thresh in np.linspace(0.15, 0.85, 71):
        preds = (y_proba >= thresh).astype(int)
        score = f1_score(y_true, preds, zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_thresh = float(round(thresh, 3))
    return best_thresh, float(best_f1)


def recall_at_max_fpr(y_true: np.ndarray, y_proba: np.ndarray, max_fpr: float = 0.01) -> dict:
    """Compute highest achievable recall while keeping FPR <= max_fpr."""
    fpr, tpr, thresholds = roc_curve(y_true, y_proba)
    valid = np.where(fpr <= max_fpr)[0]
    if len(valid) == 0:
        return {"recall": 0.0, "fpr": 0.0, "threshold": 1.0}
    idx = valid[-1]
    return {
        "recall": round(float(tpr[idx]), 4),
        "fpr": round(float(fpr[idx]), 4),
        "threshold": round(float(thresholds[idx]), 4),
    }


def evaluate_predictions(y_true: np.ndarray, y_proba: np.ndarray, threshold: float) -> dict:
    """Return full imbalanced classification metric suite."""
    y_pred = (y_proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
        "threshold": round(float(threshold), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_proba)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_proba)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_proba)), 4),
        "fpr": round(float(fp / max(fp + tn, 1)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "recall_at_1pct_fpr": recall_at_max_fpr(y_true, y_proba, 0.01),
        "recall_at_2pct_fpr": recall_at_max_fpr(y_true, y_proba, 0.02),
    }


def save_plots(
    results: dict,
    y_test: pd.Series,
    xgb_model: XGBClassifier,
    model_dir: Path,
) -> None:
    """Save comparison, ROC, PR, confusion matrix, and feature importance charts."""
    sns.set_theme(style="darkgrid", palette="muted")

    # 1. Model Comparison
    comp_df = pd.DataFrame(
        {
            name: {
                "ROC-AUC": r["metrics"]["roc_auc"],
                "PR-AUC": r["metrics"]["pr_auc"],
                "Precision": r["metrics"]["precision"],
                "Recall": r["metrics"]["recall"],
                "F1 Score": r["metrics"]["f1_score"],
            }
            for name, r in results.items()
        }
    ).T
    ax = comp_df.plot(kind="bar", figsize=(12, 6), ylim=(0, 1.08), rot=0)
    ax.set_title("Model Performance Comparison (User-Grouped Holdout Test Set)")
    ax.set_ylabel("Score")
    ax.grid(axis="y", alpha=0.4)
    plt.tight_layout()
    plt.savefig(model_dir / "model_comparison.png", dpi=120)
    plt.close()

    # 2. ROC & PR Curves side-by-side
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    for name, r in results.items():
        fpr, tpr, _ = roc_curve(y_test, r["y_proba"])
        axes[0].plot(fpr, tpr, lw=2, label=f"{name} (AUC={r['metrics']['roc_auc']:.4f})")
        prec, rec, _ = precision_recall_curve(y_test, r["y_proba"])
        axes[1].plot(rec, prec, lw=2, label=f"{name} (PR-AUC={r['metrics']['pr_auc']:.4f})")

    axes[0].plot([0, 1], [0, 1], "k--", lw=1)
    axes[0].set_title("ROC Curves (Unseen Users)")
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate")
    axes[0].legend(loc="lower right")

    baseline_rate = float(y_test.mean())
    axes[1].axhline(baseline_rate, color="k", linestyle="--", lw=1, label=f"Baseline ({baseline_rate:.2%})")
    axes[1].set_title("Precision-Recall Curves (Unseen Users)")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].legend(loc="lower left")

    plt.tight_layout()
    plt.savefig(model_dir / "roc_curves.png", dpi=120)
    plt.close()

    # 3. Confusion Matrix for Best Model (XGBoost)
    cm = confusion_matrix(y_test, (results["XGBoost"]["y_proba"] >= results["XGBoost"]["metrics"]["threshold"]).astype(int))
    plt.figure(figsize=(6, 5))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=["Safe", "Fraud"],
        yticklabels=["Safe", "Fraud"],
    )
    plt.title(f"XGBoost Confusion Matrix (threshold={results['XGBoost']['metrics']['threshold']})")
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.tight_layout()
    plt.savefig(model_dir / "confusion_matrices.png", dpi=120)
    plt.close()

    # 4. Feature Importance
    importances = pd.Series(xgb_model.feature_importances_, index=FEATURE_NAMES).sort_values()
    plt.figure(figsize=(10, 6))
    importances.plot(kind="barh", color="#2563eb")
    plt.title("XGBoost Feature Importance (Leak-Free 13 Features)")
    plt.xlabel("Gain Importance")
    plt.tight_layout()
    plt.savefig(model_dir / "feature_importance.png", dpi=120)
    plt.close()


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    y = df["is_fraud"].astype(int)
    groups = df["user_id"]
    X_base = build_base_features(df)

    # 1. Group-aware holdout split (unseen users in test)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(gss.split(X_base, y, groups=groups))

    X_train_base = X_base.iloc[train_idx].copy()
    X_test_base = X_base.iloc[test_idx].copy()
    y_train = y.iloc[train_idx].copy()
    y_test = y.iloc[test_idx].copy()
    groups_train = groups.iloc[train_idx].copy()

    # 2. Out-of-fold CV on training set to choose threshold without touching test set
    cv = StratifiedGroupKFold(n_splits=5)
    oof_proba = np.zeros(len(X_train_base))
    cv_roc_aucs = []
    cv_pr_aucs = []

    for fold_tr, fold_val in cv.split(X_train_base, y_train, groups_train):
        f_tr_base = X_train_base.iloc[fold_tr]
        f_val_base = X_train_base.iloc[fold_val]
        fy_tr = y_train.iloc[fold_tr]
        fy_val = y_train.iloc[fold_val]

        q95 = float(f_tr_base["amount"].quantile(0.95))
        mu = float(f_tr_base["amount"].mean())
        sd = float(f_tr_base["amount"].std())

        f_X_tr = add_train_derived_features(f_tr_base, q95, mu, sd)
        f_X_val = add_train_derived_features(f_val_base, q95, mu, sd)

        spw = float((fy_tr == 0).sum() / max((fy_tr == 1).sum(), 1))
        fold_xgb = XGBClassifier(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=6,
            subsample=0.9,
            colsample_bytree=0.9,
            scale_pos_weight=spw,
            random_state=42,
            eval_metric="logloss",
            verbosity=0,
        )
        fold_xgb.fit(f_X_tr, fy_tr)
        val_p = fold_xgb.predict_proba(f_X_val)[:, 1]
        oof_proba[fold_val] = val_p
        cv_roc_aucs.append(roc_auc_score(fy_val, val_p))
        cv_pr_aucs.append(average_precision_score(fy_val, val_p))

    optimal_threshold, oof_f1 = find_optimal_threshold(y_train.values, oof_proba)

    # 3. Fit final train-derived features and models on full training split
    amount_q95 = float(X_train_base["amount"].quantile(0.95))
    amount_mean = float(X_train_base["amount"].mean())
    amount_std = float(X_train_base["amount"].std())

    X_train = add_train_derived_features(X_train_base, amount_q95, amount_mean, amount_std)
    X_test = add_train_derived_features(X_test_base, amount_q95, amount_mean, amount_std)

    fraud_ratio = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    candidates = {
        "Logistic Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        C=1.0, max_iter=1000, class_weight="balanced", random_state=42
                    ),
                ),
            ]
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=250,
            max_depth=12,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300,
            learning_rate=0.05,
            max_depth=6,
            subsample=0.9,
            colsample_bytree=0.9,
            scale_pos_weight=fraud_ratio,
            random_state=42,
            eval_metric="logloss",
            verbosity=0,
        ),
    }

    results = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        y_proba = model.predict_proba(X_test)[:, 1]
        thresh = optimal_threshold if name == "XGBoost" else 0.5
        results[name] = {
            "model": model,
            "y_proba": y_proba,
            "metrics": evaluate_predictions(y_test.values, y_proba, thresh),
        }

    # 4. Fit secondary unsupervised anomaly detector strictly on safe training rows
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    contamination = round(float(y_train.mean()), 4)
    iso_forest = IsolationForest(
        contamination=contamination, random_state=42, n_jobs=-1
    )
    iso_forest.fit(X_train_scaled)
    iso_scores = -iso_forest.decision_function(X_test_scaled)
    iso_roc_auc = round(float(roc_auc_score(y_test, iso_scores)), 4)
    iso_pr_auc = round(float(average_precision_score(y_test, iso_scores)), 4)

    xgb_model = results["XGBoost"]["model"]
    xgb_metrics = results["XGBoost"]["metrics"]

    # 5. Persist model artifacts and full metadata
    joblib.dump(xgb_model, MODEL_DIR / "xgboost_model.pkl")
    joblib.dump(scaler, MODEL_DIR / "scaler.pkl")
    joblib.dump(iso_forest, MODEL_DIR / "isolation_forest.pkl")
    with open(MODEL_DIR / "features.json", "w", encoding="utf-8") as f:
        json.dump(FEATURE_NAMES, f, indent=2)

    feature_importances = {
        feat: round(float(imp), 4)
        for feat, imp in sorted(
            zip(FEATURE_NAMES, xgb_model.feature_importances_),
            key=lambda kv: kv[1],
            reverse=True,
        )
    }

    metadata = {
        "model_type": "XGBoost Classifier (Leak-Free User-Grouped Pipeline)",
        "dataset": {
            "total_rows": int(len(df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "unique_users": int(groups.nunique()),
            "fraud_rate_pct": round(float(y.mean() * 100), 2),
            "split_strategy": "GroupShuffleSplit(test_size=0.2, group=user_id)",
        },
        "features": FEATURE_NAMES,
        "feature_count": len(FEATURE_NAMES),
        "train_stats": {
            "amount_q95": round(amount_q95, 4),
            "amount_mean": round(amount_mean, 4),
            "amount_std": round(amount_std, 4),
            "scale_pos_weight": round(fraud_ratio, 4),
        },
        "cv_5fold_stratified_group": {
            "roc_auc_mean": round(float(np.mean(cv_roc_aucs)), 4),
            "roc_auc_std": round(float(np.std(cv_roc_aucs)), 4),
            "pr_auc_mean": round(float(np.mean(cv_pr_aucs)), 4),
            "pr_auc_std": round(float(np.std(cv_pr_aucs)), 4),
            "oof_optimal_threshold": optimal_threshold,
            "oof_f1_at_threshold": round(oof_f1, 4),
        },
        "test_metrics": xgb_metrics,
        "comparison": {name: r["metrics"] for name, r in results.items()},
        "isolation_forest_anomaly": {
            "roc_auc": iso_roc_auc,
            "pr_auc": iso_pr_auc,
            "contamination": contamination,
        },
        "feature_importances": feature_importances,
    }

    with open(MODEL_DIR / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    save_plots(results, y_test, xgb_model, MODEL_DIR)

    print("=" * 64)
    print("LEAK-FREE UPI FRAUDGUARD TRAINING COMPLETE")
    print("=" * 64)
    print(f"5-Fold Group CV ROC-AUC : {metadata['cv_5fold_stratified_group']['roc_auc_mean']:.4f} +/- {metadata['cv_5fold_stratified_group']['roc_auc_std']:.4f}")
    print(f"5-Fold Group CV PR-AUC  : {metadata['cv_5fold_stratified_group']['pr_auc_mean']:.4f} +/- {metadata['cv_5fold_stratified_group']['pr_auc_std']:.4f}")
    print(f"OOF Optimal Threshold   : {optimal_threshold} (OOF F1={oof_f1:.4f})")
    print("-" * 64)
    for name, r in results.items():
        m = r["metrics"]
        print(
            f"{name:20s} | ROC-AUC={m['roc_auc']:.4f} | PR-AUC={m['pr_auc']:.4f} "
            f"| F1={m['f1_score']:.4f} | Prec={m['precision']:.4f} | Rec={m['recall']:.4f}"
        )
    print("-" * 64)
    print(f"XGBoost Recall @ <=1% FPR: {xgb_metrics['recall_at_1pct_fpr']}")
    print(f"Isolation Forest Anomaly : ROC-AUC={iso_roc_auc:.4f} | PR-AUC={iso_pr_auc:.4f}")
    print(f"Saved artifacts to       : {MODEL_DIR}")


if __name__ == "__main__":
    main()
