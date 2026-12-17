# GST Business Registry — College Demo Project

A Flask + SQLite mock GST lookup portal inspired by the supplied reference screenshot. It includes GSTIN/business-name search, a demo directory, enrollment tracking, and a developer API key page.

## Run on Windows / VS Code

1. Extract the ZIP.
2. Open the **inner `gst-business-registry` folder** in VS Code (the folder containing `app.py` and `requirements.txt`).
3. In the terminal run:

```powershell
python -m pip install -r requirements.txt
python app.py
```

4. Visit http://127.0.0.1:5000

The SQLite database `registry.db` is created automatically on first run.

## Demo GSTINs

- 27AABCU9603R1ZM
- 29AAACH7409R1Z8
- 19AAACG5678H1Z2
- 07AAACD1234F1Z5
- 33AABCT9876P1Z4
- 24AAACR2468M1Z7
- 09AABCF1357Q1Z6
- 36AAACM8642L1Z3

## API access

Open **Developer API** in the navigation, enter an application name, and generate a key. Copy the full key immediately; for security, only its prefix is stored and the full key is shown only once.

Example request (replace YOUR_KEY):

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/v1/gst/search?gstin=27AABCU9603R1ZM" -Headers @{"X-API-Key"="YOUR_KEY"}
```

Endpoints:
- `GET /api/v1/health` — public health check
- `GET /api/v1/gst/search?gstin=...` — GSTIN lookup (API key required)
- `GET /api/v1/businesses?q=...` — search demo businesses (API key required)

## Important data notice

This is a fictional demonstration database. It is not affiliated with or endorsed by the Government of India or GSTN. The sample records are not verified GST registrations. Do not use it for real tax, lending, KYC, or compliance decisions. Real GST data access requires an authorized provider and applicable permissions.
