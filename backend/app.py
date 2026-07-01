import json
import math
import os
from datetime import datetime
from pathlib import Path

import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*args, **kwargs):
        return None

try:
    import gspread
except ImportError:  # pragma: no cover
    gspread = None

try:
    from google.oauth2.service_account import Credentials
except ImportError:  # pragma: no cover
    Credentials = None

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DATA_DIR = BASE_DIR / "data"
LOCAL_STORE = DATA_DIR / "records.json"

load_dotenv(PROJECT_ROOT / ".env")

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
CORS(app)


def ensure_local_store():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not LOCAL_STORE.exists():
        LOCAL_STORE.write_text("[]", encoding="utf-8")


def parse_float(value, default=0.0):
    try:
        if value is None or value == "":
            return float(default)
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def parse_int(value, default=0):
    try:
        if value is None or value == "":
            return int(default)
        return int(float(value))
    except (TypeError, ValueError):
        return int(default)


def round_to_nearest(value, step=50000):
    if value <= 0:
        return 0
    return int(round(value / step) * step)


def format_currency(value):
    return f"₹{int(round(value)):,}"


def analyze_credit_score(score):
    if score >= 750:
        label = "Excellent"
        color = "#35d07f"
        tips = [
            "Maintain low credit utilization.",
            "Keep old accounts active and paid on time.",
            "Avoid applying for unnecessary new credit."
        ]
    elif score >= 700:
        label = "Good"
        color = "#67b7ff"
        tips = [
            "Pay all dues before the due date.",
            "Keep card balances below 30%.",
            "Review your credit report for errors."
        ]
    elif score >= 650:
        label = "Fair"
        color = "#ffbe55"
        tips = [
            "Reduce revolving balances quickly.",
            "Avoid multiple loan applications.",
            "Set auto-pay for at least the minimum dues."
        ]
    else:
        label = "Poor"
        color = "#ff6b6b"
        tips = [
            "Clear overdue amounts first.",
            "Keep utilization under 20% for the next few months.",
            "Use small secured credit products to rebuild history."
        ]

    return {
        "score": score,
        "label": label,
        "color": color,
        "tips": tips,
    }


def calculate_emi(principal, annual_rate, months):
    if principal <= 0 or months <= 0:
        return 0.0
    monthly_rate = annual_rate / 12.0 / 100.0
    if monthly_rate == 0:
        return principal / months
    factor = math.pow(1 + monthly_rate, months)
    return principal * monthly_rate * factor / (factor - 1)


def calculate_loan_eligibility(salary, credit_score, existing_emi, requested_loan=0, age=0):
    safe_income = salary * 0.55
    disposable_income = safe_income - existing_emi
    debt_to_income = 0 if salary <= 0 else existing_emi / salary

    base_eligibility = max(0.0, disposable_income) * 36
    credit_factor = 1.0
    if credit_score < 650:
        credit_factor = 0.8
    elif credit_score < 700:
        credit_factor = 0.92
    elif credit_score < 750:
        credit_factor = 1.0
    else:
        credit_factor = 1.1

    age_factor = 1.0
    if age and (age < 21 or age > 58):
        age_factor = 0.85

    eligible_amount = round_to_nearest(base_eligibility * credit_factor * age_factor)

    if credit_score >= 720 and disposable_income > 0 and debt_to_income < 0.45:
        risk_level = "Low"
    elif credit_score >= 660 and disposable_income > 0 and debt_to_income < 0.6:
        risk_level = "Medium"
    else:
        risk_level = "High"

    approved = disposable_income > 0 and credit_score >= 680 and debt_to_income < 0.65
    if requested_loan > 0:
        approved = approved and requested_loan <= eligible_amount

    reasons = []
    if approved:
        reasons.append("Profile fits the lender's baseline affordability and credit standards.")
    else:
        reasons.append("Income, credit score, or current EMI burden is outside the safe lending range.")

    if disposable_income <= 0:
        reasons.append("Existing EMIs consume more than the safe monthly repayment capacity.")
    if credit_score < 680:
        reasons.append("Credit score needs improvement before unsecured borrowing is advisable.")
    if requested_loan > 0 and requested_loan > eligible_amount:
        reasons.append("Requested amount is above the estimated eligibility limit.")

    return {
        "approved": approved,
        "risk_level": risk_level,
        "eligible_amount": eligible_amount,
        "requested_amount": requested_loan,
        "debt_to_income": round(debt_to_income * 100, 2),
        "safe_monthly_income": round(safe_income, 2),
        "disposable_income": round(max(0.0, disposable_income), 2),
        "reasons": reasons,
        "summary": (
            f"Estimated eligibility is {format_currency(eligible_amount)} with {risk_level} risk."
            if eligible_amount > 0
            else "The current profile does not support any safe lending headroom."
        ),
    }


def build_financial_tips(profile, loan_result, credit_result, emi_result):
    tips = []

    if loan_result["approved"]:
        tips.append("Keep the loan amount within the eligibility estimate to preserve approval odds.")
    else:
        tips.append("Lower existing EMIs or increase monthly income before reapplying.")

    if credit_result["label"] in ("Fair", "Poor"):
        tips.append("Pay all dues on time and reduce outstanding card balances for the next 3 to 6 months.")
    else:
        tips.append("Preserve your credit score by avoiding hard inquiries unless necessary.")

    if emi_result["monthly_emi"] > 0:
        tips.append(
            f"Your EMI is {format_currency(emi_result['monthly_emi'])} per month, so keep the total EMI load manageable."
        )

    if profile.get("salary", 0) < 30000:
        tips.append("Small-ticket loans and secured products are safer while building repayment capacity.")

    ai_payload = {
        "summary": loan_result["summary"],
        "salary": profile.get("salary", 0),
        "credit_score": profile.get("credit_score", 0),
        "existing_emi": profile.get("existing_emi", 0),
        "requested_loan": profile.get("requested_loan", 0),
        "tenure_months": profile.get("tenure_months", 0),
        "interest_rate": profile.get("interest_rate", 0),
        "loan_result": loan_result,
        "credit_result": credit_result,
        "emi_result": emi_result,
        "fallback_tips": tips,
    }

    claude_result = call_claude(ai_payload)
    if claude_result:
        return claude_result

    return {
        "summary": "Practical suggestions generated from the financial profile.",
        "insights": tips,
        "risk_focus": loan_result["risk_level"],
        "next_steps": [
            "Reduce liabilities or improve cash flow before the next application.",
            "Monitor your credit profile monthly.",
            "Use the EMI calculator before committing to a loan."
        ],
        "disclaimer": "AI response not available, so the result is based on rule-based financial guidance.",
    }


def call_claude(payload):
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    system_prompt = (
        "You are a financial advisory assistant for a loan eligibility platform. "
        "Return only valid JSON with keys: summary, insights, risk_focus, next_steps, disclaimer. "
        "Keep advice practical, concise, and non-promissory."
    )
    user_prompt = json.dumps(payload, indent=2)

    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": 700,
                "temperature": 0.4,
                "system": system_prompt,
                "messages": [
                    {
                        "role": "user",
                        "content": f"Analyze this financial profile and return JSON only:\n\n{user_prompt}",
                    }
                ],
            },
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        text = "".join(
            block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"
        ).strip()
        if not text:
            return None
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        return None
    return None


def save_record(record):
    ensure_local_store()
    try:
        existing = json.loads(LOCAL_STORE.read_text(encoding="utf-8"))
        if not isinstance(existing, list):
            existing = []
    except Exception:
        existing = []
    existing.append(record)
    LOCAL_STORE.write_text(json.dumps(existing, indent=2), encoding="utf-8")


def append_to_google_sheets(record):
    sheet_id = os.getenv("GOOGLE_SHEETS_ID")
    if not sheet_id or gspread is None or Credentials is None:
        return False

    worksheet_name = os.getenv("GOOGLE_SHEETS_TAB", "finwise_records")
    creds_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    creds_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")

    try:
        if creds_file and Path(creds_file).exists():
            client = gspread.service_account(filename=creds_file)
        elif creds_json:
            service_info = json.loads(creds_json)
            credentials = Credentials.from_service_account_info(
                service_info,
                scopes=["https://www.googleapis.com/auth/spreadsheets"],
            )
            client = gspread.authorize(credentials)
        else:
            return False

        sheet = client.open_by_key(sheet_id)
        try:
            worksheet = sheet.worksheet(worksheet_name)
        except Exception:
            worksheet = sheet.sheet1

        worksheet.append_row(
            [
                record["timestamp"],
                record["name"],
                record["salary"],
                record["credit_score"],
                record["existing_emi"],
                record["requested_loan"],
                record["loan_result"]["approved"],
                record["loan_result"]["risk_level"],
                record["emi_result"]["monthly_emi"],
                record["credit_result"]["label"],
            ],
            value_input_option="USER_ENTERED",
        )
        return True
    except Exception:
        return False


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "service": "finwise-ai", "timestamp": datetime.utcnow().isoformat() + "Z"})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    payload = request.get_json(silent=True) or {}

    name = str(payload.get("name", "Anonymous User")).strip() or "Anonymous User"
    salary = parse_float(payload.get("salary"))
    credit_score = parse_int(payload.get("credit_score"))
    existing_emi = parse_float(payload.get("existing_emi"))
    requested_loan = parse_float(payload.get("requested_loan"))
    annual_rate = parse_float(payload.get("interest_rate", 10.5))
    tenure_months = parse_int(payload.get("tenure_months", 60))
    age = parse_int(payload.get("age"))

    if salary <= 0 or credit_score <= 0:
        return jsonify({"ok": False, "error": "Salary and credit score are required."}), 400

    loan_result = calculate_loan_eligibility(
        salary=salary,
        credit_score=credit_score,
        existing_emi=existing_emi,
        requested_loan=requested_loan,
        age=age,
    )
    if requested_loan <= 0:
        requested_loan = loan_result["eligible_amount"]

    emi_value = calculate_emi(requested_loan, annual_rate, tenure_months)
    total_payment = emi_value * tenure_months
    interest_total = max(0.0, total_payment - requested_loan)

    emi_result = {
        "loan_amount": requested_loan,
        "interest_rate": annual_rate,
        "tenure_months": tenure_months,
        "monthly_emi": round(emi_value, 2),
        "total_payment": round(total_payment, 2),
        "total_interest": round(interest_total, 2),
    }

    credit_result = analyze_credit_score(credit_score)
    profile = {
        "name": name,
        "salary": salary,
        "credit_score": credit_score,
        "existing_emi": existing_emi,
        "requested_loan": requested_loan,
        "interest_rate": annual_rate,
        "tenure_months": tenure_months,
        "age": age,
    }
    ai_result = build_financial_tips(profile, loan_result, credit_result, emi_result)

    record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        **profile,
        "loan_result": loan_result,
        "credit_result": credit_result,
        "emi_result": emi_result,
        "ai_result": ai_result,
    }

    save_record(record)
    sheets_saved = append_to_google_sheets(record)

    return jsonify(
        {
            "ok": True,
            "saved_to_google_sheets": sheets_saved,
            "profile": profile,
            "loanEligibility": {
                **loan_result,
                "eligible_amount_label": format_currency(loan_result["eligible_amount"]),
            },
            "creditAnalysis": credit_result,
            "emiAnalysis": {
                **emi_result,
                "loan_amount_label": format_currency(emi_result["loan_amount"]),
                "monthly_emi_label": format_currency(emi_result["monthly_emi"]),
                "total_payment_label": format_currency(emi_result["total_payment"]),
                "total_interest_label": format_currency(emi_result["total_interest"]),
            },
            "aiTips": ai_result,
        }
    )


@app.route("/<path:path>")
def static_proxy(path):
    candidate = FRONTEND_DIR / path
    if candidate.exists() and candidate.is_file():
        return send_from_directory(FRONTEND_DIR, path)
    return send_from_directory(FRONTEND_DIR, "index.html")


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
