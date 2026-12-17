from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from functools import wraps
import sqlite3, os, secrets, hashlib
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "gst-demo-change-this-secret")
DB = os.path.join(os.path.dirname(__file__), "registry.db")

SAMPLE_DATA = [
    ("27AABCU9603R1ZM","URBAN COMPANY LIMITED","Maharashtra","Active","Private Limited Company","services"),
    ("29AAACH7409R1Z8","HINDUSTAN UNILEVER LIMITED","Karnataka","Active","Public Limited Company","manufacturing"),
    ("19AAACG5678H1Z2","EASTERN TRADING CO","West Bengal","Active","Partnership","trading"),
    ("07AAACD1234F1Z5","DELHI DIGITAL SOLUTIONS","Delhi","Active","Private Limited Company","services"),
    ("33AABCT9876P1Z4","TAMIL TECH ENTERPRISES","Tamil Nadu","Active","Proprietorship","technology"),
    ("24AAACR2468M1Z7","RAJASTHAN RETAIL MART","Gujarat","Cancelled","Partnership","retail"),
    ("09AABCF1357Q1Z6","NORTHSTAR FOODS PRIVATE LIMITED","Uttar Pradesh","Active","Private Limited Company","food"),
    ("36AAACM8642L1Z3","DECCAN MEDICAL SUPPLIES","Telangana","Active","Proprietorship","trading"),
]

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS businesses (
            gstin TEXT PRIMARY KEY, name TEXT, state TEXT, status TEXT,
            constitution TEXT, category TEXT, address TEXT, taxpayer_type TEXT,
            registration_date TEXT
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, key_hash TEXT UNIQUE,
            prefix TEXT, created TEXT, last_used TEXT, active INTEGER DEFAULT 1
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, business_name TEXT, gstin TEXT,
            email TEXT, phone TEXT, status TEXT, created TEXT
        )""")
        count = con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
        if count == 0:
            for gstin,name,state,status,constitution,category in SAMPLE_DATA:
                con.execute("""INSERT INTO businesses VALUES (?,?,?,?,?,?,?,?,?)""",
                    (gstin,name,state,status,constitution,category,
                     f"Demo business address, {state}, India", "Regular", "2022-04-01"))

def get_businesses():
    with connect() as con:
        return con.execute("SELECT * FROM businesses ORDER BY name").fetchall()

def api_key_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        key = request.headers.get("X-API-Key") or request.args.get("api_key")
        if not key:
            return jsonify({"error":"API key required","hint":"Send X-API-Key header"}), 401
        hashed = hashlib.sha256(key.encode()).hexdigest()
        with connect() as con:
            row = con.execute("SELECT id FROM api_keys WHERE key_hash=? AND active=1",(hashed,)).fetchone()
            if not row:
                return jsonify({"error":"Invalid or revoked API key"}), 403
            con.execute("UPDATE api_keys SET last_used=? WHERE id=?",
                        (datetime.now().strftime("%Y-%m-%d %H:%M"), row["id"]))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    with connect() as con:
        stats = {
            "businesses": con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0],
            "enrollments": con.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0],
            "developers": con.execute("SELECT COUNT(*) FROM api_keys WHERE active=1").fetchone()[0],
            "requests": 0
        }
    return render_template("index.html", stats=stats)

@app.route("/search")
def search_page():
    q = request.args.get("q","").strip().upper()
    mode = request.args.get("mode","gstin")
    results = []
    if q:
        with connect() as con:
            if mode == "name":
                results = con.execute("SELECT * FROM businesses WHERE UPPER(name) LIKE ? ORDER BY name", (f"%{q}%",)).fetchall()
            else:
                results = con.execute("SELECT * FROM businesses WHERE UPPER(gstin)=? OR UPPER(gstin) LIKE ? ORDER BY name", (q,f"%{q}%")).fetchall()
    return render_template("search.html", q=q, mode=mode, results=results)

@app.route("/directory")
def directory():
    return render_template("directory.html", businesses=get_businesses())

@app.route("/services")
def services():
    return render_template("services.html")

@app.route("/enrollment", methods=["GET","POST"])
def enrollment():
    if request.method == "POST":
        data = [request.form.get(k,"").strip() for k in ("business_name","gstin","email","phone")]
        if not all(data):
            flash("Please complete all fields.", "error")
        else:
            with connect() as con:
                cur = con.execute("INSERT INTO enrollments (business_name,gstin,email,phone,status,created) VALUES (?,?,?,?,?,?)",
                    (*data,"Submitted",datetime.now().strftime("%Y-%m-%d %H:%M")))
                ref = cur.lastrowid
            return redirect(url_for("track", ref=ref))
    return render_template("enrollment.html")

@app.route("/track")
def track():
    ref = request.args.get("ref","").strip()
    record = None
    if ref.isdigit():
        with connect() as con:
            record = con.execute("SELECT * FROM enrollments WHERE id=?", (int(ref),)).fetchone()
    return render_template("track.html", record=record, ref=ref)

@app.route("/developer")
def developer():
    with connect() as con:
        keys = con.execute("SELECT * FROM api_keys ORDER BY id DESC").fetchall()
    new_key = session.pop("new_api_key", None)
    return render_template("developer.html", keys=keys, session_key=new_key)

@app.route("/developer/generate", methods=["POST"])
def generate_key():
    name = request.form.get("name","").strip()
    if not name:
        flash("Enter an agent or application name.", "error")
        return redirect(url_for("developer"))
    raw = "gst_demo_" + secrets.token_urlsafe(24)
    hashed = hashlib.sha256(raw.encode()).hexdigest()
    with connect() as con:
        con.execute("INSERT INTO api_keys (name,key_hash,prefix,created,active) VALUES (?,?,?,?,1)",
                    (name,hashed,raw[:16],datetime.now().strftime("%Y-%m-%d %H:%M")))
    session["new_api_key"] = raw
    return redirect(url_for("developer"))

@app.route("/developer/revoke/<int:key_id>", methods=["POST"])
def revoke_key(key_id):
    with connect() as con:
        con.execute("UPDATE api_keys SET active=0 WHERE id=?", (key_id,))
    flash("API key revoked.", "success")
    return redirect(url_for("developer"))

@app.route("/api/v1/gst/search")
@api_key_required
def api_gst_search():
    q = request.args.get("gstin","").strip().upper()
    if not q:
        return jsonify({"error":"gstin query parameter is required"}), 400
    with connect() as con:
        row = con.execute("SELECT * FROM businesses WHERE gstin=?", (q,)).fetchone()
    if not row:
        return jsonify({"found":False,"message":"No demo record found","gstin":q}), 404
    return jsonify({"found":True,"data":dict(row),"data_source":"DEMO DATA — NOT GOVERNMENT VERIFIED"})

@app.route("/api/v1/businesses")
@api_key_required
def api_businesses():
    q = request.args.get("q","").strip()
    with connect() as con:
        rows = con.execute("SELECT gstin,name,state,status,constitution,category FROM businesses WHERE name LIKE ? OR gstin LIKE ? ORDER BY name",
                           (f"%{q}%",f"%{q}%")).fetchall()
    return jsonify({"count":len(rows),"results":[dict(r) for r in rows],"data_source":"DEMO DATA"})

@app.route("/api/v1/health")
def api_health():
    return jsonify({"status":"ok","service":"GST Business Registry Demo API","mode":"demo"})

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"),404

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
