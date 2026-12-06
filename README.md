# 🛡️ UPI FraudGuard — AI-Powered UPI Fraud Detection Platform

![Status](https://img.shields.io/badge/Status-Live-brightgreen)
![ML](https://img.shields.io/badge/ML-XGBoost%20%2B%20TreeSHAP-blue)
![FastAPI](https://img.shields.io/badge/Inference-FastAPI-009688)
![Node.js](https://img.shields.io/badge/Backend-Node.js%20%2B%20Express-green)
![React](https://img.shields.io/badge/Frontend-React%2019%20%2B%20Tailwind-61DAFB)
![Docker](https://img.shields.io/badge/Docker-Compose%20Ready-2496ED)

> Real-time UPI transaction risk scoring, TreeSHAP fraud explainability, NLP complaint triage, analytics, and recovery guidance for Indian payment workflows.

🔗 **Live Demo:** [https://upi-frauddetection.netlify.app](https://upi-frauddetection.netlify.app)  
🔗 **Backend API:** [https://upi-fraud-detection-qdxe.onrender.com](https://upi-fraud-detection-qdxe.onrender.com)  
🔗 **Portfolio Case Study:** [https://krushilmodi.netlify.app/demos/upi-fraudguard/](https://krushilmodi.netlify.app/demos/upi-fraudguard/)

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    U["React 19 + Vite UI"] -->|JWT + REST| B["Node.js / Express API"]
    B -->|POST /predict & /triage-complaint| M["FastAPI ML Service"]
    M -->|Probability + Decision| X["XGBoost Classifier"]
    M -->|Top-4 Log-Odds Drivers| S["Native TreeSHAP"]
    M -->|Anomaly Score| I["Isolation Forest"]
    M -->|Intent + Priority| N["TF-IDF + LogReg NLP"]
    B -->|Persist Tx & Explanations| D[("MongoDB Atlas")]
```

---

## 📊 Verified ML Benchmarks (Leak-Free User-Grouped Split)

Trained via [`ml/train.py`](ml/train.py) on **26,393 UPI transactions** (`4,818` unique users, `17.22%` fraud rate) using **13 transaction-time features** with `GroupShuffleSplit(group=user_id)` so test users are completely unseen during training.

* **5-Fold `StratifiedGroupKFold` CV (XGBoost):** `ROC-AUC = 0.9670 ± 0.0023` · `PR-AUC = 0.9456 ± 0.0039`
* **Out-of-Fold Optimal Threshold:** `0.78` (`OOF F1 = 0.9306`)

| Model | ROC-AUC | PR-AUC | F1 Score | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| **XGBoost (threshold = 0.78)** | **0.9738** | **0.9526** | **0.9297** | **0.9906** | **0.8759** |
| Random Forest | 0.9729 | 0.9517 | 0.9255 | 0.9746 | 0.8811 |
| Logistic Regression | 0.9529 | 0.9242 | 0.8853 | 0.9201 | 0.8530 |
| Isolation Forest (Unsupervised) | 0.9428 | 0.8957 | — | — | — |

* **False Positive Rate (XGBoost @ 0.78):** `0.18%` (`TN=4407, FP=8, FN=119, TP=840`)
* **Operating Point @ ≤1% FPR:** `89.36%` fraud recall (`threshold = 0.5032`)
* **Complaint Triage NLP (`TF-IDF + LogisticRegression`, 120 UPI complaints / 5 intents):** `80.83% ± 5.00%` 5-fold CV accuracy · `83.33%` holdout accuracy (`0.8237` macro-F1; `1.00` F1 on `unauthorized_fraud`)

---

## ✨ Key Capabilities

* **Real-Time Fraud Scoring & Decisioning:** Classifies transactions into `ALLOW`, `FLAG_REVIEW`, or `BLOCK` with calibrated risk scores (`0–100`), risk tiers, and Isolation Forest anomaly scores.
* **TreeSHAP Explainability:** Returns the top 4 feature drivers (`top_reasons`) per prediction (e.g., collection request, pasted PIN, authentication attempts, amount spike) and inference latency (`ms`).
* **ML Complaint Triage & Multilingual Guidance:** `POST /triage-complaint` classifies complaint intent (`unauthorized_fraud`, `money_debited_pending`, `wrong_transfer`, `refund_dispute`, `account_kyc_help`) with automatic rule fallback and an `English / हिंदी / ગુજરાતી` UPI safety assistant.
* **1-Click Live Demo Login:** Reviewers can launch the dashboard directly from `/login` via `POST /api/auth/demo` without manual registration.
* **Analytics & Admin Portal:** Per-user transaction history, Recharts dashboards, user/transaction management, and live `/model-info` telemetry.
* **Production Engineering:** Containerized with `docker-compose.yml`, automated `pytest` tests for ML pipeline & FastAPI, and GitHub Actions CI.

---

## 📁 Project Structure

```text
upi-fraud-detection/
├── api/                     # FastAPI ML inference service (XGBoost + TreeSHAP + Isolation Forest + NLP)
│   ├── main.py
│   ├── schemas/
│   ├── utils/
│   ├── tests/               # FastAPI pytest suite
│   ├── Dockerfile
│   └── requirements.txt
├── backend/                 # Node.js + Express + Mongoose API
│   ├── src/
│   ├── scripts/
│   ├── server.js
│   └── Dockerfile
├── frontend/                # React 19 + Vite + Tailwind CSS + Recharts
│   ├── src/
│   ├── nginx.conf
│   └── Dockerfile
├── ml/                      # Reproducible training pipelines, notebooks, and model artifacts
│   ├── data/
│   ├── models/              # Trained models, features.json, model_metadata.json, plots
│   ├── notebooks/
│   ├── tests/               # Pipeline & contract pytest suite
│   ├── train.py
│   ├── train_complaint_triage.py
│   └── requirements.txt
├── .github/workflows/ci.yml # CI pipeline (pytest, Node syntax, Vite build)
├── render.yaml              # Render deployment blueprint (FastAPI + Node backend)
└── docker-compose.yml       # Single-command local stack (Mongo + ML API + Backend + Frontend)
```

---

## 🚀 Getting Started

### Option 1: One-Command Docker Compose (Recommended)

```bash
git clone https://github.com/Krushilmodi1/upi-fraud-detection.git
cd upi-fraud-detection
docker compose up --build
```

Services will start at:
* **Frontend:** `http://localhost:3000`
* **Node Backend:** `http://localhost:5000`
* **FastAPI ML Docs:** `http://localhost:8000/docs`

### Option 2: Manual Local Setup

#### 1. FastAPI ML Service (`api/`)
```bash
cd api
python -m venv venv
# Windows: venv\Scripts\activate | Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

#### 2. Node.js Backend (`backend/`)
```bash
cd backend
npm install
```
Copy `backend/.env.example` to `backend/.env` and fill in your own secrets (`PORT`, `MONGO_URI`, `JWT_SECRET`, `ML_API_URL=http://localhost:8000`, `NODE_ENV=development`), then run:
```bash
npm run dev
```

#### 3. React Frontend (`frontend/`)
```bash
cd frontend
npm install
```
Copy `frontend/.env.example` to `frontend/.env` (`VITE_API_URL=http://localhost:5000/api`), then run:
```bash
npm run dev
```

---

## 🧪 Running Tests & Retraining

```bash
# Retrain fraud detection & complaint triage models
python ml/train.py
python ml/train_complaint_triage.py

# Run ML & FastAPI automated tests
pytest ml/tests api/tests -v
```

---

## 📡 API Endpoints

### Node.js Backend (`/api`)
| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Register new user |
| `POST` | `/api/auth/login` | Login user & issue JWT |
| `POST` | `/api/auth/demo` | 1-click demo recruiter login |
| `POST` | `/api/transactions/analyze` | Score transaction via FastAPI ML & persist result |
| `GET` | `/api/transactions/my` | Get authenticated user's transactions |
| `GET` | `/api/analytics/dashboard` | Aggregated fraud & risk-tier analytics |
| `GET/POST` | `/api/complaints` | List or submit fraud complaints (with NLP triage) |
| `GET` | `/api/admin/model-stats` | Live ML model metrics from FastAPI |

### FastAPI ML Service (`api/`)
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Service & model readiness check |
| `POST` | `/predict` | Real-time fraud probability, decision, anomaly score, TreeSHAP drivers, and latency |
| `POST` | `/triage-complaint` | TF-IDF + LogisticRegression complaint intent & priority routing |
| `GET` | `/model-info` | Dataset summary, 5-fold CV stats, holdout metrics, and feature importances |
| `GET` | `/recommendations/{risk_tier}` | Tier-specific safety/recovery actions |

---

## 👥 Contributors

* **Krushil Modi** — [@Krushilmodi1](https://github.com/Krushilmodi1)
* **Rakshit Soni** — [@Rakshitsoni1410](https://github.com/Rakshitsoni1410)

## 📄 License

Licensed under the **ISC License**.
