"""Overnight Lex AI test runner. Writes results.json and a log as it goes."""
import sys, os, json, time, traceback
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from dotenv import load_dotenv; load_dotenv(ROOT / ".env", override=True)
import app as lex
from rag import extract_text

GAP = int(os.getenv("TEST_GAP", "25"))
RESULTS = HERE / "results.json"
results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}

# facts that should appear in the analysis/report (case-insensitive, digits normalised)
EXPECT = {
    "E01": ["4,50,000", "Hyderabad"], "E02": ["4,50,000"], "E03": ["Anil Verma", "50%"], "E04": ["95,00,000"],
    "E05": ["Nikhil Rao"], "E06": ["4,80,000"], "E07": ["Rohan"], "E08": ["95,00,000"], "E09": ["4,80,000"],
    "H01": ["5,40,000"], "H02": ["60,00,000"], "H03": ["60,00,000"], "M01": ["20,000"], "M02": ["60:40"],
    "T01": ["10,00,000"], "G01": ["3,00,000"], "B01": ["35,000"], "F01": ["38"], "S01": ["1.100", "1,100"],
    "X01": ["4,00,000"], "Z07": ["22,000"], "Z09": ["4,80,000"], "Z10": ["20,000"],
}

with lex.app.app_context():
    uid = lex.get_db().execute("SELECT id FROM users WHERE email='test@legal.com'").fetchone()["id"]
c = lex.app.test_client()
with c.session_transaction() as s:
    s["user_id"] = uid

def save():
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

def norm(s):
    return s.lower().replace(" ", "")

docs = sorted((HERE / "docs").iterdir())
for p in docs:
    key = p.name
    if key in results and results[key].get("done"):
        continue
    r = {"file": key, "size_kb": round(p.stat().st_size / 1024, 1)}
    try:
        t0 = time.time(); txt = extract_text(p); r["extract_s"] = round(time.time() - t0, 1)
        r["extracted_chars"] = len(txt.strip()); r["extract_preview"] = txt.strip()[:160]
    except Exception as e:
        r["extract_error"] = str(e)[:300]
    t0 = time.time()
    try:
        with open(p, "rb") as fh:
            resp = c.post("/api/contracts", data={"contract": (fh, key)}, content_type="multipart/form-data")
        r["http"] = resp.status_code
        j = resp.get_json(silent=True) or {}
    except Exception as e:
        r["http"] = "EXC"; r["error"] = traceback.format_exc()[-600:]; j = {}
    r["upload_s"] = round(time.time() - t0, 1)
    if r.get("http") == 200:
        a = j.get("analysis", {}); meta = a.get("metadata", {})
        r["id"] = j.get("id"); r["meta"] = meta
        r["risks"] = [(x.get("severity"), x.get("description", "")[:140]) for x in a.get("risks", [])]
        r["n_key_clauses"] = len(a.get("key_clauses", []) or [])
        rep = j.get("report") or ""
        r["report_len"] = len(rep)
        r["headings"] = [l for l in rep.splitlines() if l.startswith("#")]
        blob = norm(json.dumps(a, ensure_ascii=False) + rep)
        exp = EXPECT.get(key[:3])
        if exp:
            r["facts_found"] = any(norm(e) in blob for e in exp)
            r["facts_expected"] = exp
    else:
        r["error"] = (j.get("error") if isinstance(j, dict) else None) or r.get("error")
    r["done"] = True
    results[key] = r; save()
    print(f"[{time.strftime('%H:%M:%S')}] {key}: HTTP {r.get('http')} {r['upload_s']}s chars={r.get('extracted_chars')} "
          f"lang={r.get('meta', {}).get('original_language')} risk={r.get('meta', {}).get('overall_risk_level')} "
          f"facts={r.get('facts_found')} err={str(r.get('error'))[:120]}", flush=True)
    time.sleep(GAP)

# ---- Q&A, translation and compare on a subset ----
extra = results.setdefault("_extra", {})
def ask(fname, q, lang=""):
    k = f"ask::{fname}::{q}::{lang}"
    if k in extra or fname not in results or not results[fname].get("id"):
        return
    t0 = time.time()
    resp = c.post(f"/api/contracts/{results[fname]['id']}/ask", json={"question": q, "provider": "auto", "language": lang, "response_language": lang})
    j = resp.get_json(silent=True) or {}
    extra[k] = {"http": resp.status_code, "s": round(time.time() - t0, 1), "answer": (j.get("answer") or j.get("error") or "")[:500]}
    save(); print(f"[{time.strftime('%H:%M:%S')}] {k}: {extra[k]['http']} {extra[k]['answer'][:150]}", flush=True)
    time.sleep(GAP)

ask("E01_service_agreement_long.pdf", "Can the provider terminate early and with how much notice?")
ask("E02_service_agreement_very_long_30p.pdf", "What is the response time for Priority 1 incidents?")
ask("H01_hindi_employment.docx", "What is the notice period?")
ask("H01_hindi_employment.docx", "नोटिस अवधि क्या है?", "Hindi")
ask("M01_marathi_rent.txt", "Can the landlord deduct from the deposit?", "Marathi")
ask("T01_tamil_nda.docx", "What is the penalty for breach?")
ask("F01_french_employment.pdf", "Is overtime paid?")
ask("S01_spanish_lease.docx", "Who pays for repairs?")
ask("E03_partnership_with_table.docx", "What is Salim Khan's profit share?")
ask("Z07_table_only_rental.docx", "How much is the deposit?")
ask("E04_sale_agreement_flat.txt", "What is the capital of France?")

def translate(fname, lang):
    k = f"translate::{fname}::{lang}"
    if k in extra or fname not in results or not results[fname].get("id"):
        return
    t0 = time.time()
    resp = c.post(f"/api/contracts/{results[fname]['id']}/translate-report", json={"language": lang})
    j = resp.get_json(silent=True) or {}
    extra[k] = {"http": resp.status_code, "s": round(time.time() - t0, 1), "preview": (j.get("report") or j.get("error") or "")[:300]}
    save(); print(f"[{time.strftime('%H:%M:%S')}] {k}: {extra[k]['http']} {extra[k]['preview'][:120]}", flush=True)
    time.sleep(GAP)

translate("E04_sale_agreement_flat.txt", "Marathi")
translate("E01_service_agreement_long.pdf", "Tamil")
translate("H01_hindi_employment.docx", "English")
translate("F01_french_employment.pdf", "Gujarati")

def compare(a, b):
    k = f"compare::{a}::{b}"
    if k in extra or not results.get(a, {}).get("id") or not results.get(b, {}).get("id"):
        return
    t0 = time.time()
    resp = c.post("/api/contracts/compare", data={"contract_id_a": results[a]["id"], "contract_id_b": results[b]["id"], "provider": "auto"})
    j = resp.get_json(silent=True) or {}
    extra[k] = {"http": resp.status_code, "s": round(time.time() - t0, 1), "preview": json.dumps(j, ensure_ascii=False)[:400]}
    save(); print(f"[{time.strftime('%H:%M:%S')}] {k}: {extra[k]['http']}", flush=True)
    time.sleep(GAP)

compare("M01_marathi_rent.txt", "S01_spanish_lease.docx")
compare("E01_service_agreement_long.pdf", "E02_service_agreement_very_long_30p.pdf")
compare("H01_hindi_employment.docx", "F01_french_employment.pdf")

# re-run analysis consistency: upload the same file twice more
for rep_i in (2, 3):
    k = f"repeat::E04::{rep_i}"
    if k in extra:
        continue
    with open(HERE / "docs" / "E04_sale_agreement_flat.txt", "rb") as fh:
        resp = c.post("/api/contracts", data={"contract": (fh, "E04_sale_agreement_flat.txt")}, content_type="multipart/form-data")
    j = resp.get_json(silent=True) or {}
    extra[k] = {"http": resp.status_code, "risk": (j.get("analysis") or {}).get("metadata", {}).get("overall_risk_level"),
                "n_risks": len((j.get("analysis") or {}).get("risks", []))}
    save(); print(f"[{time.strftime('%H:%M:%S')}] {k}: {extra[k]}", flush=True)
    time.sleep(GAP)

print("ALL DONE", flush=True)
