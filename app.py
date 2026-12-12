import os
import sqlite3
import uuid
import json
import socket
from functools import wraps
from pathlib import Path
import random
import string
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from flask import Flask, flash, g, jsonify, redirect, render_template, request, session, url_for, send_file
from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
from werkzeug.security import check_password_hash, generate_password_hash
from gtts import gTTS
import tempfile
import re

from rag import ContractRAG, _llm_call, extract_text, translate_to_english, compare_contracts

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
UPLOAD_DIR = BASE_DIR / "uploads"
DATABASE = BASE_DIR / "contractlens.db"
TTS_CACHE_DIR = BASE_DIR / "tts_cache"

# Maps human-readable language names (lowercase) to gTTS / BCP-47 codes.
# Used when the user translates the report to produce matching TTS audio.
LANGUAGE_CODE_MAP: dict[str, str] = {
    "english": "en", "hindi": "hi", "marathi": "mr", "tamil": "ta",
    "telugu": "te", "kannada": "kn", "malayalam": "ml", "gujarati": "gu",
    "bengali": "bn", "punjabi": "pa", "odia": "or", "urdu": "ur",
    "french": "fr", "spanish": "es", "german": "de", "italian": "it",
    "portuguese": "pt", "dutch": "nl", "russian": "ru", "arabic": "ar",
    "japanese": "ja", "korean": "ko", "chinese": "zh-CN",
    "chinese (simplified)": "zh-CN", "chinese (traditional)": "zh-TW",
    "turkish": "tr", "polish": "pl", "vietnamese": "vi", "thai": "th",
    "indonesian": "id", "malay": "ms", "swahili": "sw",
}
UPLOAD_DIR.mkdir(exist_ok=True)
TTS_CACHE_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-before-production")
oauth = OAuth(app)
if os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"):
    oauth.register(
        name="google",
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

contracts: dict[str, ContractRAG] = {}
# Tracks the active display language chosen per contract in the UI.
# Key: contract_id  Value: {"name": "Marathi", "code": "mr"}
# When set, Q&A answers and TTS audio are produced in that language.
contract_ui_language: dict[str, dict] = {}
user_contracts: dict[int, set[str]] = {}  # Track user's contract IDs


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    with sqlite3.connect(DATABASE) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS contracts (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            file_type TEXT NOT NULL,
            original_text TEXT NOT NULL,
            analysis_json TEXT,
            report_markdown TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS otp_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            otp_code TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT NOT NULL,
            used INTEGER DEFAULT 0
        )""")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            # Return JSON 401 for API/AJAX requests so the browser doesn't
            # follow a redirect and deliver an HTML page to fetch().json()
            if request.is_json or request.path.startswith("/api/"):
                return jsonify(error="Session expired. Please refresh the page and log in again."), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def generate_otp():
    """Generate a 6-digit OTP code."""
    return ''.join(random.choices(string.digits, k=6))


def send_otp_email(email, otp_code):
    """Send OTP code via email."""
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    from_email = os.getenv("FROM_EMAIL", smtp_user)
    
    if not smtp_user or not smtp_password:
        raise ValueError("Email configuration missing. Set SMTP_USER and SMTP_PASSWORD in .env")
    
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = email
    msg['Subject'] = "Your Login Code - Lex AI"
    
    body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2563eb;">Your Login Code</h2>
                <p>Hello,</p>
                <p>Your One-Time Password (OTP) for signing in to Lex AI is:</p>
                <div style="background-color: #f3f4f6; padding: 20px; text-align: center; border-radius: 8px; margin: 20px 0;">
                    <h1 style="font-size: 36px; letter-spacing: 8px; margin: 0; color: #2563eb;">{otp_code}</h1>
                </div>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this code, please ignore this email.</p>
                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                <p style="font-size: 12px; color: #6b7280;">Lex AI - Secure Contract Review Platform</p>
            </div>
        </body>
    </html>
    """
    
    msg.attach(MIMEText(body, 'html'))
    
    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        return True
    except Exception as e:
        app.logger.error(f"Failed to send OTP email: {e}")
        raise


def store_otp(email, otp_code):
    """Store OTP in database with expiration."""
    db = get_db()
    expires_at = (datetime.utcnow() + timedelta(minutes=10)).isoformat()
    
    # Invalidate old OTPs for this email
    db.execute("UPDATE otp_codes SET used = 1 WHERE email = ? AND used = 0", (email,))
    
    # Store new OTP
    db.execute(
        "INSERT INTO otp_codes (email, otp_code, expires_at) VALUES (?, ?, ?)",
        (email, otp_code, expires_at)
    )
    db.commit()


def verify_otp(email, otp_code):
    """Verify OTP code for email."""
    db = get_db()
    now = datetime.utcnow().isoformat()
    
    row = db.execute(
        "SELECT * FROM otp_codes WHERE email = ? AND otp_code = ? AND used = 0 AND expires_at > ? ORDER BY created_at DESC LIMIT 1",
        (email, otp_code, now)
    ).fetchone()
    
    if row:
        # Mark OTP as used
        db.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (row["id"],))
        db.commit()
        return True
    
    return False


# --- PAGE ROUTES ---

@app.get("/")
def index():
    if "user_id" in session:
        return redirect(url_for("app_workspace"))
    return render_template("landing.html")


@app.get("/landing")
def landing():
    return render_template("landing.html")


@app.get("/app")
@login_required
def app_workspace():
    return render_template("index.html")


@app.get("/contracts")
@login_required
def contracts_page():
    return render_template("contracts.html")


@app.get("/compare")
@login_required
def compare_page():
    return render_template("compare.html")


@app.get("/settings")
@login_required
def settings_page():
    return render_template("settings.html")


@app.get("/security")
def security_page():
    return render_template("security.html", section="security")


@app.get("/privacy")
def privacy_page():
    return render_template("security.html", section="privacy")


@app.get("/terms")
def terms_page():
    return render_template("security.html", section="terms")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        action = request.form.get("action", "verify_otp")
        email = request.form.get("email", "").strip().lower()
        
        if action == "send_otp":
            # Step 1: Send OTP to email
            if not email:
                flash("Please enter your email address.", "error")
                return render_template("auth.html", mode="login")
            
            try:
                # Check if user exists
                user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                if not user:
                    flash("No account found with this email. Please create an account first.", "error")
                    return render_template("auth.html", mode="login")
                
                # Generate and send OTP
                otp_code = generate_otp()
                send_otp_email(email, otp_code)
                store_otp(email, otp_code)
                
                session["otp_email"] = email
                flash(f"We've sent a 6-digit code to {email}. Please check your inbox.", "success")
                return render_template("auth.html", mode="login", otp_sent=True, email=email)
                
            except Exception as e:
                app.logger.error(f"OTP send failed: {e}")
                flash("Failed to send OTP. Please check your email configuration.", "error")
                return render_template("auth.html", mode="login")
        
        elif action == "verify_otp":
            # Step 2: Verify OTP and login
            otp_code = request.form.get("otp", "").strip()
            
            if not email:
                email = session.get("otp_email", "")
            
            if not email or not otp_code:
                flash("Please enter both email and OTP code.", "error")
                return render_template("auth.html", mode="login")
            
            if verify_otp(email, otp_code):
                user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                if user:
                    session.clear()
                    session["user_id"] = user["id"]
                    session["user_name"] = user["name"]
                    return redirect(url_for("index"))
                else:
                    flash("Account not found.", "error")
            else:
                flash("Invalid or expired OTP code. Please try again.", "error")
                return render_template("auth.html", mode="login", otp_sent=True, email=email)
    
    return render_template("auth.html", mode="login")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        action = request.form.get("action", "verify_otp")
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        
        if action == "send_otp":
            # Step 1: Send OTP to email for registration
            if not name or not email:
                flash("Please enter your name and email address.", "error")
                return render_template("auth.html", mode="register")
            
            # Check if email already exists
            existing_user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if existing_user:
                flash("An account already exists for that email. Try signing in.", "error")
                return render_template("auth.html", mode="register")
            
            try:
                # Generate and send OTP
                otp_code = generate_otp()
                send_otp_email(email, otp_code)
                store_otp(email, otp_code)
                
                session["otp_email"] = email
                session["otp_name"] = name
                flash(f"We've sent a 6-digit code to {email}. Please check your inbox.", "success")
                return render_template("auth.html", mode="register", otp_sent=True, email=email, name=name)
                
            except Exception as e:
                app.logger.error(f"OTP send failed: {e}")
                flash("Failed to send OTP. Please check your email configuration.", "error")
                return render_template("auth.html", mode="register")
        
        elif action == "verify_otp":
            # Step 2: Verify OTP and create account
            otp_code = request.form.get("otp", "").strip()
            
            if not email:
                email = session.get("otp_email", "")
            if not name:
                name = session.get("otp_name", "")
            
            if not name or not email or not otp_code:
                flash("Please enter all required information.", "error")
                return render_template("auth.html", mode="register")
            
            if verify_otp(email, otp_code):
                try:
                    db = get_db()
                    # Create account with a random password hash (not used for login)
                    cursor = db.execute(
                        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                        (name, email, generate_password_hash(uuid.uuid4().hex))
                    )
                    db.commit()
                    
                    session.clear()
                    session["user_id"] = cursor.lastrowid
                    session["user_name"] = name
                    return redirect(url_for("index"))
                except sqlite3.IntegrityError:
                    flash("An account already exists for that email. Try signing in.", "error")
            else:
                flash("Invalid or expired OTP code. Please try again.", "error")
                return render_template("auth.html", mode="register", otp_sent=True, email=email, name=name)
    
    return render_template("auth.html", mode="register")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/auth/google")
def google_login():
    if not hasattr(oauth, "google"):
        flash("Google Sign-In needs GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in your local .env file.", "error")
        return redirect(url_for("login"))
    return oauth.google.authorize_redirect(url_for("google_callback", _external=True))


@app.get("/auth/google/callback")
def google_callback():
    if request.args.get("error"):
        reason = request.args.get("error", "unknown_error")
        flash(f"Google Sign-In was cancelled or blocked ({reason}).", "error")
        return redirect(url_for("login"))
    try:
        token = oauth.google.authorize_access_token()
        profile = oauth.google.userinfo(token=token)
        email = (profile.get("email") or "").strip().lower()
        if not email or not profile.get("email_verified", True):
            raise ValueError("Google did not provide a verified email address.")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user:
            name = profile.get("name") or profile.get("given_name") or email.split("@", 1)[0]
            cursor = db.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                                (name, email, generate_password_hash(uuid.uuid4().hex)))
            db.commit()
            user = db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
        session.clear()
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        return redirect(url_for("index"))
    except OAuthError as exc:
        app.logger.warning("Google OAuth error: %s", exc.error)
        flash(f"Google rejected the sign-in request ({exc.error}). Check the callback URL and OAuth client type.", "error")
        return redirect(url_for("login"))
    except Exception:
        app.logger.exception("Google Sign-In callback failed")
        flash("Google Sign-In could not be completed. Confirm the redirect URL and OAuth credentials, then try again.", "error")
        return redirect(url_for("login"))


@app.get("/auth/<provider>")
def sso_placeholder(provider):
    if provider != "microsoft":
        return redirect(url_for("login"))
    flash("Microsoft SSO is ready in the interface. Add its OAuth client ID and secret to enable it.", "info")
    return redirect(url_for("login"))


# --- CONTRACTS MANAGEMENT APIs ---

@app.get("/api/contracts")
@login_required
def list_contracts():
    db = get_db()
    rows = db.execute(
        "SELECT id, filename, file_type, analysis_json, created_at FROM contracts WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],)
    ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        if item.get("analysis_json"):
            try:
                analysis = json.loads(item["analysis_json"])
                meta = analysis.get("metadata", {})
                item["agreement_type"] = meta.get("agreement_type", "Agreement")
                item["risk_level"] = meta.get("overall_risk_level", "Medium")
                item["parties"] = meta.get("parties", [])
                item["language"] = meta.get("original_language", "English")
            except Exception:
                item["risk_level"] = "Medium"
        else:
            item["risk_level"] = "Medium"
        result.append(item)
    return jsonify(result)


@app.get("/api/stats")
@login_required
def user_stats():
    """Aggregate statistics for user's contracts dashboard."""
    db = get_db()
    rows = db.execute(
        "SELECT analysis_json, file_type, created_at FROM contracts WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()
    total = len(rows)
    high_risk = 0
    med_risk = 0
    low_risk = 0
    languages = set()
    file_types = {}
    
    for r in rows:
        ft = (r["file_type"] or "txt").upper()
        file_types[ft] = file_types.get(ft, 0) + 1
        if r["analysis_json"]:
            try:
                a = json.loads(r["analysis_json"])
                risk = a.get("metadata", {}).get("overall_risk_level", "Medium")
                lang = a.get("metadata", {}).get("original_language", "English")
                if lang:
                    languages.add(lang)
                if risk == "High":
                    high_risk += 1
                elif risk == "Low":
                    low_risk += 1
                else:
                    med_risk += 1
            except Exception:
                med_risk += 1
        else:
            med_risk += 1
            
    return jsonify(
        total_contracts=total,
        high_risk=high_risk,
        medium_risk=med_risk,
        low_risk=low_risk,
        languages_count=len(languages) if languages else 1,
        file_types=file_types
    )


@app.post("/api/contracts/compare")
@login_required
def api_compare_contracts():
    """Side-by-side contract comparison endpoint."""
    file_a = request.files.get("contract_a")
    file_b = request.files.get("contract_b")
    id_a = request.form.get("contract_id_a")
    id_b = request.form.get("contract_id_b")
    provider = request.form.get("provider", "auto")

    text_a, name_a = "", ""
    text_b, name_b = "", ""
    db = get_db()

    # Load Contract A
    if id_a:
        row = db.execute("SELECT * FROM contracts WHERE id = ? AND user_id = ?", (id_a, session["user_id"])).fetchone()
        if row:
            text_a, name_a = row["original_text"], row["filename"]
    if not text_a and file_a and file_a.filename:
        suffix = Path(file_a.filename).suffix.lower()
        if suffix in {".pdf", ".docx", ".txt", ".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
            temp_path = UPLOAD_DIR / f"temp_comp_a_{uuid.uuid4()}{suffix}"
            file_a.save(temp_path)
            try:
                text_a = extract_text(temp_path)
                name_a = file_a.filename
            finally:
                temp_path.unlink(missing_ok=True)

    # Load Contract B
    if id_b:
        row = db.execute("SELECT * FROM contracts WHERE id = ? AND user_id = ?", (id_b, session["user_id"])).fetchone()
        if row:
            text_b, name_b = row["original_text"], row["filename"]
    if not text_b and file_b and file_b.filename:
        suffix = Path(file_b.filename).suffix.lower()
        if suffix in {".pdf", ".docx", ".txt", ".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
            temp_path = UPLOAD_DIR / f"temp_comp_b_{uuid.uuid4()}{suffix}"
            file_b.save(temp_path)
            try:
                text_b = extract_text(temp_path)
                name_b = file_b.filename
            finally:
                temp_path.unlink(missing_ok=True)

    if not text_a or not text_b:
        return jsonify(error="Please provide two valid contracts to compare."), 400

    try:
        eng_a, _ = translate_to_english(text_a, provider=provider)
        eng_b, _ = translate_to_english(text_b, provider=provider)

        rag_a = ContractRAG(text=eng_a, filename=name_a, provider=provider)
        rag_b = ContractRAG(text=eng_b, filename=name_b, provider=provider)

        comparison_results = compare_contracts(rag_a, rag_b, provider=provider)
        return jsonify(comparison_results)
    except Exception as e:
        app.logger.error(f"Contract comparison error: {e}")
        return jsonify(error=f"Comparison failed: {str(e)}"), 500


@app.get("/api/settings/diagnostics")
@login_required
def api_diagnostics():
    """Diagnostic check for connected AI models and integrations."""
    gemini_key = bool(os.getenv("GEMINI_API_KEY"))
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    ollama_ready = False
    try:
        host_port = ollama_host.split("://", 1)[-1].split("/", 1)[0]
        host, port = host_port.rsplit(":", 1)
        with socket.create_connection((host, int(port)), timeout=0.8):
            ollama_ready = True
    except (OSError, ValueError):
        ollama_ready = False
    
    return jsonify(
        gemini_configured=gemini_key,
        gemini_model=gemini_model,
        ollama_host=ollama_host,
        ollama_ready=ollama_ready,
        smtp_configured=bool(os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD")),
        google_oauth_configured=bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))
    )


@app.get("/api/providers")
@login_required
def provider_status():
    """Expose safe, non-secret provider readiness information to the upload UI."""
    ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    try:
        host_port = ollama_host.split("://", 1)[-1].split("/", 1)[0]
        host, port = host_port.rsplit(":", 1)
        with socket.create_connection((host, int(port)), timeout=0.8):
            ollama_ready = True
    except (OSError, ValueError):
        ollama_ready = False
    return jsonify(gemini_configured=bool(os.getenv("GEMINI_API_KEY")), ollama_ready=ollama_ready)


@app.get("/api/contracts/<contract_id>")
@login_required
def get_contract(contract_id):
    db = get_db()
    row = db.execute(
        "SELECT * FROM contracts WHERE id = ? AND user_id = ?",
        (contract_id, session["user_id"])
    ).fetchone()
    if not row:
        return jsonify(error="Contract not found."), 404
        
    if contract_id not in contracts:
        rag = ContractRAG(text=row["original_text"], filename=row["filename"])
        contracts[contract_id] = rag
        
    analysis = json.loads(row["analysis_json"]) if row["analysis_json"] else {}
    return jsonify(
        id=row["id"],
        filename=row["filename"],
        file_type=row["file_type"],
        created_at=row["created_at"],
        analysis=analysis,
        report=row["report_markdown"]
    )


@app.post("/api/contracts/<contract_id>/reanalyze")
@login_required
def reanalyze_contract(contract_id):
    """Refresh a saved agreement using the current extraction and audit rules."""
    db = get_db()
    row = db.execute(
        "SELECT * FROM contracts WHERE id = ? AND user_id = ?",
        (contract_id, session["user_id"])
    ).fetchone()
    if not row:
        return jsonify(error="Contract not found."), 404

    provider = (request.json or {}).get("provider", "auto")
    # Older saved multilingual uploads may contain their original language.
    # Translate and verify again before refreshing their RAG index.
    english_text, detected_language = translate_to_english(row["original_text"], provider=provider)
    rag = ContractRAG(text=english_text, filename=row["filename"])
    contracts[contract_id] = rag
    analysis = rag.run_contract_audit(provider=provider)
    previous = json.loads(row["analysis_json"]) if row["analysis_json"] else {}
    analysis["metadata"]["original_language"] = (
        detected_language if detected_language != "English" else previous.get("metadata", {}).get("original_language", "English")
    )
    report = rag.generate_executive_report(analysis, provider=provider)
    db.execute(
        "UPDATE contracts SET original_text = ?, analysis_json = ?, report_markdown = ? WHERE id = ? AND user_id = ?",
        (english_text, json.dumps(analysis), report, contract_id, session["user_id"])
    )
    db.commit()
    return jsonify(id=contract_id, filename=row["filename"], analysis=analysis, report=report)


@app.post("/api/contracts/<contract_id>/translate-report")
@login_required
def translate_report(contract_id):
    """Translate the completed plain-language report without changing its analysis."""
    target_language = (request.json or {}).get("language", "").strip()
    provider = (request.json or {}).get("provider", "gemini")
    if not target_language or len(target_language) > 60:
        return jsonify(error="Enter a valid language name, for example Tamil, Hindi, French, or Arabic."), 400
    db = get_db()
    row = db.execute(
        "SELECT report_markdown FROM contracts WHERE id = ? AND user_id = ?",
        (contract_id, session["user_id"])
    ).fetchone()
    if not row or not row["report_markdown"]:
        return jsonify(error="The report is not available. Analyze the contract first."), 404
    system = (
        f"Translate this contract report into {target_language}. Preserve every fact, number, date, amount, clause reference, "
        "Markdown heading, bullet, and bold marker. Do not summarize, omit information, or add commentary. "
        "Return only the translated Markdown report."
    )
    try:
        translated, used_provider = _llm_call(system, row["report_markdown"], provider)
    except Exception as exc:
        app.logger.info(f"LLM translation attempt notice: {exc}")
        translated, used_provider = None, None

    # Try auto LLM fallback once if gemini was explicitly chosen
    if not translated and provider == "gemini":
        try:
            translated, used_provider = _llm_call(system, row["report_markdown"], "auto")
        except Exception:
            translated, used_provider = None, None

    # Robust multi-engine fallback if LLM is unavailable or rate-limited
    if not translated:
        try:
            from offline_translator import translate_markdown_report
            translated = translate_markdown_report(row["report_markdown"], target_language)
            if translated:
                used_provider = "translation_engine"
        except Exception as err:
            app.logger.warning(f"Fallback translation engine error: {err}")

    if not translated:
        return jsonify(error="Report translation is temporarily unavailable. Please try again in a moment."), 503
    return jsonify(report=translated, language=target_language, provider=used_provider or provider)


@app.patch("/api/contracts/<contract_id>/language")
@login_required
def set_contract_language(contract_id):
    """Store the active UI language for a contract session.

    Called by the frontend after a successful report translation so that
    subsequent Q&A answers and TTS audio are produced in the same language.
    Send {"name": "Marathi", "code": "mr"} to enable, or {} / {"code": "en"}
    to reset back to English.
    """
    db = get_db()
    row = db.execute(
        "SELECT id FROM contracts WHERE id = ? AND user_id = ?",
        (contract_id, session["user_id"])
    ).fetchone()
    if not row:
        return jsonify(error="Contract not found."), 404

    payload = request.json or {}
    lang_name = payload.get("name", "").strip()
    lang_code = payload.get("code", "").strip()

    # Auto-resolve gTTS code from name when the frontend doesn't send one
    if not lang_code and lang_name:
        lang_code = LANGUAGE_CODE_MAP.get(lang_name.lower(), "")

    lang_code = lang_code or "en"

    if lang_code == "en" or not lang_name:
        contract_ui_language.pop(contract_id, None)
        return jsonify(success=True, active_language=None)

    contract_ui_language[contract_id] = {"name": lang_name, "code": lang_code}
    return jsonify(success=True, active_language={"name": lang_name, "code": lang_code})


@app.delete("/api/contracts/<contract_id>")
@login_required
def delete_contract(contract_id):
    db = get_db()
    db.execute("DELETE FROM contracts WHERE id = ? AND user_id = ?", (contract_id, session["user_id"]))
    db.commit()
    contracts.pop(contract_id, None)
    contract_ui_language.pop(contract_id, None)
    return jsonify(success=True)


@app.post("/api/contracts")
@login_required
def upload_contract():
    file = request.files.get("contract")
    if not file or not file.filename:
        return jsonify(error="Choose a PDF, DOCX, TXT, or Image contract first."), 400

    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt", ".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
        return jsonify(error="Supported formats are PDF, DOCX, TXT, JPG, and PNG."), 400

    contract_id = str(uuid.uuid4())
    saved_path = UPLOAD_DIR / f"{contract_id}{suffix}"
    file.save(saved_path)
    try:
        text = extract_text(saved_path)
        if len(text.strip()) < 100:
            raise ValueError("The document has too little readable text. Try a clearer image, text-based PDF, or TXT/DOCX file.")
        
        provider = request.form.get("provider", "auto")
        english_text, detected_lang = translate_to_english(text, provider=provider)
        
        rag = ContractRAG(text=english_text, filename=file.filename)
        contracts[contract_id] = rag
        
        # Run deep structured analysis & audit
        analysis_results = rag.run_contract_audit(provider=provider)
        analysis_results["metadata"]["original_language"] = detected_lang
        report_markdown = rag.generate_executive_report(analysis_results, provider=provider)
        
        # Save to database
        db = get_db()
        db.execute(
            "INSERT INTO contracts (id, user_id, filename, file_type, original_text, analysis_json, report_markdown) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (contract_id, session["user_id"], file.filename, suffix[1:], english_text, json.dumps(analysis_results), report_markdown)
        )
        db.commit()
        
        # Clear physical file to protect privacy
        saved_path.unlink(missing_ok=True)
        
        return jsonify(
            id=contract_id,
            filename=file.filename,
            chunks=len(rag.chunks),
            analysis=analysis_results,
            report=report_markdown
        )
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        message = str(exc)
        status = 429 if "rate limit" in message.lower() or "quota" in message.lower() else 400
        return jsonify(error=message), status


@app.post("/api/contracts/<contract_id>/ask")
@login_required
def ask_contract(contract_id):
    rag = contracts.get(contract_id)
    if not rag:
        db = get_db()
        row = db.execute(
            "SELECT * FROM contracts WHERE id = ? AND user_id = ?",
            (contract_id, session["user_id"])
        ).fetchone()
        if row:
            rag = ContractRAG(text=row["original_text"], filename=row["filename"])
            contracts[contract_id] = rag
        else:
            return jsonify(error="That contract session has expired or does not exist. Upload it again."), 404

    question = (request.json or {}).get("question", "").strip()
    if not question:
        return jsonify(error="Ask a question about the contract."), 400
    provider = (request.json or {}).get("provider", "auto")

    # The frontend sends the active display language so answers come back in
    # that language in a single LLM call — no separate translation round-trip.
    # Falls back to server-side tracked language if the client doesn't send it.
    response_language = (request.json or {}).get("response_language", "").strip()
    if not response_language:
        ui_lang = contract_ui_language.get(contract_id)
        if ui_lang and ui_lang.get("code", "en") != "en":
            response_language = ui_lang.get("name", "")

    result = rag.answer(question, provider, response_language=response_language)

    return jsonify(result)


# --- TEXT-TO-SPEECH APIs ---

def clean_text_for_tts(text: str) -> str:
    """Clean markdown and special characters for better TTS pronunciation."""
    # Remove markdown headers
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Remove markdown bold/italic
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # Remove markdown links but keep text
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # Remove emojis and special symbols
    text = re.sub(r'[🔴🟡🟢📋📝💼💰⏰🚪⚖️🔒🎯⚠️🏛️🚨✅📊🎉✓❌⭐🔧]', '', text)
    # Remove clause citations like [Clause 1]
    text = re.sub(r'\[Clause \d+\]', '', text)
    # Clean up extra spaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


@app.post("/api/tts/generate")
@login_required
def generate_tts():
    """Generate TTS audio from text."""
    data = request.json or {}
    text = data.get("text", "").strip()
    language = data.get("language", "en").strip()
    section = data.get("section", "summary").strip()
    
    if not text:
        return jsonify(error="No text provided for TTS generation."), 400
    
    # Limit text length (gTTS has limits, and we want reasonable audio length)
    max_chars = 5000
    if len(text) > max_chars:
        text = text[:max_chars] + "... The full text exceeds the audio length limit."
    
    # Clean text for better pronunciation
    clean_text = clean_text_for_tts(text)
    
    if not clean_text:
        return jsonify(error="No readable text after cleaning."), 400
    
    try:
        # Generate unique filename based on content hash
        import hashlib
        text_hash = hashlib.md5(clean_text.encode()).hexdigest()
        audio_filename = f"tts_{section}_{text_hash[:12]}.mp3"
        audio_path = TTS_CACHE_DIR / audio_filename
        
        # Check if already cached
        if not audio_path.exists():
            # Generate TTS
            tts = gTTS(text=clean_text, lang=language, slow=False)
            tts.save(str(audio_path))
        
        return jsonify(
            success=True,
            audio_url=f"/api/tts/audio/{audio_filename}",
            duration_estimate=len(clean_text) // 15  # Rough estimate: 15 chars per second
        )
        
    except Exception as e:
        app.logger.error(f"TTS generation failed: {e}")
        return jsonify(error=f"TTS generation failed: {str(e)}"), 500


@app.get("/api/tts/audio/<filename>")
@login_required  
def serve_tts_audio(filename):
    """Serve generated TTS audio file."""
    # Security: Only allow alphanumeric, underscore, dash, and .mp3
    if not re.match(r'^tts_[\w\-]+\.mp3$', filename):
        return jsonify(error="Invalid filename."), 400
    
    audio_path = TTS_CACHE_DIR / filename
    if not audio_path.exists():
        return jsonify(error="Audio file not found."), 404
    
    return send_file(audio_path, mimetype='audio/mpeg')


@app.post("/api/contracts/<contract_id>/tts/summary")
@login_required
def generate_summary_tts(contract_id):
    """Generate TTS for executive summary.

    Accepts an optional JSON body:
      { "lang": "mr", "report": "<translated markdown>" }
    If `report` is provided the caller's translated text is used instead of the
    stored English report_markdown, so the audio matches what is displayed.
    `lang` must be a gTTS-compatible BCP-47 language code (default: 'en').
    """
    body = request.json or {}
    lang = body.get("lang", "en").strip() or "en"

    # Use caller-supplied translated report when available; fall back to DB copy
    report = body.get("report", "").strip()
    if not report:
        db = get_db()
        row = db.execute(
            "SELECT report_markdown FROM contracts WHERE id = ? AND user_id = ?",
            (contract_id, session["user_id"])
        ).fetchone()
        if not row or not row["report_markdown"]:
            return jsonify(error="Executive summary not available."), 404
        report = row["report_markdown"]

    # Extract the first few sections to keep audio to a reasonable length
    sections_to_read = []
    lines = report.split('\n')
    current_section = []
    section_count = 0
    max_sections = 5

    for line in lines:
        if line.startswith('## ') or line.startswith('# '):
            if current_section and section_count < max_sections:
                sections_to_read.extend(current_section)
                section_count += 1
            current_section = [line]
            if section_count >= max_sections:
                break
        else:
            current_section.append(line)

    if current_section and section_count < max_sections:
        sections_to_read.extend(current_section)

    summary_text = '\n'.join(sections_to_read)
    clean_text = clean_text_for_tts(summary_text)

    if not clean_text:
        return jsonify(error="No readable content in summary."), 400

    try:
        import hashlib
        # Include lang in hash so different-language versions are cached separately
        text_hash = hashlib.md5(f"{lang}:{clean_text}".encode()).hexdigest()
        audio_filename = f"tts_summary_{contract_id}_{text_hash[:12]}.mp3"
        audio_path = TTS_CACHE_DIR / audio_filename

        if not audio_path.exists():
            try:
                tts = gTTS(text=clean_text, lang=lang, slow=False)
            except ValueError:
                # gTTS doesn't support every language code; fall back to English
                tts = gTTS(text=clean_text, lang='en', slow=False)
            tts.save(str(audio_path))

        return jsonify(
            success=True,
            audio_url=f"/api/tts/audio/{audio_filename}",
            duration_estimate=len(clean_text) // 15
        )

    except Exception as e:
        app.logger.error(f"Summary TTS generation failed: {e}")
        return jsonify(error=f"TTS generation failed: {str(e)}"), 500


@app.delete("/api/tts/cache")
@login_required
def clear_tts_cache():
    """Clear TTS cache (admin/user cleanup)."""
    try:
        import shutil
        for file in TTS_CACHE_DIR.glob("tts_*.mp3"):
            file.unlink()
        return jsonify(success=True, message="TTS cache cleared.")
    except Exception as e:
        return jsonify(error=f"Failed to clear cache: {str(e)}"), 500


@app.errorhandler(413)
def file_too_large(_):
    return jsonify(error="File is too large. The limit is 16 MB."), 413


if __name__ == "__main__":
    init_db()
    # Use a self-signed certificate so the app is served over HTTPS.
    # HTTPS is required for the Web Speech API (microphone/voice commands) to
    # work on LAN connections (non-localhost IPs).
    # cert.pem and key.pem are generated once by the cryptography package.
    # On first visit the browser shows a cert warning — click Advanced → Proceed.
    _cert = BASE_DIR / "cert.pem"
    _key  = BASE_DIR / "key.pem"
    _ssl  = (str(_cert), str(_key)) if _cert.exists() and _key.exists() else "adhoc"
    app.run(debug=True, host="0.0.0.0", port=5000, ssl_context=_ssl)
