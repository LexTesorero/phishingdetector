# Phishing Detection Application

A full-stack application with a **React** frontend, a **FastAPI** backend, and a **Streamlit** dashboard. The backend serves one of two models trained in Google Colab, and **the backend alone decides which one**:

- **baseline**: the published X-PHIDE XGBoost model (8 URL/DNS/WHOIS features).
- **enhanced**: a stacked ensemble (XGBoost + Random Forest + character TF-IDF Logistic Regression + character CNN, combined by a logistic-regression meta-learner).

The frontend and the Streamlit dashboard never choose a model. They use whatever the backend is configured with, so changing the model in one place changes it everywhere.

## Project Structure

```text
phishing-app/
├── backend/
│   ├── .venv/
│   ├── main.py                 # FastAPI app (/api/health, /api/predict)
│   ├── streamlit_app.py        # Streamlit dashboard
│   ├── model.py                # model loading, ACTIVE_MODEL setting, predictions
│   ├── features.py             # URL -> 8 features (DNS / WHOIS / RDAP lookups)
│   ├── snapshot.py             # reads the dataset feature snapshot
│   ├── xgb_compat.py           # XGBoost pickle compatibility shim
│   ├── build_snapshot.py       # one-time: builds models/feature_snapshot.joblib
│   ├── test_models.py          # sanity check against the Colab results
│   ├── requirements.txt
│   └── models/
│       ├── E0_published_XGB.joblib
│       ├── E4_cost_sensitive_M8_FullStack.joblib
│       ├── E4_CharCNN.keras
│       ├── E4_CharCNN.vocab.json
│       └── feature_snapshot.joblib   # generated in step 1.4
└── frontend/
    ├── public/
    ├── src/
    │   ├── api.js              # sends only the URL; returns probability + model name
    │   ├── App.jsx
    │   └── components/
    ├── package.json
    └── ...
```

The `.pkl` and `.manifest.json` files exported from Colab are not needed by the backend.

---

## Prerequisites

- **Python 3.13** (exactly 3.13.x). The models were trained on 3.13 and the pins (TensorFlow 2.21, NumPy 2.4.6, scikit-learn 1.6.1, XGBoost 3.4.1) match it. Other versions, including 3.14, can fail to import NumPy or load the saved models.
- **Node.js v18+** and **npm**.
- Internet access for live DNS / WHOIS / RDAP lookups.

---

## 1. Backend Setup

From the `phishing-app` root:

### 1.1 Create the virtual environment

```powershell
cd backend
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python --version        # must print 3.13.x
```

Other shells:

- **macOS / Linux:** `python3.13 -m venv .venv` then `source .venv/bin/activate`
- **Windows (Command Prompt):** `.venv\Scripts\activate`

### 1.2 Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Check the environment:

```powershell
python -c "import numpy, tensorflow, xgboost, sklearn; print(numpy.__version__, tensorflow.__version__, xgboost.__version__, sklearn.__version__)"
```

Expected: `2.4.6 2.21.0 3.4.1 1.6.1`.

### 1.3 Add the model files

Place these four files in `backend/models/`:

- `E0_published_XGB.joblib`
- `E4_cost_sensitive_M8_FullStack.joblib`
- `E4_CharCNN.keras`
- `E4_CharCNN.vocab.json`

> **Where to get them:** _(fill in: location of the exported Colab files)_

### 1.4 Build the feature snapshot (one time)

The models were evaluated in Colab on feature values stored in the dataset CSV. Live DNS/WHOIS lookups can differ from those stored values, so the backend uses a snapshot of the dataset's features to reproduce the Colab results.

Get `best_latest_dataset_extended.csv` (inside `capsule-4908672.zip`, path `data/best_latest_dataset_extended.csv`), put it in `backend/`, then run:

```powershell
python build_snapshot.py best_latest_dataset_extended.csv
```

This creates `models/feature_snapshot.joblib`. Without it the app still works but uses live lookups only, and baseline scores can drift from the Colab results.

Feature source order for each URL:

1. **Exact URL found in the dataset:** the dataset's stored features.
2. **Domain found in the dataset:** the dataset's stored nameserver, SPF and creation-date values for that domain.
3. **Unseen domain:** live DNS / WHOIS (with an RDAP fallback).

To use live lookups only:

```powershell
$env:USE_SNAPSHOT="0"      # re-enable with: Remove-Item Env:USE_SNAPSHOT
```

### 1.5 Verify the backend

```powershell
python test_models.py
```

This script prints **both** models for each URL, regardless of the active model. Expected output, matching the Colab run:

| URL | Baseline | Enhanced |
|---|---|---|
| cirqueentertainment.com | 0.965 | 0.999 |
| recipes.wikia.com | 0.007 | 0.002 |
| addtoany.com | 0.003 | 0.002 |
| people.famouswhy.com | 0.014 | 0.002 |
| geriscript.com | 0.144 | 0.009 |
| divestinvest.org | 0.993 | 0.563 |
| dfykj.blogspot.com | 0.945 | 0.995 |
| sheer-pirate-0855.typedream.app | 0.991 | 0.956 |

A `getaddrinfo failed` line from WHOIS is harmless: the app falls back to RDAP or a stored value.

---

## 2. Choosing the Model

The active model is set in **one place**, `backend/model.py`:

```python
ACTIVE_MODEL = os.environ.get("ACTIVE_MODEL", "baseline")
```

Valid values: `"baseline"` or `"enhanced"`.

There are two ways to change it:

**Option A: edit the default.** Change `"baseline"` in `model.py` to `"enhanced"` (or back), then restart the backend and Streamlit.

**Option B: set an environment variable** in the terminal before starting each backend process. The variable applies to that terminal only, so set it in both the FastAPI and Streamlit terminals:

```powershell
$env:ACTIVE_MODEL = "enhanced"      # PowerShell
```
```cmd
set ACTIVE_MODEL=enhanced           :: Command Prompt
```
```bash
export ACTIVE_MODEL=enhanced        # macOS / Linux
```

The variable overrides the default in `model.py`. If you set it in only one terminal, the API and the dashboard will use different models.

After starting the backend, confirm the active model at `http://localhost:8000/api/health`:

```json
{ "status": "ok", "error": null, "model": "enhanced" }
```

The frontend does not need any change. It sends only the URL and displays whichever model the backend reports.

---

## 3. Frontend Setup (React + Vite)

```powershell
cd frontend
npm install
```

Create `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

The backend allows CORS from `http://localhost:5173` (the Vite default). If your dev server uses another port, add it to `allow_origins` in `backend/main.py`.

---

## 4. Running the Application (3 terminals)

Run the backend commands with the venv active, from `backend/`. If you use Option B above, set `ACTIVE_MODEL` in terminals 1 and 2 first.

### Terminal 1: FastAPI backend

```powershell
cd backend
.venv\Scripts\Activate.ps1
uvicorn main:app --reload --port 8000
```

API: `http://localhost:8000` | Docs: `http://localhost:8000/docs` | Health: `http://localhost:8000/api/health`

Health returns `"status":"ok"` when all models loaded. `"degraded"` means a model file failed to load, and `error` says which.

### Terminal 2: Streamlit dashboard

```powershell
cd backend
.venv\Scripts\Activate.ps1
streamlit run streamlit_app.py
```

Dashboard: `http://localhost:8501`. It shows the active model under the title.

### Terminal 3: React frontend

```powershell
cd frontend
npm run dev
```

App: `http://localhost:5173`

---

## API

`POST /api/predict`

```json
{ "urls": ["http://example.com/login"] }
```

Response:

```json
{
  "model": "enhanced",
  "data": [{ "url": "http://example.com/login", "probability": 0.0123 }]
}
```

- The request takes only `urls`. The model is chosen by the backend (`ACTIVE_MODEL`) and reported back in `model`.
- `probability` is the phishing probability from 0 to 1. The decision threshold used in evaluation is 0.5.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'numpy._core._multiarray_umath'` | The venv uses the wrong Python version. Recreate it with Python 3.13 (step 1.1). |
| `MODEL LOAD FAILED` / health says `degraded` | A file is missing from `backend/models/`, or the Python/package versions differ from `requirements.txt`. |
| `ACTIVE_MODEL must be one of ...` | The environment variable or default is not exactly `baseline` or `enhanced`. |
| API and dashboard show different models | `ACTIVE_MODEL` was set in only one terminal. Set it in both, or edit the default in `model.py`. |
| Changed the model but nothing changed | Restart uvicorn and Streamlit. Both read the setting at startup. |
| Baseline scores differ from the Colab table | `models/feature_snapshot.joblib` is missing (step 1.4), or `USE_SNAPSHOT` is set to `0`. |
| Slow first request | TensorFlow loads lazily and WHOIS/DNS lookups take a few seconds. Repeat lookups are cached. |
| Frontend shows a network or CORS error | Backend not running on port 8000, wrong `VITE_API_URL`, or the frontend port is not in `allow_origins`. |