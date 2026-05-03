import os
import re
import json
import tempfile
from flask import Flask, request, jsonify, send_from_directory
import pdfplumber

app = Flask(__name__, static_folder="static", static_url_path="")

# ─── RED FLAG RULES ───────────────────────────────────────────────────────────
RED_FLAG_RULES = [
    {
        "id": "ip_transfer",
        "category": "Intellectual Property Transfer",
        "risk_level": "HIGH",
        "color": "#FF3B3B",
        "icon": "⚠️",
        "keywords": [
            r"all\s+(intellectual\s+property|ip|work\s+product|inventions?|creations?)\s+.{0,40}(belong|vest|assign|transfer|owned?\s+by)",
            r"(assign|transfer|convey).{0,40}(intellectual\s+property|copyright|patent|trademark)",
            r"work\s+made\s+for\s+hire",
            r"(waive|waiver).{0,40}(moral\s+rights|rights)",
            r"all\s+right[s]?,\s*title\s+and\s+interest",
            r"intellectual\s+property.{0,60}(company|employer|client)",
        ],
        "explanation": "This clause transfers ownership of your creative work, inventions, or intellectual property to the other party. Once signed, you may lose rights to work you created — even outside of work hours.",
        "advice": "Negotiate to limit IP transfer only to work directly related to the project scope, and retain rights to pre-existing work."
    },
    {
        "id": "non_compete",
        "category": "Non-Compete Agreement",
        "risk_level": "HIGH",
        "color": "#FF3B3B",
        "icon": "🚫",
        "keywords": [
            r"non.?compete",
            r"shall\s+not\s+.{0,30}(compete|work\s+for|employed\s+by|engage\s+in)",
            r"(restrict|prohibited?\s+from).{0,40}(competing|similar\s+business)",
            r"competitive\s+activit",
            r"(during|after).{0,20}(term|employment|agreement).{0,40}(not|prohibited|restrict).{0,30}(compet|work|employ)",
        ],
        "explanation": "Non-compete clauses restrict your ability to work for competitors or start a similar business after this contract ends. This can seriously limit your career options.",
        "advice": "Try to limit the duration (max 6-12 months), geographic scope (specific region only), and narrow the definition of 'competitor'."
    },
    {
        "id": "unlimited_liability",
        "category": "Unlimited Liability",
        "risk_level": "HIGH",
        "color": "#FF3B3B",
        "icon": "💸",
        "keywords": [
            r"unlimited\s+liability",
            r"liable\s+for\s+(any|all)\s+(damages|losses|costs)",
            r"indemnif.{0,60}(any|all|unlimited|without\s+limit)",
            r"(hold\s+harmless|indemnify).{0,80}(any\s+and\s+all|unlimited|consequential)",
            r"shall\s+bear\s+all\s+(costs|losses|damages|expenses)",
            r"no\s+cap.{0,20}(liabilit|damages)",
            r"without\s+limitation.{0,30}(liabilit|damages)",
        ],
        "explanation": "This clause makes you financially responsible for any and all damages without a maximum cap. If something goes wrong, you could owe far more than the contract is worth.",
        "advice": "Always negotiate a liability cap — typically capped at the total fees paid under the contract."
    },
    {
        "id": "auto_renewal",
        "category": "Automatic Renewal / Evergreen Clause",
        "risk_level": "MEDIUM",
        "color": "#FF9500",
        "icon": "🔄",
        "keywords": [
            r"auto.?renew",
            r"automatically\s+(renew|extend|continue)",
            r"shall\s+(renew|continue).{0,30}unless.{0,30}(notice|terminat)",
            r"evergreen",
            r"renew.{0,40}without\s+(notice|further\s+action)",
            r"successive\s+(term|period).{0,30}(unless|until)",
        ],
        "explanation": "The contract will automatically renew unless you actively cancel it within a specific notice window. Many people miss this window and are locked in for another full term.",
        "advice": "Set a calendar reminder 60-90 days before the contract end date. Try to negotiate a longer cancellation notice window."
    },
    {
        "id": "unilateral_changes",
        "category": "Unilateral Modification Rights",
        "risk_level": "HIGH",
        "color": "#FF3B3B",
        "icon": "✏️",
        "keywords": [
            r"(reserves?\s+the\s+right|may).{0,40}(modify|amend|change|update).{0,30}(terms|agreement|contract|policy)",
            r"(terms|conditions|policy).{0,30}(may\s+be|can\s+be|will\s+be).{0,20}(changed|modified|updated).{0,30}(without|at\s+any\s+time)",
            r"sole\s+discretion.{0,40}(modify|amend|change)",
            r"unilateral.{0,20}(right|ability).{0,30}(change|modify)",
        ],
        "explanation": "One party can change the terms of this contract at any time, possibly without even notifying you. You could be bound by terms you never agreed to.",
        "advice": "Require mutual written consent for any amendments. If they insist on this clause, ensure it includes a mandatory notice period and your right to exit."
    },
    {
        "id": "broad_nda",
        "category": "Overly Broad Confidentiality / NDA",
        "risk_level": "MEDIUM",
        "color": "#FF9500",
        "icon": "🤐",
        "keywords": [
            r"(all|any)\s+information.{0,40}(confidential|proprietary|secret)",
            r"confidential.{0,60}(without\s+limitation|including\s+but\s+not\s+limited)",
            r"(perpetual|indefinite|unlimited\s+time).{0,30}confidential",
            r"shall\s+not\s+disclose.{0,60}(any|all)",
            r"non.?disclosure.{0,40}(unlimited|perpetual|indefinite)",
        ],
        "explanation": "This NDA covers an unusually broad or indefinite range of information. An overly wide scope can prevent you from discussing your own work history or skills with future clients.",
        "advice": "Limit confidentiality to specific, clearly defined categories of information and set a reasonable time limit (typically 2-5 years)."
    },
    {
        "id": "termination_at_will",
        "category": "One-Sided Termination Rights",
        "risk_level": "MEDIUM",
        "color": "#FF9500",
        "icon": "🔚",
        "keywords": [
            r"(terminate|cancel).{0,30}(at\s+will|without\s+cause|at\s+any\s+time|for\s+any\s+reason)",
            r"(sole\s+discretion|unilateral).{0,40}(terminat|cancel|end)",
            r"may\s+terminate.{0,20}(immediately|without\s+notice|without\s+cause)",
            r"terminate\s+this\s+agreement.{0,30}(any\s+time|immediately).{0,60}(without|no)\s+(cause|reason|notice)",
        ],
        "explanation": "One party can end this contract at any time for any reason. This creates significant instability — you could lose the contract without warning or compensation.",
        "advice": "Negotiate a minimum notice period (30-90 days) and ensure termination-for-convenience includes a kill fee or payment for work completed."
    },
    {
        "id": "governing_law",
        "category": "Unfavorable Governing Law / Jurisdiction",
        "risk_level": "LOW",
        "color": "#FFD60A",
        "icon": "⚖️",
        "keywords": [
            r"governed\s+by.{0,30}laws?\s+of",
            r"jurisdiction.{0,40}(exclusive|courts?\s+of)",
            r"disputes?.{0,40}(resolved|settled|heard).{0,30}(courts?\s+of|in)",
            r"venue.{0,30}(shall\s+be|is).{0,20}(courts?\s+of|in)",
        ],
        "explanation": "This sets where and under which legal system disputes must be resolved. If it's a distant location or unfamiliar legal system, resolving any dispute becomes expensive and complicated for you.",
        "advice": "Try to negotiate for your local jurisdiction or agree to online arbitration for smaller disputes."
    },
    {
        "id": "data_sharing",
        "category": "Data Collection & Sharing",
        "risk_level": "MEDIUM",
        "color": "#FF9500",
        "icon": "📊",
        "keywords": [
            r"(collect|share|sell|transfer|disclose).{0,40}(personal\s+data|user\s+data|information).{0,40}(third\s+part|partner|affiliate)",
            r"data.{0,20}(may\s+be|will\s+be|can\s+be).{0,30}(shared|sold|transferred|disclosed)",
            r"(third\s+part|partner|affiliate).{0,40}(access|receive|use).{0,30}(your\s+data|personal\s+information)",
            r"right\s+to\s+use.{0,40}(data|information).{0,40}(commercial|marketing|advertising)",
        ],
        "explanation": "Your personal data or information may be shared with, or sold to, third parties. This can impact your privacy and potentially expose sensitive information.",
        "advice": "Request explicit opt-out rights and a complete list of third parties who may receive your data."
    },
    {
        "id": "penalty_clause",
        "category": "Excessive Penalty / Liquidated Damages",
        "risk_level": "HIGH",
        "color": "#FF3B3B",
        "icon": "💰",
        "keywords": [
            r"liquidated\s+damages",
            r"penalty.{0,40}(clause|provision|fee)",
            r"shall\s+pay.{0,30}\$[\d,]+.{0,20}(penalty|damages|fee)",
            r"(breach|violation).{0,40}(penalty|liquidated|damages).{0,40}\$",
            r"(fine|forfeit).{0,30}(amount|sum|fee).{0,30}(breach|violat)",
        ],
        "explanation": "This clause imposes a pre-set financial penalty if you breach the contract. These can sometimes be disproportionately high relative to actual damages.",
        "advice": "Ensure any liquidated damages amount is reasonable and proportional to actual potential losses. Challenge amounts that seem punitive rather than compensatory."
    },
]

# ─── NLP ENGINE ───────────────────────────────────────────────────────────────
def extract_text_from_pdf(file_path):
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

def split_into_sentences(text):
    # Split on sentence-ending punctuation, keeping reasonable chunks
    text = re.sub(r'\n+', ' ', text)
    sentences = re.split(r'(?<=[.;])\s+(?=[A-Z])', text)
    return [s.strip() for s in sentences if len(s.strip()) > 20]

def analyze_contract(text):
    sentences = split_into_sentences(text)
    findings = []
    matched_sentences = set()

    for rule in RED_FLAG_RULES:
        rule_findings = []
        for sentence in sentences:
            if id(sentence) in matched_sentences:
                continue
            sentence_lower = sentence.lower()
            for pattern in rule["keywords"]:
                if re.search(pattern, sentence_lower, re.IGNORECASE):
                    # Get a snippet (max 200 chars)
                    snippet = sentence[:300] + ("..." if len(sentence) > 300 else "")
                    rule_findings.append(snippet)
                    matched_sentences.add(id(sentence))
                    break

        if rule_findings:
            findings.append({
                "id": rule["id"],
                "category": rule["category"],
                "risk_level": rule["risk_level"],
                "color": rule["color"],
                "icon": rule["icon"],
                "explanation": rule["explanation"],
                "advice": rule["advice"],
                "clauses_found": rule_findings[:3],  # max 3 examples per rule
                "count": len(rule_findings)
            })

    # Calculate risk score
    score = 100
    for f in findings:
        if f["risk_level"] == "HIGH":
            score -= 20 * min(f["count"], 2)
        elif f["risk_level"] == "MEDIUM":
            score -= 10 * min(f["count"], 2)
        elif f["risk_level"] == "LOW":
            score -= 5 * min(f["count"], 2)
    score = max(0, score)

    # Overall verdict
    high_count = sum(1 for f in findings if f["risk_level"] == "HIGH")
    if score >= 80:
        verdict = "LOW RISK"
        verdict_color = "#30D158"
        verdict_desc = "This contract appears relatively safe. A few minor items to review."
    elif score >= 55:
        verdict = "MODERATE RISK"
        verdict_color = "#FF9500"
        verdict_desc = "Proceed with caution. Several clauses need review before signing."
    else:
        verdict = "HIGH RISK"
        verdict_color = "#FF3B3B"
        verdict_desc = "Do NOT sign without legal advice. Multiple high-risk clauses detected."

    return {
        "score": score,
        "verdict": verdict,
        "verdict_color": verdict_color,
        "verdict_desc": verdict_desc,
        "total_flags": len(findings),
        "high_risk": sum(1 for f in findings if f["risk_level"] == "HIGH"),
        "medium_risk": sum(1 for f in findings if f["risk_level"] == "MEDIUM"),
        "low_risk": sum(1 for f in findings if f["risk_level"] == "LOW"),
        "findings": findings,
        "word_count": len(text.split()),
        "sentence_count": len(sentences),
    }

# ─── ROUTES ───────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file"}), 400

    # Save temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        text = extract_text_from_pdf(tmp_path)
        if not text.strip():
            return jsonify({"error": "Could not extract text from this PDF. Make sure it's not a scanned image."}), 400
        result = analyze_contract(text)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        os.unlink(tmp_path)

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
