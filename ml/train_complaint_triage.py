"""
Train and evaluate a lightweight TF-IDF + LogisticRegression classifier
for Indian UPI complaint intent detection and priority triage.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "upi_complaints.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

COMPLAINT_SAMPLES: list[tuple[str, str]] = [
    # unauthorized_fraud (high)
    ("Someone called pretending to be SBI support and asked my OTP, ₹25000 debited", "unauthorized_fraud"),
    ("Scammer sent a QR code on OLX saying scan to receive money and took ₹18000", "unauthorized_fraud"),
    ("Clicked a fake KYC update SMS link and money got stolen from my UPI account", "unauthorized_fraud"),
    ("Fraudster asked me to install AnyDesk app and transferred ₹45000 without permission", "unauthorized_fraud"),
    ("Unauthorized debit of ₹12000 from my PhonePe wallet at 2 AM", "unauthorized_fraud"),
    ("Received fake lottery prize message and got cheated out of ₹9500 via collect request", "unauthorized_fraud"),
    ("My UPI account was hacked after sharing screen on TeamViewer", "unauthorized_fraud"),
    ("Unknown person sent collect request claiming cashback and deducted ₹15000", "unauthorized_fraud"),
    ("Phishing link stole my banking credentials and emptied ₹38000", "unauthorized_fraud"),
    ("Got scammed in a part time Telegram job task and lost ₹22000 via UPI", "unauthorized_fraud"),
    ("Fake customer care number from Google asked my UPI PIN and debited ₹30000", "unauthorized_fraud"),
    ("Someone impersonated my friend on WhatsApp and cheated ₹14000 urgently", "unauthorized_fraud"),
    ("Unauthorized payment approved after fake income tax refund link", "unauthorized_fraud"),
    ("QR code scan fraud at fake merchant shop took ₹8500", "unauthorized_fraud"),
    ("Caller threatened account block for expired KYC and tricked me into paying ₹19000", "unauthorized_fraud"),
    ("Remote access app installed by scammer caused unauthorized UPI debit", "unauthorized_fraud"),
    ("Stolen money through fake Electricity Bill disconnect SMS link", "unauthorized_fraud"),
    ("Suspicious collect request auto approved and ₹27500 stolen", "unauthorized_fraud"),
    ("Fake courier delivery fee link hacked my GPay account", "unauthorized_fraud"),
    ("UPI PIN compromised after phishing call, lost ₹49000", "unauthorized_fraud"),
    ("Scammer posed as army buyer on marketplace and defrauded me", "unauthorized_fraud"),
    ("Fraudulent transaction via fake Paytm cashback website", "unauthorized_fraud"),
    ("Account compromised, multiple unauthorized UPI transfers overnight", "unauthorized_fraud"),
    ("Cheated by fake loan app asking processing fee and stealing contacts", "unauthorized_fraud"),

    # money_debited_pending (medium)
    ("Amount ₹2400 debited from my bank account but merchant says payment failed", "money_debited_pending"),
    ("Money deducted from HDFC account via GPay yet receiver did not receive it", "money_debited_pending"),
    ("UPI transaction stuck in processing state for 6 hours after debit", "money_debited_pending"),
    ("Payment failed due to bank server down but ₹5000 got deducted", "money_debited_pending"),
    ("Transaction shows pending in PhonePe while amount is debited from passbook", "money_debited_pending"),
    ("Paid electricity bill via BHIM, money deducted twice and status pending", "money_debited_pending"),
    ("Amount debited during network error, receiver says no credit received", "money_debited_pending"),
    ("UPI transfer timed out at checkout but ₹3200 cut from bank balance", "money_debited_pending"),
    ("Server busy error on SBI UPI yet ₹1800 deducted from account", "money_debited_pending"),
    ("Transaction failed with UTR generated and money still not reversed", "money_debited_pending"),
    ("Paid cab driver by UPI, payment pending on app though bank SMS arrived", "money_debited_pending"),
    ("Recharge failed on Paytm but ₹799 debited from savings account", "money_debited_pending"),
    ("Money stuck in transit after UPI server timeout yesterday", "money_debited_pending"),
    ("Debited ₹4500 for grocery order, app shows payment awaiting confirmation", "money_debited_pending"),
    ("UPI transaction declined at POS terminal but amount was deducted", "money_debited_pending"),
    ("48 hours passed and failed UPI transaction reversal has not arrived", "money_debited_pending"),
    ("Bank SMS confirmed debit while merchant dashboard shows transaction failed", "money_debited_pending"),
    ("Double debit happened due to slow internet during UPI checkout", "money_debited_pending"),
    ("Pending UPI payment since morning, funds blocked from bank account", "money_debited_pending"),
    ("Transaction failed after entering PIN yet amount deducted", "money_debited_pending"),
    ("UTR number generated for failed ticket booking, amount not credited back", "money_debited_pending"),
    ("Money cut from Kotak bank during UPI transfer, status still processing", "money_debited_pending"),
    ("Receiver bank server unavailable, amount debited from my end", "money_debited_pending"),
    ("UPI payment stuck between sender and beneficiary bank", "money_debited_pending"),

    # wrong_transfer (medium)
    ("Accidentally sent ₹3500 to wrong UPI ID due to typing mistake", "wrong_transfer"),
    ("Transferred money to wrong phone number on Google Pay by mistake", "wrong_transfer"),
    ("Sent ₹6000 to an old contact with similar name instead of my vendor", "wrong_transfer"),
    ("Entered wrong VPA handle and transferred funds to unknown recipient", "wrong_transfer"),
    ("Mistakenly paid wrong merchant QR code at the shop counter", "wrong_transfer"),
    ("Sent payment twice to the same friend by mistake and need reversal", "wrong_transfer"),
    ("Wrong account transfer via UPI phone number lookup, receiver not answering", "wrong_transfer"),
    ("Typed one wrong digit in mobile number and sent ₹2200 to stranger", "wrong_transfer"),
    ("Accidentally selected wrong beneficiary in PhonePe quick transfer", "wrong_transfer"),
    ("Paid ₹4000 to wrong person and want bank dispute for recovery", "wrong_transfer"),
    ("Wrong UPI transfer happened because auto-complete picked old ID", "wrong_transfer"),
    ("Sent rent amount to previous landlord UPI ID accidentally", "wrong_transfer"),
    ("Mistaken transfer of ₹7500 to wrong @okaxis handle", "wrong_transfer"),
    ("Transferred to inactive mobile number linked to another person UPI", "wrong_transfer"),
    ("Sent extra zero by mistake, paid ₹10000 instead of ₹1000", "wrong_transfer"),
    ("Wrongly sent money via collect request typo to unknown recipient", "wrong_transfer"),
    ("Paid wrong shopkeeper nearby and need NPCI wrong credit chargeback help", "wrong_transfer"),
    ("Accidentally transferred funds to wrong bank linked UPI ID", "wrong_transfer"),
    ("Mistaken payment to wrong @ybl handle, how to raise dispute", "wrong_transfer"),
    ("Transferred ₹1500 to wrong recipient from recent contacts list", "wrong_transfer"),
    ("Wrong recipient credited via UPI, requesting bank recall procedure", "wrong_transfer"),
    ("Sent money to wrong person on Paytm, need steps to recover", "wrong_transfer"),
    ("Typo in receiver VPA caused ₹2800 transfer to stranger", "wrong_transfer"),
    ("Wrong UPI payment sent in hurry, need dispute guidance", "wrong_transfer"),

    # refund_dispute (low)
    ("Cancelled food order 5 days ago and merchant refund not credited yet", "refund_dispute"),
    ("E-commerce order returned last week, UPI refund still pending", "refund_dispute"),
    ("Flight ticket cancelled but refund of ₹4200 has not reached my bank", "refund_dispute"),
    ("Merchant promised cashback and refund within 3 days, still waiting", "refund_dispute"),
    ("Charged twice for subscription, merchant approved refund not received", "refund_dispute"),
    ("Movie ticket booking cancelled automatically, waiting for UPI refund", "refund_dispute"),
    ("Seller issued refund reference number 6 days back, amount not in bank", "refund_dispute"),
    ("Hotel booking cancelled within free window, refund delayed beyond 7 days", "refund_dispute"),
    ("Cashback reward credited failed on UPI app after eligible payment", "refund_dispute"),
    ("Disputing merchant overcharge, partial refund still missing", "refund_dispute"),
    ("Returned damaged product, store says refund processed to source UPI", "refund_dispute"),
    ("Train ticket auto-cancelled by IRCTC, refund tracking status unclear", "refund_dispute"),
    ("Refund ARN provided by merchant but bank account shows no credit", "refund_dispute"),
    ("Promotional cashback not received for utility bill payment", "refund_dispute"),
    ("Cancelled online shopping cart order, refund delayed over a week", "refund_dispute"),
    ("App wallet refund not transferred back to linked UPI bank account", "refund_dispute"),
    ("Merchant says refund initiated 10 business days ago via Razorpay UPI", "refund_dispute"),
    ("Need status of pending UPI refund for cancelled cab ride", "refund_dispute"),
    ("Duplicate merchant billing dispute, refund still awaited", "refund_dispute"),
    ("Overcharged at fuel pump, awaiting reversal to UPI ID", "refund_dispute"),
    ("Subscription cancelled before renewal, asking for UPI refund timeline", "refund_dispute"),
    ("Failed wallet load refund not settled back to bank", "refund_dispute"),
    ("Refund delay complaint against online store for returned item", "refund_dispute"),
    ("Cashback voucher expired after failed UPI settlement", "refund_dispute"),

    # account_kyc_help (low)
    ("How do I reset my forgotten UPI PIN without debit card", "account_kyc_help"),
    ("Daily UPI transaction limit of ₹100000 reached, when does it reset", "account_kyc_help"),
    ("Unable to link new bank account in BHIM UPI app", "account_kyc_help"),
    ("Getting SIM verification error while setting up UPI on new phone", "account_kyc_help"),
    ("How to change default primary bank account for receiving UPI payments", "account_kyc_help"),
    ("UPI Lite activation failing with bank eligibility message", "account_kyc_help"),
    ("Need help setting up a custom UPI ID alias for privacy", "account_kyc_help"),
    ("How can I check if a merchant UPI ID is verified before paying", "account_kyc_help"),
    ("App keeps asking to re-verify mobile number after OS update", "account_kyc_help"),
    ("What is the cooling period limit after changing UPI PIN", "account_kyc_help"),
    ("How to enable UPI international payments before travelling abroad", "account_kyc_help"),
    ("Forgot login passcode for FraudGuard dashboard profile", "account_kyc_help"),
    ("Cannot find UTR number in my transaction history screenshot", "account_kyc_help"),
    ("How to disable auto-pay mandate for an old OTT subscription", "account_kyc_help"),
    ("UPI app showing invalid MPIN error even after resetting PIN", "account_kyc_help"),
    ("Need guidance on enabling two factor security on banking apps", "account_kyc_help"),
    ("How to update registered mobile number linked with bank UPI", "account_kyc_help"),
    ("Difference between UPI payment and collect request safety settings", "account_kyc_help"),
    ("General question about RBI rules for UPI transaction limits", "account_kyc_help"),
    ("How to check complaint status and download evidence PDF", "account_kyc_help"),
    ("Bank account freeze removal procedure after accidental wrong PIN", "account_kyc_help"),
    ("Want to know official NPCI and cybercrime helpline numbers", "account_kyc_help"),
    ("UPI ID handle verification query for @okhdfcbank", "account_kyc_help"),
    ("How to temporarily lower my daily UPI transfer cap", "account_kyc_help"),
]

INTENT_PRIORITY_MAP = {
    "unauthorized_fraud": "high",
    "money_debited_pending": "medium",
    "wrong_transfer": "medium",
    "refund_dispute": "low",
    "account_kyc_help": "low",
}


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    lowercase=True,
                    stop_words="english",
                    sublinear_tf=True,
                    min_df=1,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    C=3.0,
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )


def main() -> None:
    df = pd.DataFrame(COMPLAINT_SAMPLES, columns=["text", "intent"])
    df.to_csv(DATA_PATH, index=False)

    X = df["text"]
    y = df["intent"]

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_acc = cross_val_score(build_pipeline(), X, y, cv=cv, scoring="accuracy")
    cv_f1 = cross_val_score(build_pipeline(), X, y, cv=cv, scoring="f1_macro")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    eval_pipe = build_pipeline()
    eval_pipe.fit(X_tr, y_tr)
    y_pred = eval_pipe.predict(X_te)

    test_acc = float(accuracy_score(y_te, y_pred))
    test_f1 = float(f1_score(y_te, y_pred, average="macro"))

    # Fit final pipeline on full curated corpus for production serving
    final_pipe = build_pipeline()
    final_pipe.fit(X, y)

    joblib.dump(final_pipe, MODEL_DIR / "complaint_triage.pkl")

    metadata = {
        "model_type": "TF-IDF (1-2 ngrams) + Logistic Regression",
        "dataset_size": int(len(df)),
        "classes": sorted(df["intent"].unique().tolist()),
        "intent_priority_map": INTENT_PRIORITY_MAP,
        "cv_5fold": {
            "accuracy_mean": round(float(cv_acc.mean()), 4),
            "accuracy_std": round(float(cv_acc.std()), 4),
            "macro_f1_mean": round(float(cv_f1.mean()), 4),
            "macro_f1_std": round(float(cv_f1.std()), 4),
        },
        "holdout_test": {
            "test_size": int(len(X_te)),
            "accuracy": round(test_acc, 4),
            "macro_f1": round(test_f1, 4),
        },
    }
    with open(MODEL_DIR / "complaint_triage_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("=" * 60)
    print("COMPLAINT TRIAGE NLP MODEL TRAINED")
    print("=" * 60)
    print(f"Dataset size      : {len(df)} samples across {len(metadata['classes'])} intents")
    print(f"5-Fold CV Accuracy: {metadata['cv_5fold']['accuracy_mean']:.4f} +/- {metadata['cv_5fold']['accuracy_std']:.4f}")
    print(f"5-Fold CV Macro-F1: {metadata['cv_5fold']['macro_f1_mean']:.4f} +/- {metadata['cv_5fold']['macro_f1_std']:.4f}")
    print(f"Holdout Accuracy  : {test_acc:.4f} | Macro-F1: {test_f1:.4f}")
    print("\nHoldout Classification Report:")
    print(classification_report(y_te, y_pred))


if __name__ == "__main__":
    main()
