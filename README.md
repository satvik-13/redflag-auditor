# 🚩 RedFlag — Automated Legal Contract Auditor

An NLP-powered web app that scans legal contracts (PDF) for risky clauses and explains them in plain English.

Built with Python + Flask + pdfplumber. No paid APIs. No data stored.

---

## 🚀 Deploy on Render (Free, Recommended)

1. Push this folder to a GitHub repo
2. Go to [render.com](https://render.com) → **New Web Service**
3. Connect your GitHub repo
4. Render auto-detects `render.yaml` — just click **Deploy**
5. Your app is live at `https://redflag-contract-auditor.onrender.com`

---

## 🚀 Deploy on Railway (Alternative)

1. Push to GitHub
2. Go to [railway.app](https://railway.app) → **New Project → Deploy from GitHub**
3. Select repo → Railway detects the Procfile automatically
4. Done! You get a free `*.up.railway.app` URL

---

## 💻 Run Locally

```bash
pip install -r requirements.txt
python app.py
# Open http://localhost:5000
```

---

## 🔍 What It Detects

| Category | Risk Level |
|---|---|
| Intellectual Property Transfer | 🔴 HIGH |
| Non-Compete Agreement | 🔴 HIGH |
| Unlimited Liability | 🔴 HIGH |
| Unilateral Modification Rights | 🔴 HIGH |
| Excessive Penalty / Liquidated Damages | 🔴 HIGH |
| Automatic Renewal Clause | 🟠 MEDIUM |
| Overly Broad NDA | 🟠 MEDIUM |
| One-Sided Termination Rights | 🟠 MEDIUM |
| Data Collection & Sharing | 🟠 MEDIUM |
| Governing Law / Jurisdiction | 🟡 LOW |

---

## 📁 Project Structure

```
contract-auditor/
├── app.py              # Flask backend + NLP engine
├── static/
│   └── index.html      # Frontend (single file)
├── requirements.txt
├── Procfile            # For Render/Railway
├── render.yaml         # One-click Render deploy
└── README.md
```

---

## ⚠️ Disclaimer

This tool is for informational purposes only and does not constitute legal advice.
Always consult a qualified lawyer before signing contracts.

---

**Team 6** — Python Mini Project
