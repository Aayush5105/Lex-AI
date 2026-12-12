"""End-to-end test of Lex AI's main features using the sample contracts (Flask test client)."""
import sys, json, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import os
os.chdir(ROOT)
from dotenv import load_dotenv
load_dotenv(ROOT / ".env", override=True)
import app as lex

SAMPLES = Path(__file__).parent
results = {}

with lex.app.app_context():
    db = lex.get_db()
    user = db.execute("SELECT id FROM users WHERE email='test@legal.com'").fetchone()
    uid = user["id"]

c = lex.app.test_client()
with c.session_transaction() as s:
    s["user_id"] = uid
    s["user_name"] = "Test User"

print("Providers:", c.get("/api/providers").get_json())

ids = {}
for f in ["1_NDA_mutual.txt", "2_Rental_agreement_risky.docx", "3_Employment_agreement.pdf", "4_Hindi_rental_agreement.txt"]:
    t = time.time()
    with open(SAMPLES / f, "rb") as fh:
        r = c.post("/api/contracts", data={"contract": (fh, f), "provider": "auto"}, content_type="multipart/form-data")
    dt = time.time() - t
    j = r.get_json() or {}
    print(f"\n=== UPLOAD {f}: HTTP {r.status_code} in {dt:.0f}s")
    if r.status_code != 200:
        print("  ERROR:", j.get("error")); continue
    ids[f] = j["id"]
    a = j.get("analysis", {})
    print("  analysis keys:", list(a.keys()))
    print("  metadata:", json.dumps(a.get("metadata", {}), ensure_ascii=False)[:400])
    for k in ("risk_score", "overall_risk", "risks", "risk_flags", "red_flags", "clauses"):
        if k in a:
            v = a[k]
            print(f"  {k}:", json.dumps(v, ensure_ascii=False)[:600])
    print("  report preview:", (j.get("report") or "")[:500].replace("\n", " | "))

def ask(fname, q):
    if fname not in ids: return
    r = c.post(f"/api/contracts/{ids[fname]}/ask", json={"question": q, "provider": "auto"})
    j = r.get_json() or {}
    print(f"\n=== ASK [{fname}] {q}\n  HTTP {r.status_code}:", json.dumps(j, ensure_ascii=False)[:600])

ask("2_Rental_agreement_risky.docx", "Can the landlord keep my deposit?")
ask("3_Employment_agreement.pdf", "What is the notice period if I resign?")
ask("1_NDA_mutual.txt", "How long does confidentiality last?")

if "2_Rental_agreement_risky.docx" in ids and "4_Hindi_rental_agreement.txt" in ids:
    r = c.post("/api/contracts/compare", data={"contract_id_a": ids["2_Rental_agreement_risky.docx"], "contract_id_b": ids["4_Hindi_rental_agreement.txt"], "provider": "auto"})
    print("\n=== COMPARE rental vs Hindi rental: HTTP", r.status_code, json.dumps(r.get_json(), ensure_ascii=False)[:800])

if "3_Employment_agreement.pdf" in ids:
    r = c.post(f"/api/contracts/{ids['3_Employment_agreement.pdf']}/translate-report", json={"language": "Hindi"})
    print("\n=== TRANSLATE report to Hindi: HTTP", r.status_code, json.dumps(r.get_json(), ensure_ascii=False)[:400])

print("\nUploaded ids:", ids)
