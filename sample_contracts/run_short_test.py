"""Upload the short samples to Lex AI and show what it returns."""
import sys, os, json, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from dotenv import load_dotenv; load_dotenv(ROOT / ".env", override=True)
import app as lex
from rag import extract_text  # noqa

with lex.app.app_context():
    uid = lex.get_db().execute("SELECT id FROM users WHERE email='test@legal.com'").fetchone()["id"]
c = lex.app.test_client()
with c.session_transaction() as s:
    s["user_id"] = uid

files = sys.argv[1:] or ["5_Loan_half_page.pdf", "6_Work_order_few_lines.pdf", "7_Work_order_few_lines.docx",
                         "8_Loan_scanned_image.png", "9_Loan_scanned.pdf"]
for f in files:
    p = ROOT / "sample_contracts" / f
    try:
        txt = extract_text(p)
        print(f"\n=== {f}: extracted {len(txt.strip())} chars")
    except Exception as e:
        print(f"\n=== {f}: extract error {type(e).__name__}: {e}")
    t = time.time()
    with open(p, "rb") as fh:
        r = c.post("/api/contracts", data={"contract": (fh, f)}, content_type="multipart/form-data")
    j = r.get_json() or {}
    print(f"  upload HTTP {r.status_code} in {time.time()-t:.0f}s")
    if r.status_code != 200:
        print("  ERROR:", j.get("error")); continue
    a = j["analysis"]
    print("  meta:", json.dumps(a.get("metadata"), ensure_ascii=False))
    print("  risks:", [ (x.get("severity"), x.get("description","")[:90]) for x in a.get("risks", [])])
    print("  report head:", j["report"][:250].replace("\n", " | "))
