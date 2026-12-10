# Customer360 AI — Customer Intelligence & Churn Prediction Platform

An original full-stack portfolio project demonstrating customer analytics, machine learning, explainability, and business intelligence.

## What is included

- **Churn prediction:** XGBoost classifier with a reproducible training pipeline and held-out evaluation.
- **Customer segmentation:** K-Means clustering on tenure and Telco charges, with groups ranked by historical spend.
- **Customer value estimate:** churn-adjusted 12-month gross-billings proxy, not validated customer lifetime value (CLV) or profit.
- **Billing behavior:** contract/payment comparisons from available subscription charge fields; no item-level purchasing data is present.
- **AI recommendations:** optional local Ollama integration using aggregate metrics only.
- **Explainability:** per-customer feature perturbation sensitivity checks. These are approximate model diagnostics, not SHAP values or causal explanations.
- **Dashboard:** React + TypeScript + Vite UI with KPI cards, customer table, prediction panel, and segment chart.
- **API:** FastAPI endpoints with OpenAPI docs.
- **Persistence:** PostgreSQL via SQLAlchemy; SQLite is supported for local development.
- **Demo data:** deterministic synthetic customer data generator. This is for software demonstration, not a substitute for real business data.
- **Tests:** API and model tests.
- **Docker Compose:** API, frontend, and PostgreSQL services.

## Important accuracy and responsible-use notes

No model can guarantee 100% accuracy. Results depend on the dataset, target definition, data quality, class balance, leakage prevention, and how well the evaluation data represents future customers.

Generate a deterministic synthetic dataset with the command below to make the project runnable. It is **not** evidence of real-world business performance. Customer CSVs, local databases, and trained model artifacts are excluded from this repository; provide an appropriately licensed dataset or generate the demo data and train models locally. For a credible evaluation:
1. Obtain a lawful, appropriately licensed customer dataset.
2. Define churn precisely (for example, cancellation within the next 30 days).
3. Exclude features that would only be known after the prediction date.
4. Split by time when possible, rather than relying only on random splitting.
5. Report precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, and calibration.
6. Select a decision threshold based on the business cost of false positives and false negatives.
7. Monitor performance and retrain when customer behavior changes.

Predictions should support human review, not automatically deny service or apply punitive treatment to customers. Do not use sensitive attributes or proxies for consequential decisions.

## Project structure

```text
customer360-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── core/
│   │   ├── db/
│   │   ├── ml/
│   │   ├── schemas/
│   │   └── main.py
│   ├── scripts/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── data/
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick start (local)

### Requirements
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+ (optional; SQLite works for a quick local demo)

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python scripts/generate_demo_data.py
python -m scripts.train_models
python -m scripts.create_user --email admin@example.com
uvicorn app.main:app --reload
```

The dashboard API requires an administrator-created account. The command above prompts for a password without displaying it; self-registration is disabled. After starting the app, sign in through the Account control in the sidebar. To create additional accounts, run the command again with a different email. Set `SESSION_COOKIE_SECURE=true` when serving the API over HTTPS.

API docs: http://127.0.0.1:8000/docs

By default the backend uses SQLite at `backend/customer360.db`. To use PostgreSQL, set `DATABASE_URL` in `.env`.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 3. Docker Compose

From the project root:

```bash
docker compose up --build
```

Before using Docker Compose, copy `.env.example` to `.env`, set `POSTGRES_PASSWORD` to a URL-safe value, and generate demo data and train the models locally as described in the Backend section. The dataset and model artifacts are intentionally not included in the repository.

- Frontend: http://localhost:5173
- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- PostgreSQL: localhost:5432

The API container waits for PostgreSQL health check. The frontend proxies `/api` requests to the API.

### Public demo on Render

The repository includes a Render Blueprint in `render.yaml`. In the [Render Dashboard](https://dashboard.render.com), create a Blueprint from `gajanan-bhakade-11/Customer360_AI`, then provide your own administrator email and a unique password of at least 12 characters when prompted for `INITIAL_ADMIN_EMAIL` and `INITIAL_ADMIN_PASSWORD`. Render will assign the public `onrender.com` URL after deployment.

This demo runs in Singapore with synthetic sample records. Render's free web service can sleep after inactivity, and its filesystem is temporary; the sample data is recreated when it starts. Do not use it for real customer decisions or upload real customer data.

## Dataset

The training script uses `data/customers.csv`. A deterministic synthetic dataset is generated by:

```bash
cd backend
python scripts/generate_demo_data.py
```

The supplied Telco customer CSV is not distributed with this project. To use it, place a lawfully obtained, cleaned dataset at `data/customers.csv` and train the models locally. Do not commit customer-level data.

CSV columns:
- `customer_id`
- `tenure_months`
- `monthly_charges`
- `total_charges`
- `support_tickets`
- `late_payments`
- `usage_change_pct`
- `contract_type` (`month-to-month`, `one-year`, `two-year`)
- `payment_method` (`electronic`, `bank_transfer`, `credit_card`)
- `churn` (0/1 target)

To use a public dataset such as IBM Telco Customer Churn, create a cleaned CSV with the same columns and a clearly defined churn target. Never assume different datasets have identical meanings or feature definitions.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service health |
| GET | `/api/dashboard/summary` | Dashboard KPIs and segment counts |
| GET | `/api/customers` | Paginated customer list |
| GET | `/api/customers/{customer_id}` | Customer details |
| POST | `/api/predict/churn` | Churn probability and explanation |
| POST | `/api/predict/value` | Risk-adjusted 12-month billings proxy |
| POST | `/api/predict/segment` | K-Means historical-spend segment assignment |
| GET | `/api/analytics/segments` | Aggregate K-Means segment profiles |
| GET | `/api/analytics/billing` | Aggregate subscription billing patterns |
| POST | `/api/recommendations` | Aggregate-only local Ollama recommendations |
| GET | `/api/models/metrics` | Held-out model metrics |
| POST | `/api/insights` | Rule-based business insights |

Interactive OpenAPI documentation is available at `/docs`.

## Model design

- Numeric and categorical features are preprocessed with `ColumnTransformer`.
- Numeric features are median-imputed and standardized.
- Categorical features are most-frequent-imputed and one-hot encoded.
- Churn model: XGBoost with class weighting.
- Segmentation: K-Means on tenure, monthly charges, and historical total charges.
- Value estimate: monthly charges × 12 × (1 − churn probability); this is a risk-adjusted gross-billings proxy, not future margin, profit, or validated CLV.

The supplied Telco dataset has subscription charges, but no item-level purchases, future revenue, margins, or future-value labels. Consequently, the app analyzes billing patterns rather than claiming retail purchasing behavior, and it cannot train a true CLV model from this file alone.

Local AI recommendations require Ollama running at `OLLAMA_BASE_URL` with the configured `OLLAMA_MODEL` available. The API sends aggregate counts, charge averages, and group-level churn rates only; it does not send customer IDs or individual rows. If Ollama is unavailable, the endpoint reports a configuration/service error rather than returning fabricated recommendations.

## Tests

```bash
cd backend
pytest -q
```

## Environment variables

Copy `.env.example` to `.env` and edit only when needed. Never commit API keys or production credentials. To use recommendations, install/run Ollama locally and pull the model named by `OLLAMA_MODEL`.

## Production hardening checklist

This is a portfolio starter, not a certified production system. Before real deployment:
- Add authentication, authorization, tenant isolation, rate limits, and audit logging.
- Use migrations (Alembic), secrets management, HTTPS, backups, and observability.
- Add schema validation and stricter PII controls.
- Add model registry/versioning, drift monitoring, retraining workflow, and approval gates.
- Validate model fairness and legal compliance for the deployment context.
- Configure CORS and database credentials for the deployment environment.
- Add real data quality checks and temporal validation.

## Resume wording

Use only after implementing and verifying the features:

**Customer360 AI — Customer Intelligence & Churn Prediction Platform** | Python, Scikit-learn, FastAPI, React, TypeScript, PostgreSQL, Docker

- Built a full-stack customer analytics platform with churn-risk scoring, customer segmentation, and interactive business dashboards.
- Developed reproducible ML pipelines with preprocessing, held-out evaluation, and explainability for customer-level predictions.
- Designed REST APIs and PostgreSQL persistence, with containerized local deployment and automated tests.

Do not claim a particular accuracy, business impact, or number of users unless you measured it and can explain the evaluation.
