# Tomato Ads Analyst

Analytics and GenAI project for evaluating whether Tomato Boost advertising creates incremental restaurant GMV.

## Setup (Windows PowerShell)

1. Install Python 3.11 or 3.12 and VS Code.
2. Open this folder in VS Code.
3. Create and activate a virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Extract the supplied ZIP and copy its CSV files into `data/raw/`.
5. Copy `.env.example` to `.env` only when an LLM provider key is available. Do not commit `.env`.

## Run (once implemented)

```powershell
python -m uvicorn app.api:app --reload
streamlit run dashboard/main.py
```

API test hook: `POST /api/ask` with JSON `{"question":"..."}`.

## Dataset notes

The source README says orders are one row per order attempt, Boost launched in Bengaluru, Hyderabad, Pune and Chennai on 1 June 2026, and in the remaining five cities on 27 July 2026. Validate source data before analysis. Do not assume every order attempt is a completed order.
