# FinWise AI

FinWise AI is a BFSI-focused loan eligibility, credit analysis, EMI planning, and AI advisory demo built with HTML, CSS, JavaScript, and a Python Flask backend.

## What the project does

The app combines four tools in one interface:

1. Loan Eligibility Checker
2. Credit Score Analyzer
3. EMI Calculator
4. AI Financial Tips powered by Claude when an Anthropic API key is available

It also stores each analysis locally and can sync the results to Google Sheets.

## Presentation sequence for HR

Use this script when you demo the project:

1. Open the landing page and introduce FinWise AI as an AI-powered BFSI decision-support platform.
2. Show the four modules on the page and explain that all of them work from one user profile.
3. Load Scenario 1 to show instant approval for a healthy salaried applicant.
4. Load Scenario 2 to show rejection for a high-risk applicant with heavy EMI burden.
5. Load Scenario 3 to demonstrate EMI planning before taking a loan.
6. Load Scenario 4 to show credit score improvement guidance.
7. Explain that the backend can call Claude for personalized advice and can store records in Google Sheets.

## Prerequisites

- Python 3.8 or newer
- pip
- Optional: an Anthropic API key for live Claude responses
- Optional: a Google service account JSON file and a Google Sheet for persistence

## Project structure

- `backend/app.py` - Flask API and financial logic
- `backend/requirements.txt` - Python dependencies
- `frontend/index.html` - Main UI
- `frontend/styles.css` - Dark glassmorphism styling
- `frontend/app.js` - Frontend behavior and API calls
- `.env.example` - Environment variable template

## How to run

1. Open a terminal in `c:\Users\yerra\OneDrive\Desktop\APSCHE\finwise-ai`.
2. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install the backend dependencies:

```powershell
pip install -r backend\requirements.txt
```

4. Copy `.env.example` to `.env` and fill in the values you need.

5. Start the backend:

```powershell
python backend\app.py
```

6. Open the app in your browser:

```text
http://127.0.0.1:5000
```

## Optional configuration

### Claude / Anthropic

Set `ANTHROPIC_API_KEY` in `.env` to enable live AI advice.

### Google Sheets

Set these values to enable cloud persistence:

- `GOOGLE_SHEETS_ID`
- `GOOGLE_SHEETS_TAB`
- `GOOGLE_SERVICE_ACCOUNT_FILE` or `GOOGLE_SERVICE_ACCOUNT_JSON`

If Google Sheets is not configured, the app still works and stores records locally in `backend/data/records.json`.

## Demo data

The frontend includes four one-click scenarios already matched to the examples in your brief. Use them for a quick HR walkthrough.

## Notes

- The loan eligibility model is intentionally transparent and rule-based so the logic is easy to explain in interviews.
- Claude is used as an enhancement layer for personalized recommendations, not as the only decision engine.
- The app is designed to run locally without external services, which makes it easy to present even if API keys are unavailable.

# run
cd C:\Users\yerra\OneDrive\Desktop\APSCHE\finwise-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
copy .env.example .env
python backend\app.py