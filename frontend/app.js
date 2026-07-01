const form = document.getElementById('analysisForm');
const demoButton = document.getElementById('demoButton');
const resetButton = document.getElementById('resetButton');
const statusBox = document.getElementById('statusBox');
const loanResult = document.getElementById('loanResult');
const creditResult = document.getElementById('creditResult');
const emiResult = document.getElementById('emiResult');
const tipsResult = document.getElementById('tipsResult');

const fields = {
  name: document.getElementById('name'),
  age: document.getElementById('age'),
  salary: document.getElementById('salary'),
  creditScore: document.getElementById('creditScore'),
  existingEmi: document.getElementById('existingEmi'),
  requestedLoan: document.getElementById('requestedLoan'),
  interestRate: document.getElementById('interestRate'),
  tenureMonths: document.getElementById('tenureMonths'),
};

const scenarios = {
  1: {
    name: 'Rahul Sharma',
    age: 32,
    salary: 45000,
    creditScore: 730,
    existingEmi: 0,
    requestedLoan: 900000,
    interestRate: 10.5,
    tenureMonths: 60,
  },
  2: {
    name: 'Amit Verma',
    age: 29,
    salary: 22000,
    creditScore: 620,
    existingEmi: 18000,
    requestedLoan: 250000,
    interestRate: 11.5,
    tenureMonths: 48,
  },
  3: {
    name: 'Priya Nair',
    age: 35,
    salary: 60000,
    creditScore: 760,
    existingEmi: 0,
    requestedLoan: 500000,
    interestRate: 10.5,
    tenureMonths: 60,
  },
  4: {
    name: 'Sneha Iyer',
    age: 27,
    salary: 38000,
    creditScore: 580,
    existingEmi: 5000,
    requestedLoan: 150000,
    interestRate: 12,
    tenureMonths: 36,
  },
};

function setStatus(message) {
  statusBox.textContent = message;
}

function valueOf(input) {
  if (!input.value) {
    return null;
  }
  return input.value;
}

function setFormValues(data) {
  Object.entries(data).forEach(([key, value]) => {
    if (fields[key]) {
      fields[key].value = value;
    }
  });
}

function currency(value) {
  const number = Number(value || 0);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(number);
}

function listHtml(items) {
  return `<ul class="result-list">${items.map((item) => `<li>${item}</li>`).join('')}</ul>`;
}

function renderLoan(result) {
  const badgeColor = result.approved ? '#63e6be' : '#ff6b6b';
  const badgeText = result.approved ? 'Approved' : 'Rejected';
  loanResult.classList.remove('empty');
  loanResult.innerHTML = `
    <div class="result-pill" style="color:${badgeColor}; background: rgba(255,255,255,0.04); border: 1px solid ${badgeColor}33;">
      ${badgeText} | Risk: ${result.risk_level}
    </div>
    <div class="result-meta">
      <div><span>Eligible amount</span><strong>${result.eligible_amount_label}</strong></div>
      <div><span>Requested amount</span><strong>${currency(result.requested_amount)}</strong></div>
      <div><span>Debt-to-income</span><strong>${result.debt_to_income}%</strong></div>
      <div><span>Monthly disposable income</span><strong>${currency(result.disposable_income)}</strong></div>
    </div>
    ${listHtml(result.reasons)}
  `;
}

function renderCredit(result) {
  creditResult.classList.remove('empty');
  creditResult.innerHTML = `
    <div class="result-pill" style="color:${result.color}; background: rgba(255,255,255,0.04); border: 1px solid ${result.color}33;">
      ${result.label} | Score ${result.score}
    </div>
    <p>Credit profile rating: <strong>${result.label}</strong>. This score is classified for BFSI decision support.</p>
    ${listHtml(result.tips)}
  `;
}

function renderEmi(result) {
  emiResult.classList.remove('empty');
  emiResult.innerHTML = `
    <div class="result-pill" style="color:#74b7ff; background: rgba(255,255,255,0.04); border: 1px solid #74b7ff33;">
      EMI calculation completed
    </div>
    <div class="result-meta">
      <div><span>Loan amount</span><strong>${result.loan_amount_label}</strong></div>
      <div><span>Monthly EMI</span><strong>${result.monthly_emi_label}</strong></div>
      <div><span>Total payment</span><strong>${result.total_payment_label}</strong></div>
      <div><span>Total interest</span><strong>${result.total_interest_label}</strong></div>
    </div>
  `;
}

function renderTips(result) {
  tipsResult.classList.remove('empty');
  const insightList = result.insights || result.next_steps || [];
  tipsResult.innerHTML = `
    <div class="result-pill" style="color:#ffbe55; background: rgba(255,255,255,0.04); border: 1px solid #ffbe5533;">
      Risk focus: ${result.risk_focus || 'General'}
    </div>
    <p>${result.summary || 'AI advisory output generated.'}</p>
    ${listHtml(insightList)}
    ${result.disclaimer ? `<p class="badge">${result.disclaimer}</p>` : ''}
  `;
}

async function analyzeProfile(payload) {
  setStatus('Running loan eligibility, credit, EMI, and AI analysis...');

  const response = await fetch('/api/analyze', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json();
  if (!response.ok || !data.ok) {
    throw new Error(data.error || 'Unable to analyze profile.');
  }

  renderLoan(data.loanEligibility);
  renderCredit(data.creditAnalysis);
  renderEmi(data.emiAnalysis);
  renderTips(data.aiTips);

  setStatus(
    data.saved_to_google_sheets
      ? 'Analysis completed and synced to Google Sheets.'
      : 'Analysis completed and stored locally. Connect Google Sheets to enable cloud persistence.'
  );
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  const payload = {
    name: valueOf(fields.name) || 'Anonymous User',
    age: valueOf(fields.age),
    salary: valueOf(fields.salary),
    credit_score: valueOf(fields.creditScore),
    existing_emi: valueOf(fields.existingEmi),
    requested_loan: valueOf(fields.requestedLoan),
    interest_rate: valueOf(fields.interestRate),
    tenure_months: valueOf(fields.tenureMonths),
  };

  try {
    await analyzeProfile(payload);
  } catch (error) {
    setStatus(error.message);
  }
});

Array.from(document.querySelectorAll('[data-scenario]')).forEach((button) => {
  button.addEventListener('click', () => {
    const scenario = scenarios[button.dataset.scenario];
    if (!scenario) {
      return;
    }
    setFormValues({
      name: scenario.name,
      age: scenario.age,
      salary: scenario.salary,
      creditScore: scenario.creditScore,
      existingEmi: scenario.existingEmi,
      requestedLoan: scenario.requestedLoan,
      interestRate: scenario.interestRate,
      tenureMonths: scenario.tenureMonths,
    });
    setStatus(`Scenario ${button.dataset.scenario} loaded. Click Analyze profile to run the assessment.`);
  });
});

demoButton.addEventListener('click', () => {
  const scenario = scenarios[1];
  setFormValues({
    name: scenario.name,
    age: scenario.age,
    salary: scenario.salary,
    creditScore: scenario.creditScore,
    existingEmi: scenario.existingEmi,
    requestedLoan: scenario.requestedLoan,
    interestRate: scenario.interestRate,
    tenureMonths: scenario.tenureMonths,
  });
  setStatus('Demo scenario 1 loaded for a fast presentation flow.');
});

resetButton.addEventListener('click', () => {
  form.reset();
  fields.interestRate.value = 10.5;
  fields.tenureMonths.value = 60;
  loanResult.classList.add('empty');
  creditResult.classList.add('empty');
  emiResult.classList.add('empty');
  tipsResult.classList.add('empty');
  loanResult.textContent = 'No analysis yet.';
  creditResult.textContent = 'No analysis yet.';
  emiResult.textContent = 'No analysis yet.';
  tipsResult.textContent = 'No analysis yet.';
  setStatus('Form reset. Enter a new profile to continue.');
});
