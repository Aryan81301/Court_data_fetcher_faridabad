import os
import sqlite3
import requests
from flask import Flask, render_template_string, request, send_file
from bs4 import BeautifulSoup
from datetime import datetime

app = Flask(__name__)
DB_NAME = "queries.db"

# HTML Template with Bootstrap
TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Court Data Fetcher</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
<div class="container mt-5">
    <div class="card shadow-lg rounded-4">
        <div class="card-body">
            <h2 class="mb-4 text-center text-primary">📄 Court Case Fetcher - Faridabad</h2>
            <form method="post">
                <div class="mb-3">
                    <label class="form-label">Case Type</label>
                    <input name="case_type" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">Case Number</label>
                    <input name="case_number" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">Filing Year</label>
                    <input name="filing_year" class="form-control" required>
                </div>
                <button type="submit" class="btn btn-primary w-100">🔍 Fetch Case Details</button>
            </form>

            {% if error %}
                <div class="alert alert-danger mt-4">{{ error }}</div>
            {% endif %}

            {% if result %}
                <div class="alert alert-success mt-4">
                    <h5>🎯 Case Details</h5>
                    <ul class="list-unstyled">
                        <li><strong>Parties:</strong> {{ result.parties }}</li>
                        <li><strong>Filing Date:</strong> {{ result.filing_date }}</li>
                        <li><strong>Next Hearing:</strong> {{ result.next_hearing }}</li>
                        {% if result.pdf_url %}
                            <li><a class="btn btn-outline-success mt-2" href="/download?url={{ result.pdf_url }}">📥 Download Latest Order PDF</a></li>
                        {% endif %}
                    </ul>
                </div>
            {% endif %}
        </div>
    </div>
</div>
</body>
</html>
"""

# Initialize SQLite DB
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_type TEXT,
                case_number TEXT,
                filing_year TEXT,
                timestamp DATETIME,
                raw_response TEXT
            )
        ''')
init_db()

# Dummy scraping function (replace with real one later)
def fetch_case_data(case_type, case_number, filing_year):
    session = requests.Session()
    headers = {"User-Agent": "Mozilla/5.0"}
    
    try:
        # Simulated response from court portal
        search_url = "https://services.ecourts.gov.in/ecourtindia_v6/?p=casestatus/index"
        payload = {
            "stateCode": "HR",
            "distCode": "FBD",
            "courtCode": "1",
            "caseType": case_type.upper(),
            "caseNo": case_number,
            "caseYear": filing_year
        }
        response = session.get(search_url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')

        # Dummy parsed info
        parties = "John Doe vs State"
        filing_date = "2015-01-15"
        next_hearing = "2025-08-10"
        pdf_url = "https://ecourts.gov.in/download/sample_order.pdf"

        return {
            "parties": parties,
            "filing_date": filing_date,
            "next_hearing": next_hearing,
            "pdf_url": pdf_url,
            "raw_html": response.text
        }
    
    except Exception as e:
        raise RuntimeError(f"Error fetching case data: {e}")

@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        case_type = request.form['case_type']
        case_number = request.form['case_number']
        filing_year = request.form['filing_year']
        try:
            data = fetch_case_data(case_type, case_number, filing_year)
            # Log to SQLite
            with sqlite3.connect(DB_NAME) as conn:
                conn.execute('''
                    INSERT INTO queries (case_type, case_number, filing_year, timestamp, raw_response)
                    VALUES (?, ?, ?, ?, ?)
                ''', (case_type, case_number, filing_year, datetime.now(), data["raw_html"]))

            return render_template_string(TEMPLATE, result=data)
        except Exception as e:
            return render_template_string(TEMPLATE, error=str(e))
    return render_template_string(TEMPLATE)

@app.route('/download')
def download():
    url = request.args.get('url')
    filename = "latest_order.pdf"
    r = requests.get(url)
    with open(filename, 'wb') as f:
        f.write(r.content)
    return send_file(filename, as_attachment=True)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
