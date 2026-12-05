# UPI FraudGuard — AI-Powered Fraud Detection Platform

> **Educational Student Project Notice:** This is an academic/student machine learning project for fraud detection research — **not a real banking or payment service**. Never enter real UPI PINs, OTPs, or financial credentials.

🔗 **Public Risk & Model Explorer:** [https://krushilmodi.netlify.app/demos/upi-fraudguard/](https://krushilmodi.netlify.app/demos/upi-fraudguard/)  
🔗 **Hosted Frontend App:** [https://upi-frauddetection.netlify.app/](https://upi-frauddetection.netlify.app/)  
🔗 **Portfolio Case Study:** [https://krushilmodi.netlify.app/projects/upi-fraudguard](https://krushilmodi.netlify.app/projects/upi-fraudguard)

---

## Project Overview

UPI FraudGuard is a machine learning classification and anomaly-detection study over **`26,393` synthetic UPI transaction records** (`21,114` training / `5,279` holdout test; `17.22%` fraud ratio), paired with a FastAPI model service architecture, Express API, and React analytics interface.

### Availability Note
- The React frontend at `upi-frauddetection.netlify.app` gates operational views behind authentication.
- Its free-tier Render API (`upi-fraud-detection-qdxe.onrender.com`) currently sleeps/times out (`HTTP 502`).
- Use the **Public Risk & Model Explorer** ([krushilmodi.netlify.app/demos/upi-fraudguard/](https://krushilmodi.netlify.app/demos/upi-fraudguard/)) to inspect all verified notebook evaluation metrics and test deterministic synthetic risk patterns directly in your browser.

---

## Verified Machine Learning Results (`n_test = 5,279`)

<p align="center">
  <a href="https://krushilmodi.netlify.app/demos/upi-fraudguard/">
    <img src="https://raw.githubusercontent.com/Krushilmodi1/krushilmodi1/main/assets/projects/upi-roc-curves.png" alt="ROC Curve Comparison — Logistic Regression, Decision Tree, Random Forest, XGBoost" width="94%" />
  </a>
</p>

| Model | Accuracy | Precision | Recall | F1 Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **XGBoost** (`scale_pos_weight = 4.81`) | `97.04%` | `95.42%` | `87.02%` | `91.02%` | **`0.9591`** |
| **Random Forest** | **`97.12%`** | `95.22%` | `87.68%` | **`91.29%`** | `0.9570` |
| **Decision Tree** | `96.55%` | `91.45%` | `88.23%` | `89.81%` | `0.9438` |
| **Logistic Regression** | `95.81%` | `90.09%` | `85.04%` | `87.49%` | `0.9491` |
| **Isolation Forest** *(Unsupervised)* | — | — | — | `75.54%` | `0.8173` (`590` TP / `63` FP) |

Top predictive engineered features (`18` total): `amount_zscore` (`44.75%`), `authentication_attempt_count` (`18.90%`), `transaction_type` (`8.83%`), `pin_entry_method` (`5.35%`), and `session_duration` (`4.68%`).

---

## Tech Stack & Repository Layout

- **ML & Inference (`ml/`, `api/`)**: Python, XGBoost, Random Forest, Scikit-learn, Isolation Forest, FastAPI
- **Backend (`backend/`)**: Node.js, Express.js, Mongoose / MongoDB Atlas, JWT (`bcryptjs`)
- **Frontend (`frontend/`)**: React 19, Vite, Tailwind CSS, Recharts

```text
upi-fraud-detection/
├── api/         # FastAPI ML inference service
├── backend/     # Express + MongoDB + JWT API
├── frontend/    # React + Vite analytics UI
└── ml/          # Training notebooks & evaluation metrics
```

## Local Setup

1. Configure your own private `.env` files locally (never commit database URIs or secrets to version control).
2. Backend: `cd backend && npm install && npm run dev` (set `PORT`, `MONGO_URI`, `JWT_SECRET`).
3. Frontend: `cd frontend && npm install && npm run dev` (set `REACT_APP_API_URL` / `VITE_API_URL`).

## Contributors & License

- **Krushil Modi** — [@Krushilmodi1](https://github.com/Krushilmodi1)
- **Rakshit Soni** — [@Rakshitsoni1410](https://github.com/Rakshitsoni1410)
- Licensed under the **ISC License** (existing repository license).
