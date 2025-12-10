"""
citypulse_demo.py
Minimal demo of:
 - ingesting "external" issues (demo list)
 - storing into SQLite
 - computing severity rules
 - "notifying" (console)
 - generating a simple weekly text report
No external packages required.
"""
import sqlite3
import datetime
import json
import os
import time

DB = "citypulse_demo.db"

DEMO_ISSUES = [
    {"id":"ext1","type":"pothole","lat":12.97,"lon":77.59,"depth":0.25,"reports":1,"time":"2025-06-01T10:00:00"},
    {"id":"ext2","type":"water_outage","lat":12.98,"lon":77.58,"reports":7,"time":"2025-06-01T11:00:00"},
    {"id":"ext3","type":"streetlight","lat":12.96,"lon":77.60,"reports":2,"time":"2025-06-02T20:00:00"},
    {"id":"ext4","type":"pothole","lat":12.99,"lon":77.61,"depth":0.1,"reports":6,"time":"2025-06-02T09:00:00"},
]

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS issues (
        id TEXT PRIMARY KEY,
        type TEXT,
        lat REAL,
        lon REAL,
        depth REAL,
        reports INTEGER,
        timestamp TEXT,
        severity TEXT
    )
    """)
    conn.commit()
    conn.close()

def upsert_issue(issue):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # upsert: replace if same id
    c.execute("""
    INSERT OR REPLACE INTO issues (id,type,lat,lon,depth,reports,timestamp,severity)
    VALUES (?,?,?,?,?,?,?,?)
    """, (
        issue.get("id"),
        issue.get("type"),
        issue.get("lat"),
        issue.get("lon"),
        issue.get("depth"),
        issue.get("reports", 1),
        issue.get("time"),
        issue.get("severity")
    ))
    conn.commit()
    conn.close()

def severity_rule(issue):
    # simple deterministic rules
    t = issue.get("type")
    reports = issue.get("reports",0)
    depth = issue.get("depth",0)
    if t == "pothole" and depth and depth > 0.2:
        return "high"
    if reports >= 5:
        return "medium"
    if t == "water_outage" and reports >= 3:
        return "medium"
    return "low"

def ingest(demo=True):
    # simulate fetching from external APIs
    print("[ingest] Starting ingestion...")
    source = DEMO_ISSUES if demo else []
    for item in source:
        item_copy = dict(item)
        item_copy["severity"] = severity_rule(item_copy)
        print(f"[ingest] Normalized issue {item_copy['id']} -> severity={item_copy['severity']}")
        upsert_issue(item_copy)
    print("[ingest] Done.")

def notify_high_severity():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id,type,lat,lon,reports,timestamp,severity FROM issues WHERE severity IN ('high','medium')")
    rows = c.fetchall()
    for r in rows:
        payload = {
            "id": r[0], "type": r[1], "lat": r[2], "lon": r[3],
            "reports": r[4], "timestamp": r[5], "severity": r[6]
        }
        # In real app: send email/SMS. Here: print to console as "notification"
        print("[notify] -> NOTIFICATION SENT:", json.dumps(payload))
    conn.close()

def generate_weekly_report(path="weekly_report.txt"):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT type,severity,count(*) FROM issues GROUP BY type,severity")
    rows = c.fetchall()
    conn.close()
    lines = []
    lines.append("CityPulse — Weekly Summary Report")
    lines.append("Generated: " + datetime.datetime.utcnow().isoformat() + "Z")
    lines.append("")
    for (typ, sev, cnt) in rows:
        lines.append(f"{typ} | {sev} : {cnt}")
    report_text = "\n".join(lines)
    with open(path,"w") as f:
        f.write(report_text)
    print(f"[report] Written {path}")
    print(report_text)

def show_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id,type,lat,lon,reports,timestamp,severity FROM issues")
    for r in c.fetchall():
        print("[db]", r)
    conn.close()

def reset():
    if os.path.exists(DB):
        os.remove(DB)
    print("[reset] DB removed.")

if __name__ == "__main__":
    reset()
    init_db()
    ingest(demo=True)
    time.sleep(0.5)
    notify_high_severity()
    print()
    show_db()
    print()
    generate_weekly_report()
