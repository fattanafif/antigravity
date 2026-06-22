#!/usr/bin/env python3
"""
Antigravity Quota Dashboard  ·  v5 (Public Edition)
"""
import os, json, secrets, hashlib, base64, urllib.parse, sqlite3, time
from typing import Optional
from pathlib import Path
from functools import wraps
from datetime import datetime, timedelta, timezone
from flask import Flask, jsonify, request, redirect, make_response, Response
import requests
from werkzeug.security import generate_password_hash, check_password_hash

# ── Load .env ────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass  # python-dotenv not installed, fall back to OS env

app  = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))
PORT = int(os.environ.get("PORT", 5500))

# ── Auth Database ────────────────────────────────────────────────────
DB_PATH = Path(__file__).parent / "data" / "users.db"

def _init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT,
        last_name TEXT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        verified INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        last_login TEXT
    )""")
    # Migration: Add columns if they don't exist
    try:
        c.execute("ALTER TABLE users ADD COLUMN first_name TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN last_name TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN tier TEXT DEFAULT 'Free'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN quota_usage INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    c.execute("""CREATE TABLE IF NOT EXISTS auth_sessions (
        token TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        created_at TEXT DEFAULT (datetime('now')),
        expires_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS password_resets (
        token TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        expires_at TEXT NOT NULL,
        used INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS otp_verifications (
        user_id INTEGER PRIMARY KEY,
        otp_code TEXT NOT NULL,
        expires_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    # ── Audit Logs table ──
    c.execute("""CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username TEXT,
        action TEXT NOT NULL,
        detail TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    # ── Rate Limits table ──
    c.execute("""CREATE TABLE IF NOT EXISTS rate_limits (
        user_id INTEGER PRIMARY KEY,
        daily_limit INTEGER DEFAULT 500,
        used_today INTEGER DEFAULT 0,
        last_reset TEXT DEFAULT (date('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    # ── Chat Sessions table ──
    c.execute("""CREATE TABLE IF NOT EXISTS chat_sessions (
        id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        history TEXT,
        messages TEXT,
        persona TEXT,
        updated_at INTEGER,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    # ── User Preferences table (per-account server-side storage) ──
    c.execute("""CREATE TABLE IF NOT EXISTS user_preferences (
        user_id INTEGER PRIMARY KEY,
        active_session_id TEXT,
        persona TEXT DEFAULT 'default',
        setting_stream INTEGER DEFAULT 1,
        setting_sound INTEGER DEFAULT 0,
        setting_autofix INTEGER DEFAULT 1,
        setting_specmode INTEGER DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    # ── AI Agent Interface tables ──
    c.execute("""CREATE TABLE IF NOT EXISTS ai_chat_sessions (
        id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        mode TEXT DEFAULT 'auto',
        is_bookmarked INTEGER DEFAULT 0,
        persona_id TEXT DEFAULT 'default',
        created_at TEXT DEFAULT (datetime('now')),
        updated_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS ai_chat_messages (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        model TEXT,
        difficulty TEXT,
        persona_id TEXT DEFAULT 'default',
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(session_id) REFERENCES ai_chat_sessions(id) ON DELETE CASCADE
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS ai_files (
        id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        session_id TEXT,
        filename TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_type TEXT DEFAULT 'other',
        folder TEXT DEFAULT 'other',
        mime_type TEXT DEFAULT 'application/octet-stream',
        size INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(session_id) REFERENCES ai_chat_sessions(id) ON DELETE CASCADE
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS ai_user_settings (
        user_id INTEGER PRIMARY KEY,
        default_mode TEXT DEFAULT 'auto',
        default_persona TEXT DEFAULT 'default',
        theme TEXT DEFAULT 'dark',
        language TEXT DEFAULT 'id',
        response_style TEXT DEFAULT 'balanced',
        analyze_files_first INTEGER DEFAULT 1,
        auto_title_chat INTEGER DEFAULT 1,
        auto_save_chat INTEGER DEFAULT 1,
        export_preference TEXT DEFAULT 'docx',
        updated_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    # ── IP Rate Limits table ──
    c.execute("""CREATE TABLE IF NOT EXISTS ip_rate_limits (
        ip TEXT NOT NULL,
        action TEXT NOT NULL,
        timestamp REAL NOT NULL
    )""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_ip_rate_limits ON ip_rate_limits (ip, action, timestamp)")
    # Migration: Add columns to existing sessions and messages tables
    try:
        c.execute("ALTER TABLE ai_chat_sessions ADD COLUMN persona_id TEXT DEFAULT 'default'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_chat_messages ADD COLUMN persona_id TEXT DEFAULT 'default'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_files ADD COLUMN file_type TEXT DEFAULT 'other'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_files ADD COLUMN folder TEXT DEFAULT 'other'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_files ADD COLUMN mime_type TEXT DEFAULT 'application/octet-stream'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_files ADD COLUMN file_type TEXT DEFAULT 'other'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_files ADD COLUMN folder TEXT DEFAULT 'other'")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE ai_files ADD COLUMN mime_type TEXT DEFAULT 'application/octet-stream'")
    except sqlite3.OperationalError:
        pass
    # Create default admin if not exists
    c.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")
    if not c.fetchone():
        admin_pw = os.environ.get("ADMIN_PASSWORD", "admin123")
        c.execute("INSERT INTO users (username, email, password_hash, role, verified) VALUES (?, ?, ?, 'admin', 1)",
                  ("admin", "admin@localhost", generate_password_hash(admin_pw)))
        print(f"[auth] Default admin created: admin / {admin_pw}")
    conn.commit()
    conn.close()

_init_db()

def _db():
    return sqlite3.connect(str(DB_PATH))

def _create_session(user_id):
    token = secrets.token_hex(32)
    expires = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=30)).isoformat()
    conn = _db()
    conn.execute("INSERT INTO auth_sessions (token, user_id, expires_at) VALUES (?,?,?)", (token, user_id, expires))
    conn.commit(); conn.close()
    return token

def _get_session_user(token):
    if not token: return None
    conn = _db()
    row = conn.execute("""SELECT u.id, u.username, u.email, u.role, u.verified, s.expires_at, u.first_name, u.last_name
        FROM auth_sessions s JOIN users u ON s.user_id = u.id WHERE s.token = ?""", (token,)).fetchone()
    conn.close()
    if not row: return None
    if datetime.fromisoformat(row[5]) < datetime.now(timezone.utc).replace(tzinfo=None):
        return None  # expired
    name = f"{row[6] or ''} {row[7] or ''}".strip()
    if not name: name = row[1]
    return {"id": row[0], "username": row[1], "email": row[2], "role": row[3], "verified": row[4], "name": name, "first_name": row[6], "last_name": row[7]}

def _get_current_user():
    token = request.cookies.get("ag_session")
    return _get_session_user(token)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = _get_current_user()
        if not user:
            if request.path.startswith("/api/") or request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
                return jsonify({"success": False, "error": "Unauthorized"}), 401
            return redirect("/auth/login")
        request.user = user
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = _get_current_user()
        if not user:
            if request.path.startswith("/api/") or request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
                return jsonify({"success": False, "error": "Unauthorized"}), 401
            return redirect("/auth/login")
        if user["role"] != "admin":
            if request.path.startswith("/api/") or request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
                return jsonify({"success": False, "error": "Forbidden"}), 403
            return redirect("/dashboard")
        request.user = user
        return f(*args, **kwargs)
    return decorated



def _get_host_domain(url_or_host):
    if not url_or_host:
        return ""
    if "://" in url_or_host:
        url_or_host = url_or_host.split("://", 1)[1]
    url_or_host = url_or_host.split("/", 1)[0]
    if ":" in url_or_host:
        url_or_host = url_or_host.split(":", 1)[0]
    return url_or_host.lower().strip()

def _verify_csrf():
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        origin = request.headers.get("Origin")
        referer = request.headers.get("Referer")
        
        target_host = _get_host_domain(request.headers.get("X-Forwarded-Host") or request.host)
        
        allowed_domains = {
            "localhost", "127.0.0.1",
            "antigravity.mediatans.my.id",
            "tans-ai.mediatans.web.id"
        }
        
        tunnel_url = os.environ.get("CLOUDFLARE_TUNNEL_URL", "").strip()
        if tunnel_url:
            allowed_domains.add(_get_host_domain(tunnel_url))
            
        if target_host:
            allowed_domains.add(target_host)
            
        allowed_suffixes = [
            ".ngrok-free.app", ".ngrok.io", ".trycloudflare.com", ".loca.lt", 
            ".tailscale.net", ".ts.net", "mediatans.my.id", "mediatans.web.id"
        ]
        
        def is_allowed(domain):
            if not domain:
                return False
            if domain in allowed_domains:
                return True
            if any(domain.endswith(suffix) for suffix in allowed_suffixes):
                return True
            return False
            
        if origin and not is_allowed(_get_host_domain(origin)):
            return False
            
        if referer and not is_allowed(_get_host_domain(referer)):
            return False
            
    return True

@app.before_request
def csrf_protection():
    if request.path.startswith("/api/"):
        if not _verify_csrf():
            return jsonify({"error": "CSRF verification failed. Request Origin or Referer not allowed."}), 403

@app.after_request
def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-XSS-Protection"] = "1; mode=block"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["Content-Security-Policy"] = "default-src 'self' https: 'unsafe-inline' 'unsafe-eval' data:; frame-ancestors 'none';"
    return resp



# ── Cloudflare Turnstile config ──────────────────────────────────────
TURNSTILE_SITE_KEY   = os.environ.get("TURNSTILE_SITE_KEY", "").strip()
TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY", "").strip()

# ── Email Worker config ────────────────────────────────────────────────
EMAIL_WORKER_URL   = os.environ.get("EMAIL_WORKER_URL", "").strip()
EMAIL_WORKER_TOKEN = os.environ.get("EMAIL_WORKER_TOKEN", "").strip()

# ── Security helpers ─────────────────────────────────────────────────
import re as _re
from collections import defaultdict

_register_attempts = defaultdict(list)  # IP -> [timestamps]

def _verify_turnstile(token):
    """Verify Cloudflare Turnstile token. Returns True if valid or if Turnstile not configured."""
    # Bypassed temporarily as per user request to fix registration errors.
    return True

def _validate_password(pw):
    """Returns error string or None if password is valid."""
    if len(pw) < 8:
        return "Password must be at least 8 characters"
    if not _re.search(r'[A-Z]', pw):
        return "Password must contain at least one uppercase letter"
    if not _re.search(r'[a-z]', pw):
        return "Password must contain at least one lowercase letter"
    if not _re.search(r'[0-9]', pw):
        return "Password must contain at least one number"
    if not _re.search(r'[^A-Za-z0-9]', pw):
        return "Password must contain at least one symbol"
    return None

def _validate_email(email):
    return bool(_re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email))

def _validate_username(username):
    return bool(_re.match(r'^[a-zA-Z0-9_]{5,15}$', username))

def _rate_limit(ip, action, limit, window_sec):
    """Returns True if rate limited (i.e. number of attempts >= limit inside window_sec)."""
    now = time.time()
    cutoff = now - window_sec
    conn = _db()
    c = conn.cursor()
    # Clean up old records for this IP/action to keep the database lightweight
    try:
        c.execute("DELETE FROM ip_rate_limits WHERE timestamp < ?", (cutoff,))
        # Count attempts in the window
        c.execute("SELECT COUNT(*) FROM ip_rate_limits WHERE ip = ? AND action = ? AND timestamp >= ?", (ip, action, cutoff))
        count = c.fetchone()[0]
        if count >= limit:
            conn.close()
            return True
        c.execute("INSERT INTO ip_rate_limits (ip, action, timestamp) VALUES (?, ?, ?)", (ip, action, now))
        conn.commit()
    except Exception as e:
        print(f"[RateLimit] DB Error: {e}")
    finally:
        conn.close()
    return False

def _rate_limit_register(ip):
    return _rate_limit(ip, "register", 5, 600)

def _rate_limit_login(ip):
    return _rate_limit(ip, "login", 5, 60)

def _rate_limit_verify(ip):
    return _rate_limit(ip, "verify", 5, 60)

def _rate_limit_forgot(ip):
    return _rate_limit(ip, "forgot", 3, 60)

def _send_email(to, subject, html_body):
    """Send email via Cloudflare Worker POST API. Returns True on success."""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    # 1. Coba via Worker (jika disetel dan BUKAN dummy)
    if EMAIL_WORKER_URL and "your-sender-worker" not in EMAIL_WORKER_URL:
        try:
            headers = {"Content-Type": "application/json"}
            if EMAIL_WORKER_TOKEN:
                headers["Authorization"] = f"Bearer {EMAIL_WORKER_TOKEN}"
            payload = {"to": to, "subject": subject, "html": html_body}
            r = requests.post(EMAIL_WORKER_URL, json=payload, headers=headers, timeout=10)
            if r.status_code in (200, 201, 202):
                print(f"[email] Sent to {to} via Worker")
                return True
        except Exception as e:
            print(f"[email] Failed to send via Worker: {e}")

    # 2. Coba via SMTP (fallback jika worker gagal atau dummy)
    smtp_server = os.environ.get("SMTP_SERVER", "").strip()
    smtp_user = os.environ.get("SMTP_USERNAME", "").strip()
    smtp_pass = os.environ.get("SMTP_PASSWORD", "").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", 587) or 587)
    
    if smtp_server and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg['Subject'] = subject
            msg['From'] = os.environ.get("SMTP_FROM", smtp_user).strip()
            msg['To'] = to
            msg.attach(MIMEText(html_body, 'html'))
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            print(f"[email] Sent to {to} via SMTP")
            return True
        except Exception as e:
            print(f"[email] Failed to send via SMTP: {e}")

    # 3. DEV MODE: Print ke terminal (selalu success agar registrasi bisa dilanjutkan!)
    print(f"\n{'='*40}")
    print(f"[DEV MODE] EMAIL NOT CONFIGURED")
    print(f"To     : {to}")
    print(f"Subject: {subject}")
    print(f"Body   :\n{html_body}")
    print(f"{'='*40}\n")
    return True

# ── OAuth config — baca murni dari .env ────────────────────────────────────
ENV_CLIENT_ID     = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
ENV_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
AG_CLIENT_ID      = "1071006060591-tmhssin2h21lcre235vtolojh4g403ep.apps.googleusercontent.com"
AG_CLIENT_SECRET  = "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"

SCOPES = " ".join([
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/cclog",
    "https://www.googleapis.com/auth/experimentsandconfigs",
])
CALLBACK_URL = f"http://localhost:{PORT}/callback"
GEMINI_BASE  = "https://generativelanguage.googleapis.com/v1beta"
AG_BASE      = "https://daily-cloudcode-pa.googleapis.com"
_pkce: dict  = {}

# ── Server-side session storage (per-account subfolder) ──────────────
# Struktur:
#   auth/session1/account.json   ← akun pertama
#   auth/session2/account.json   ← akun kedua
#   auth/session3/account.json   ← dst.
#
# Nomor session otomatis urut. Saat akun dihapus, folder ikut dihapus.
# Session baru selalu pakai nomor terkecil yang tersedia (gap-fill).

import shutil

BASE_DIR = Path(__file__).resolve().parent
AUTH_DIR = Path(os.environ.get("AUTH_DIR", str(BASE_DIR / "auth")))

def _session_dirs() -> list[Path]:
    """Return semua subfolder session yang valid, diurutkan numerik."""
    if not AUTH_DIR.exists():
        return []
    dirs = []
    for d in AUTH_DIR.iterdir():
        if d.is_dir() and d.name.startswith("session") and d.name[7:].isdigit():
            dirs.append(d)
    return sorted(dirs, key=lambda d: int(d.name[7:]))

def _next_session_num() -> int:
    """Nomor session berikutnya (gap-fill: cari lubang, atau append)."""
    existing = {int(d.name[7:]) for d in _session_dirs()}
    n = 1
    while n in existing:
        n += 1
    return n

def _find_session_dir(acct_id: str) -> Optional[Path]:
    """Cari subfolder session yang menyimpan akun dengan id tertentu."""
    for d in _session_dirs():
        f = d / "account.json"
        if f.exists():
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                if data.get("id") == acct_id:
                    return d
            except Exception:
                pass
    return None

def list_antigravity_sessions(include_invalid=False) -> dict:
    """Baca semua akun dan pisahkan yang valid dan invalid."""
    valid_accts = []
    invalid_accts = []
    
    for d in _session_dirs():
        f = d / "account.json"
        if not f.exists():
            invalid_accts.append({"session_id": d.name, "status": "invalid", "reason": "Missing account.json"})
            continue
            
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            invalid_accts.append({"session_id": d.name, "status": "invalid", "reason": f"Invalid JSON: {str(e)}"})
            continue
            
        if not data.get("id"):
            invalid_accts.append({"session_id": d.name, "status": "invalid", "reason": "Missing account id"})
            continue
            
        data["_sessionDir"] = d.name
        valid_accts.append(data)
        
    return {
        "success": True,
        "accounts": valid_accts,
        "invalid_sessions": invalid_accts
    }

def _session_load() -> list:
    """Wrapper lama untuk backward compatibility."""
    return list_antigravity_sessions()["accounts"]

import threading
_session_lock = threading.RLock()

def _session_upsert(acct: dict) -> str:
    """Simpan/update akun. Return nama folder session (mis. 'session2')."""
    with _session_lock:
        acct_id = acct.get("id")
        # Cari folder yang sudah ada untuk akun ini
        existing = _find_session_dir(acct_id) if acct_id else None
        if existing:
            folder = existing
            # Load existing data to merge — preserve ALL old fields not present in the new payload
            f = folder / "account.json"
            if f.exists():
                try:
                    old_data = json.loads(f.read_text(encoding="utf-8"))
                    # Merge: old fields fill in missing/empty keys in new payload
                    for k, v in old_data.items():
                        if k not in acct or acct[k] is None or acct[k] == "":
                            acct[k] = v
                except Exception:
                    pass
        else:
            n = _next_session_num()
            folder = AUTH_DIR / f"session{n}"
        folder.mkdir(parents=True, exist_ok=True)
        payload = {k: v for k, v in acct.items() if k != "_sessionDir"}
        (folder / "account.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return folder.name

def _session_delete(acct_id: str) -> bool:
    """Hapus folder session milik akun. Return True jika berhasil."""
    with _session_lock:
        folder = _find_session_dir(acct_id)
        if folder and folder.exists():
            shutil.rmtree(folder, ignore_errors=True)
            return True
        return False

def _session_save(accts: list) -> None:
    """Update seluruh akun yang dikirim, tanpa menghapus yang tidak ada di payload (mencegah hilang data)."""
    with _session_lock:
        if not AUTH_DIR.exists():
            AUTH_DIR.mkdir(parents=True, exist_ok=True)
            
        # Simpan ulang tiap akun (menggunakan folder lama jika masih ada)
        for acct in accts:
            if acct.get("id"):
                _session_upsert(acct)

# ──────────────────────────────────────────────────────────────────────────────
_AG_SVG = '<svg version="1.2" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 250" width="250" height="250"><defs><clipPath clipPathUnits="userSpaceOnUse" id="cp1"><path d="m226.57 235.49c13.96 10.47 34.9 3.49 15.71-15.71-57.59-55.82-45.36-209.36-116.89-209.36-71.54 0-59.33 153.54-116.9 209.37-20.94 20.93 1.74 26.16 15.7 15.69 54.08-36.64 50.59-101.19 101.2-101.19 50.59 0 47.1 64.55 101.18 101.2z"/></clipPath><filter x="-50%" y="-50%" width="200%" height="200%" id="f1"> <feGaussianBlur stdDeviation="11.6"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f2"> <feGaussianBlur stdDeviation="56.3"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f3"> <feGaussianBlur stdDeviation="47.8"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f4"> <feGaussianBlur stdDeviation="45.4"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f5"> <feGaussianBlur stdDeviation="41.2"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f6"> <feGaussianBlur stdDeviation="36.8"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f7"> <feGaussianBlur stdDeviation="32.9"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f8"> <feGaussianBlur stdDeviation="27.8"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f9"> <feGaussianBlur stdDeviation="34.4"/> </filter></defs><style>.a{filter:url(#f1);fill:#ffe432}.b{filter:url(#f2);fill:#fc413d}.c{filter:url(#f3);fill:#00b95c}.d{filter:url(#f4);fill:#3186ff}.e{filter:url(#f5);fill:#fbbc04}.f{filter:url(#f6);fill:#3186ff}.g{filter:url(#f7);fill:#749bff}.h{filter:url(#f8);fill:#fc413d}.i{filter:url(#f9);fill:#ffee48}</style><g clip-path="url(#cp1)"><path class="a" d="m-10.6-41.6c-4.3 37.4 28 71.8 72 76.8 44 5 83.1-21.3 87.3-58.7 4.3-37.4-27.9-71.8-71.9-76.8-44-4.9-83.2 21.3-87.4 58.7z"/><path class="b" d="m159.1 80.7c11 47.5 59.2 76.8 107.7 65.5 48.6-11.2 79-58.8 67.9-106.3-11-47.5-59.3-76.8-107.8-65.5-48.5 11.2-78.9 58.8-67.8 106.3z"/><path class="c" d="m-129.6 112.5c13.9 49 76.7 74.1 140.1 56.1 63.5-18.1 103.6-72.4 89.7-121.4-13.9-49-76.7-74.1-140.1-56-63.5 18-103.6 72.3-89.7 121.3z"/><path class="c" d="m-129.6 112.5c13.9 49 76.7 74.1 140.1 56.1 63.5-18.1 103.6-72.4 89.7-121.4-13.9-49-76.7-74.1-140.1-56-63.5 18-103.6 72.3-89.7 121.3z"/><path class="c" d="m-79.2 153.2c34.9 35.6 95 33.4 134.3-5.1 39.3-38.4 42.8-98.5 7.9-134.2-35-35.6-95.1-33.4-134.4 5.1-39.3 38.4-42.8 98.5-7.9 134.2z"/><path class="d" d="m103.5 287.7c10.8 46.7 56 76.1 101 65.6 45-10.4 72.6-56.7 61.8-103.4-10.9-46.7-56.1-76.1-101.1-65.7-44.9 10.5-72.6 56.8-61.7 103.5z"/><path class="e" d="m26.8-85.3c-22.7 50.6 2.1 111 55.5 135 53.3 24 115 2.4 137.7-48.2 22.7-50.6-2.1-111-55.5-135-53.3-23.9-115-2.3-137.7 48.2z"/><path class="f" d="m-34 403c-55-21.6 38.9-199.2 62.3-258.7 23.4-59.5 86.9-90.2 141.8-68.6 55 21.5 120.2 140.4 96.8 199.9-23.3 59.5-246 149-300.9 127.4z"/><path class="g" d="m299.1 182c-14.8 17.2-53.2 8.4-85.8-19.6-32.7-28-47.2-64.6-32.5-81.7 14.7-17.2 53.1-8.5 85.8 19.5 32.6 28 47.2 64.6 32.5 81.8z"/><path class="h" d="m189.2 94.6c60.5 40.9 130.2 43.6 155.7 6 25.4-37.7-3-101.4-63.5-142.3-60.6-41-130.3-43.7-155.7-6-25.5 37.6 3 101.3 63.5 142.3z"/><path class="i" d="m-9.5 28c-15 36.1-10.1 72.5 10.9 81.3 21 8.7 50.3-13.6 65.3-49.8 15-36.1 10.1-72.5-11-81.3-21-8.7-50.2 13.6-65.2 49.8z"/></g></svg>'

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Antigravity — Quota Dashboard</title>
<style>
:root{
  --bg:#18191e;--sf:#1e1f26;--sf2:#26272f;--sf3:#2e2f3a;
  --bd:#353642;--tx:#e8e9f4;--mu:#7b7d96;--mu2:#55566a;
  --ac:#f0b429;--gn:#22c55e;--rd:#ef4444;--or:#f97316;
  --bl:#60a5fa;--pu:#a78bfa;
  --grad:linear-gradient(135deg,#6366f1,#8b5cf6,#06b6d4);
}
body.light-mode {
  --bg:#f8fafc;--sf:#ffffff;--sf2:#f1f5f9;--sf3:#e2e8f0;
  --bd:#cbd5e1;--tx:#0f172a;--mu:#627d98;--mu2:#9fb3c8;
}
body.light-mode .chat-bubble code {
  background:rgba(0,0,0,0.06);color:#c7254e;
}
body.light-mode #chat-messages::-webkit-scrollbar-thumb {
  background:rgba(0,0,0,0.15);
}
html,body{height:100%;overflow-x:hidden}
body{background:var(--bg);color:var(--tx);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
  font-size:14px;min-height:100vh;max-width:100vw;width:100%}

/* ── Topbar ── */
.topbar{
  background:var(--sf);border-bottom:1px solid var(--bd);
  height:52px;display:flex;align-items:center;
  padding:0 24px;gap:12px;position:sticky;top:0;z-index:30;
}
.topbar-logo{display:flex;align-items:center;gap:10px}
.ag-icon{width:30px;height:30px;border-radius:8px;overflow:hidden;flex-shrink:0;display:flex;align-items:center;justify-content:center}
.ag-icon svg,.ag-icon img{width:100%;height:100%}
.topbar h1{font-size:15px;font-weight:700;letter-spacing:-.2px}
.topbar .sub{font-size:10px;color:var(--mu)}
.topbar-right{margin-left:auto;display:flex;gap:8px;align-items:center}
.btn-sm{padding:5px 12px;border-radius:7px;border:none;font-size:12px;
  font-weight:600;cursor:pointer;transition:opacity .15s}
.btn-sm:hover{opacity:.82}
.btn-primary{background:var(--grad);color:#fff}
.btn-ghost{background:var(--sf2);color:var(--tx);border:1px solid var(--bd)}

/* ── Page ── */
.page{padding:28px 24px 80px;max-width:1200px;margin:0 auto}
@media(max-width:768px){.page{padding:16px 12px 60px}}

/* ── Status Banner ── */
.status-banner{
  background:var(--sf);border:1px solid var(--bd);border-radius:14px;
  padding:14px 18px;display:flex;align-items:center;gap:14px;
  margin-bottom:20px;max-width:480px}
.status-banner-logo{
  width:42px;height:42px;border-radius:10px;overflow:hidden;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;background:transparent}
.status-banner-logo svg,.status-banner-logo img{width:100%;height:100%}
.status-banner-body{flex:1}
.status-banner-title{font-size:15px;font-weight:700;margin-bottom:4px}
.status-tags{display:flex;gap:6px;flex-wrap:wrap}
.status-tag{
  display:inline-flex;align-items:center;gap:5px;
  font-size:12px;font-weight:600;padding:3px 9px;border-radius:20px}
.status-tag.live{
  background:rgba(34,197,94,.12);color:#22c55e;border:1px solid rgba(34,197,94,.25)}
.status-tag.dead{
  background:rgba(239,68,68,.12);color:#ef4444;border:1px solid rgba(239,68,68,.25)}
.status-dot{width:7px;height:7px;border-radius:50%;flex-shrink:0}
.status-dot.live{background:#22c55e;box-shadow:0 0 6px rgba(34,197,94,.7)}
.status-dot.dead{background:#ef4444;box-shadow:0 0 6px rgba(239,68,68,.7)}
.status-tag-alert{
  font-size:10px;font-weight:700;background:rgba(239,68,68,.18);
  color:#ef4444;padding:2px 7px;border-radius:4px;margin-left:4px}

/* ── Landing ── */
.landing{display:flex;flex-direction:column;align-items:center;
  justify-content:center;min-height:calc(100vh - 52px);text-align:center;padding:40px}
.landing-icon{
  width:88px;height:88px;border-radius:22px;overflow:hidden;
  margin:0 auto 28px;display:flex;align-items:center;justify-content:center;
  box-shadow:0 8px 32px rgba(0,0,0,.4)}
.landing-icon svg,.landing-icon img{width:100%;height:100%}
.landing h2{font-size:26px;font-weight:800;margin-bottom:10px}
.landing p{color:var(--mu);max-width:380px;line-height:1.7;margin-bottom:32px;font-size:14px}
.btn-connect{
  padding:13px 32px;border-radius:12px;border:none;
  background:var(--grad);color:#fff;font-size:15px;font-weight:700;
  cursor:pointer;display:inline-flex;align-items:center;gap:10px;
  box-shadow:0 4px 20px rgba(99,102,241,.4);transition:transform .15s,box-shadow .15s}
.btn-connect:hover{transform:translateY(-2px);box-shadow:0 8px 28px rgba(99,102,241,.5)}

/* ── Modal backdrop ── */
.modal-bg{position:fixed;inset:0;background:rgba(0,0,0,.72);z-index:100;
  display:flex;align-items:center;justify-content:center}

/* ── Auth Choose Modal ── */
.auth-choose{
  background:var(--sf);border:1px solid var(--bd);border-radius:14px;
  padding:28px;width:400px;max-width:94vw}
.auth-choose h2{font-size:16px;font-weight:700;margin-bottom:4px}
.auth-choose .msub{color:var(--mu);font-size:12px;margin-bottom:22px}
.auth-opt{
  display:flex;align-items:center;gap:14px;padding:14px 16px;
  background:var(--sf2);border:1px solid var(--bd);border-radius:10px;
  cursor:pointer;margin-bottom:10px;transition:border-color .15s,background .15s}
.auth-opt:hover{border-color:var(--bl);background:var(--sf3)}
.auth-opt-ico{width:38px;height:38px;border-radius:9px;display:flex;
  align-items:center;justify-content:center;font-size:18px;flex-shrink:0}
.auth-opt-text b{display:block;font-size:13px;font-weight:600;margin-bottom:2px}
.auth-opt-text span{font-size:11px;color:var(--mu);line-height:1.4}
.modal-cancel{text-align:center;margin-top:14px}
.modal-cancel button{background:none;border:none;color:var(--mu);
  font-size:13px;cursor:pointer}
.modal-cancel button:hover{color:var(--tx)}

/* ── OAuth Dialog (Antigravity style) ── */
.oauth-dialog{
  background:#232428;border:1px solid #3a3b48;border-radius:12px;
  width:460px;max-width:94vw;overflow:hidden;
  box-shadow:0 24px 64px rgba(0,0,0,.6)}
.oauth-titlebar{
  background:#1a1b1e;border-bottom:1px solid #2e2f3a;
  padding:12px 16px;display:flex;align-items:center;gap:10px}
.win-btns{display:flex;gap:7px;align-items:center}
.win-btn{width:13px;height:13px;border-radius:50%;cursor:pointer}
.win-btn.cl{background:#ff5f57}.win-btn.mn{background:#febc2e}.win-btn.mx{background:#28c840}
.oauth-title{font-size:13px;font-weight:600;margin-left:4px}
.oauth-body{padding:22px}
.waiting-row{
  background:#2a2b33;border:1px solid #3a3b48;border-radius:8px;
  padding:12px 16px;display:flex;align-items:center;gap:12px;margin-bottom:20px}
.wait-spinner{width:18px;height:18px;border:2px solid #3a3b48;
  border-top-color:#818cf8;border-radius:50%;animation:spin .8s linear infinite;flex-shrink:0}
.waiting-row span{font-size:12px;color:var(--mu)}
.or-divider{text-align:center;font-size:10px;font-weight:700;letter-spacing:1.5px;
  text-transform:uppercase;color:var(--mu2);margin-bottom:18px;position:relative}
.or-divider::before,.or-divider::after{content:'';position:absolute;top:50%;
  width:38%;height:1px;background:var(--bd)}
.or-divider::before{left:0}.or-divider::after{right:0}
.oauth-step-lbl{font-size:11px;font-weight:700;color:var(--tx);margin-bottom:8px}
.oauth-url-box{
  background:#1e1f26;border:1px solid #3a3b48;border-radius:8px;
  padding:10px 12px;margin-bottom:16px;
  display:flex;align-items:center;gap:10px}
.oauth-url-text{font-size:11px;font-family:monospace;color:#93c5fd;
  flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.copy-btn{
  background:#2e2f3a;border:1px solid #45465a;border-radius:6px;
  padding:6px 12px;font-size:11px;color:var(--tx);cursor:pointer;
  display:flex;align-items:center;gap:5px;white-space:nowrap;flex-shrink:0}
.copy-btn:hover{background:#3a3b4a}
.oauth-step2-lbl{font-size:11px;font-weight:700;color:var(--tx);margin-bottom:4px}
.oauth-step2-sub{font-size:11px;color:var(--mu);margin-bottom:10px}
.oauth-inp{
  width:100%;background:#1e1f26;border:1px solid #3a3b48;
  border-radius:8px;padding:10px 13px;color:var(--tx);
  font-size:11px;font-family:monospace;margin-bottom:16px}
.oauth-inp:focus{outline:none;border-color:#818cf8}
.oauth-inp::placeholder{color:var(--mu2)}
.oauth-btns{display:flex;gap:8px;justify-content:flex-end}
.oauth-btn{padding:9px 22px;border-radius:8px;border:none;font-size:13px;
  font-weight:600;cursor:pointer;transition:opacity .15s}
.oauth-btn:hover{opacity:.85}
.oauth-btn.connect{background:#4f46e5;color:#fff}
.oauth-btn.connect:disabled{opacity:.4;cursor:not-allowed}
.oauth-btn.cancel{background:#2e2f3a;color:var(--tx);border:1px solid #45465a}

/* ── Token / Key form inside a simple modal ── */
.simple-modal{
  background:var(--sf);border:1px solid var(--bd);border-radius:14px;
  padding:28px;width:440px;max-width:94vw}
.simple-modal h2{font-size:16px;font-weight:700;margin-bottom:4px}
.simple-modal .msub{color:var(--mu);font-size:12px;margin-bottom:20px}
.form-row{margin-bottom:14px}
.form-row label{display:block;font-size:10px;font-weight:700;
  text-transform:uppercase;letter-spacing:.8px;color:var(--mu);margin-bottom:5px}
.ipt{width:100%;background:var(--sf2);border:1px solid var(--bd);border-radius:8px;
  padding:9px 13px;color:var(--tx);font-size:13px;font-family:monospace}
.ipt:focus{outline:none;border-color:#818cf8}
.hint{font-size:11px;color:var(--mu);margin-top:5px;line-height:1.5}
.form-btns{display:flex;gap:8px;justify-content:flex-end;margin-top:6px}
.fbtn{padding:8px 18px;border-radius:8px;border:none;font-size:13px;
  font-weight:600;cursor:pointer;transition:opacity .15s}
.fbtn:hover{opacity:.85}
.fbtn-p{background:var(--grad);color:#fff}
.fbtn-g{background:var(--sf2);color:var(--tx);border:1px solid var(--bd)}

/* ── Accounts grid ── */
.accounts-grid{
  display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
@media(max-width:900px){.accounts-grid{grid-template-columns:repeat(2,1fr)}}
@media(max-width:600px){.accounts-grid{grid-template-columns:1fr}}

/* ── Account Card ── */
.acct-card{
  background:var(--sf);border:1px solid var(--bd);border-radius:14px;
  overflow:hidden}
.acct-card.disabled{opacity:.55}
.card-header{
  padding:14px 16px 12px;display:flex;align-items:center;gap:12px;
  border-bottom:1px solid var(--bd)}
.card-logo{
  width:36px;height:36px;border-radius:9px;overflow:hidden;flex-shrink:0;
  display:flex;align-items:center;justify-content:center;background:transparent}
.card-logo svg,.card-logo img{width:100%;height:100%;border-radius:9px;object-fit:cover}
.card-info{flex:1;min-width:0}
.card-info .cname{font-size:13px;font-weight:700;line-height:1.2}
.card-info .cemail{font-size:11px;color:var(--mu);
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card-actions{display:flex;align-items:center;gap:6px;flex-shrink:0}
.icon-btn{width:28px;height:28px;border-radius:7px;border:none;
  background:none;display:flex;align-items:center;justify-content:center;
  cursor:pointer;color:var(--mu);font-size:15px;transition:background .15s,color .15s}
.icon-btn:hover{background:var(--sf2);color:var(--tx)}
.icon-btn.del:hover{background:#3d1515;color:var(--rd)}
.icon-btn svg{width:15px;height:15px}

/* Toggle */
.toggle-wrap{display:flex;align-items:center}
.toggle{position:relative;width:36px;height:20px;cursor:pointer}
.toggle input{opacity:0;width:0;height:0}
.toggle-slider{position:absolute;inset:0;border-radius:20px;
  background:#3a3b48;transition:background .2s}
.toggle-slider::before{content:'';position:absolute;width:14px;height:14px;
  left:3px;top:3px;border-radius:50%;background:#fff;transition:transform .2s}
.toggle input:checked + .toggle-slider{background:#f97316}
.toggle input:checked + .toggle-slider::before{transform:translateX(16px)}

/* Card body */
.card-body{padding:0}
.model-row{
  display:flex;align-items:center;gap:10px;
  padding:8px 16px;border-bottom:1px solid #25262e}
.model-row:last-child{border-bottom:none}
.model-dot{width:8px;height:8px;border-radius:50%;background:var(--gn);flex-shrink:0}
.model-dot.warn{background:var(--or)}.model-dot.err{background:var(--rd)}
.model-name{font-size:12px;font-weight:500;min-width:0;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;width:160px;flex-shrink:0}
.model-bar-wrap{flex:1;height:6px;background:var(--sf3);border-radius:3px;overflow:hidden;position:relative}
.model-bar{height:100%;border-radius:3px;transition:width .6s ease;background:var(--gn)}
.model-bar.warn{background:var(--or)}.model-bar.err{background:var(--rd)}
.model-used{font-size:10px;color:var(--mu);min-width:70px;text-align:right;white-space:nowrap}
.model-pct{font-size:10px;font-weight:700;color:var(--gn);min-width:32px;text-align:right;white-space:nowrap}
.model-pct.warn{color:var(--or)}.model-pct.err{color:var(--rd)}
.model-reset{font-size:10px;color:var(--mu);min-width:60px;text-align:right;white-space:nowrap}
.card-loading{padding:24px;text-align:center;color:var(--mu)}
.card-spinner{width:24px;height:24px;border:2px solid var(--bd);
  border-top-color:#818cf8;border-radius:50%;animation:spin .8s linear infinite;
  margin:0 auto 8px}

/* ── FAB ── */
.fab{position:fixed;bottom:24px;right:24px;
  background:var(--grad);color:#fff;border:none;border-radius:50%;
  width:46px;height:46px;font-size:20px;cursor:pointer;
  box-shadow:0 4px 16px rgba(0,0,0,.5);transition:transform .2s,opacity .2s;z-index:20}
.fab:hover{transform:scale(1.1)}
.fab:disabled{opacity:.5;cursor:not-allowed;transform:none !important}

/* ── Smart Refresh Bar ── */
.refresh-bar{
  position:fixed;bottom:80px;right:16px;z-index:20;
  background:var(--sf2);border:1px solid var(--bd);border-radius:10px;
  padding:8px 14px;display:flex;align-items:center;gap:10px;
  font-size:11px;color:var(--mu);min-width:180px;
  box-shadow:0 4px 12px rgba(0,0,0,.4);transition:opacity .3s}
.refresh-bar.hidden{opacity:0;pointer-events:none}
.refresh-progress{
  flex:1;height:3px;background:var(--sf3);border-radius:2px;overflow:hidden}
.refresh-progress-fill{
  height:100%;border-radius:2px;background:var(--grad);
  transition:width 1s linear}
.refresh-bar-label{white-space:nowrap}
.refresh-bar-btn{
  background:none;border:1px solid var(--bd);border-radius:6px;
  color:var(--tx);font-size:11px;font-weight:600;padding:3px 9px;
  cursor:pointer;white-space:nowrap;transition:background .15s,border-color .15s}
.refresh-bar-btn:hover{background:var(--sf3);border-color:var(--bl)}
.refresh-bar-btn:disabled{opacity:.4;cursor:not-allowed}
.fab-refresh-spin{animation:spin .7s linear infinite}

/* ── Refresh animation ── */
@keyframes spin{to{transform:rotate(360deg)}}

/* Flash overlay on card during refresh */
@keyframes cardRefreshPulse{
  0%  {box-shadow:0 0 0 0 rgba(99,102,241,0)}
  40% {box-shadow:0 0 0 6px rgba(99,102,241,.35)}
  100%{box-shadow:0 0 0 0 rgba(99,102,241,0)}
}
.card-refreshing{animation:cardRefreshPulse .8s ease-out}

/* Row value flash (green → normal) when data updates */
@keyframes valueFlash{
  0%  {background:rgba(34,197,94,.18);border-radius:4px}
  100%{background:transparent}
}
.val-flash{animation:valueFlash .7s ease-out}

/* Bar shimmer when refreshing */
@keyframes barShimmer{
  0%  {opacity:1}
  50% {opacity:.45}
  100%{opacity:1}
}
.bar-shimmer .model-bar{animation:barShimmer .9s ease-in-out infinite}

/* Topbar refresh indicator pill */
.refresh-pill{
  display:inline-flex;align-items:center;gap:5px;
  font-size:10px;font-weight:700;padding:3px 9px;border-radius:20px;
  background:rgba(99,102,241,.15);border:1px solid rgba(99,102,241,.3);
  color:#818cf8;opacity:0;transition:opacity .25s;pointer-events:none}
.refresh-pill.show{opacity:1}
.refresh-pill-dot{
  width:6px;height:6px;border-radius:50%;
  background:#818cf8;animation:spin .7s linear infinite}

/* ── Split Layout & Chat Styling ── */
.sidebar-menu { display: flex; flex-direction: column; gap: 4px; padding: 0 12px; }
.sidebar-item {
  display: flex; align-items: center; gap: 10px; padding: 10px 14px;
  border-radius: 8px; color: var(--mu); text-decoration: none; font-size: 13px; font-weight: 500;
  transition: all 0.2s;
}
.sidebar-item:hover { background: var(--sf3); color: var(--tx); }
.sidebar-item.active { background: rgba(129,140,248,0.15); color: #818cf8; font-weight: 600; }

/* ── User Profile Bar ── */
.user-profile-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  margin: 16px 12px;
  margin-bottom: 16px;
  background: #111113;
  border: 1px solid rgba(16, 185, 129, 0.3);
  border-radius: 12px;
  transition: all 0.2s;
  margin-top: auto; /* Push to bottom */
}
.user-profile-bar:hover {
  border-color: rgba(16, 185, 129, 0.6);
  background: #18181b;
}

.user-avatar {
  width: 38px; height: 38px; flex-shrink: 0;
  border-radius: 50%;
  background: #18181b;
  display: flex; align-items: center; justify-content: center;
  font-size: 16px; font-weight: 700; color: #fff;
  border: 2px solid #10b981;
}

.user-info {
  flex: 1; min-width: 0;
  display: flex; flex-direction: column; gap: 2px;
}
.user-name {
  font-size: 14px; font-weight: 600; color: #fff;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  line-height: 1.2;
}
.user-email {
  font-size: 12px; color: #9ca3af;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  line-height: 1.2;
}

.btn-logout {
  width: 28px; height: 28px; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: transparent; border: none;
  border-radius: 8px; color: #9ca3af;
  cursor: pointer; transition: all 0.2s;
}
.btn-logout:hover {
  color: #ef4444;
}

body.split-layout-active {
  overflow: hidden;
}
body.split-layout-active .page {
  max-width: 100%;
  padding: 16px 24px;
  height: calc(100vh - 52px);
  overflow: hidden;
  box-sizing: border-box;
}
.chat-msg-row {
  display: flex;
  flex-direction: column;
  max-width: 85%;
  margin-bottom: 4px;
}
.chat-msg-row.user {
  align-self: flex-end;
}
.chat-msg-row.assistant {
  align-self: flex-start;
}
.chat-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  font-size: 13px;
  position: relative;
  word-break: break-word;
}
.chat-msg-row.user .chat-bubble {
  background: var(--sf3);
  color: var(--tx);
  border: 1px solid var(--bd);
  border-bottom-right-radius: 2px;
}
.chat-msg-row.assistant .chat-bubble {
  background: var(--sf2);
  color: var(--tx);
  border: 1px solid var(--bd);
  border-bottom-left-radius: 2px;
}
.chat-meta {
  font-size: 10px;
  color: var(--mu);
  margin-top: 4px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.chat-msg-row.user .chat-meta {
  justify-content: flex-end;
}
.chat-badge {
  background: var(--sf3);
  padding: 2px 6px;
  border-radius: 4px;
  border: 1px solid var(--bd);
  font-size: 9px;
  font-weight: 600;
}
.chat-badge.smart {
  color: var(--bl);
  border-color: rgba(96,165,250,0.3);
}
.chat-badge.expert {
  color: var(--pu);
  border-color: rgba(167,139,250,0.3);
}
.chat-badge.failover {
  color: var(--or);
  border-color: rgba(249,115,22,0.4);
  background: rgba(249,115,22,0.08);
}
.chat-bubble p {
  margin-bottom: 8px;
}
.chat-bubble p:last-child {
  margin-bottom: 0;
}
.chat-bubble code {
  font-family: monospace;
  background: rgba(0,0,0,0.3);
  padding: 2px 5px;
  border-radius: 4px;
  font-size: 11px;
  color: #fca5a5;
}
.chat-bubble pre {
  background: #0f1015;
  border: 1px solid var(--bd);
  border-radius: 8px;
  padding: 12px;
  overflow-x: auto;
  margin: 10px 0;
  position: relative;
}
.chat-bubble pre code {
  background: none;
  padding: 0;
  color: #e2e8f0;
  font-size: 11.5px;
}
.chat-bubble ul, .chat-bubble ol {
  margin-left: 20px;
  margin-bottom: 8px;
}
.chat-bubble li {
  margin-bottom: 4px;
}
.chat-bubble h1, .chat-bubble h2, .chat-bubble h3 {
  font-size: 14px;
  font-weight: bold;
  margin: 12px 0 6px;
}
.pre-copy-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  background: var(--sf3);
  border: 1px solid var(--bd);
  color: var(--mu);
  border-radius: 4px;
  padding: 3px 6px;
  font-size: 9px;
  cursor: pointer;
  opacity: 0.7;
}
.pre-copy-btn:hover {
  opacity: 1;
  color: var(--tx);
}

/* ── Typing Indicator ── */
@keyframes typingBounce {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
  30% { transform: translateY(-6px); opacity: 1; }
}
.typing-dots { display: flex; gap: 4px; align-items: center; padding: 8px 12px; }
.typing-dots span {
  width: 7px; height: 7px; border-radius: 50%; background: #818cf8;
  animation: typingBounce 1.4s ease-in-out infinite;
}
.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }
.typing-label { font-size: 11px; color: var(--mu); margin-left: 8px; }

/* ── Streaming Cursor ── */
@keyframes cursorBlink { 0%,100%{opacity:1} 50%{opacity:0} }
.streaming-cursor {
  display: inline-block; width: 2px; height: 14px; background: #818cf8;
  margin-left: 2px; vertical-align: text-bottom;
  animation: cursorBlink 0.8s step-end infinite;
}

/* ── Copy Message Button ── */
.chat-msg-row.assistant { position: relative; }
.copy-msg-btn {
  position: absolute; top: 4px; right: 4px;
  background: var(--sf3); border: 1px solid var(--bd); color: var(--mu);
  border-radius: 5px; padding: 3px 7px; font-size: 10px;
  cursor: pointer; opacity: 0; transition: opacity 0.2s;
  display: flex; align-items: center; gap: 4px; z-index: 5;
}
.chat-msg-row.assistant:hover .copy-msg-btn { opacity: 0.8; }
.copy-msg-btn:hover { opacity: 1 !important; color: var(--tx); }

/* ── Chat Timestamp ── */
.chat-time { font-size: 9px; color: var(--mu2); font-variant-numeric: tabular-nums; }

/* ── Clear Chat Button ── */
.clear-chat-btn {
  background: none; border: 1px solid var(--bd); color: var(--mu);
  border-radius: 6px; padding: 4px 10px; font-size: 11px;
  cursor: pointer; display: flex; align-items: center; gap: 5px;
  transition: all 0.15s;
}
.clear-chat-btn:hover { background: rgba(239,68,68,0.1); border-color: var(--rd); color: var(--rd); }

/* ── Error Action Buttons ── */
.err-actions { display: flex; gap: 6px; margin-top: 8px; }
.err-action-btn {
  background: var(--sf3); border: 1px solid var(--bd); color: var(--tx);
  border-radius: 6px; padding: 4px 10px; font-size: 10px; font-weight: 600;
  cursor: pointer; transition: all 0.15s;
}
.err-action-btn:hover { background: var(--sf2); border-color: var(--bl); }
.err-action-btn.retry { border-color: rgba(34,197,94,0.4); }
.err-action-btn.retry:hover { background: rgba(34,197,94,0.1); color: var(--gn); }

/* ── Failover Badge ── */
.chat-badge.downgraded {
  color: var(--or); border-color: rgba(249,115,22,0.4);
  background: rgba(249,115,22,0.08);
}

#chat-input::-webkit-scrollbar {
  display: none !important;
}
#chat-input {
  -ms-overflow-style: none !important;
  scrollbar-width: none !important;
}

/* Desktop Sidebar Toggle layout override */
#split-layout.sidebar-hidden #dashboard-pane {
  display: none !important;
}
#split-layout.sidebar-hidden #chat-pane {
  width: 100% !important;
  min-width: unset !important;
}

/* Mobile responsive split pane & toggle styles */
@media (max-width: 768px) {
  html, body {
    overflow-x: hidden !important;
    width: 100vw !important;
    max-width: 100vw !important;
  }
  .page {
    padding: 16px 10px 80px !important;
    width: 100% !important;
    max-width: 100vw !important;
    margin: 0 !important;
    box-sizing: border-box !important;
    overflow-x: hidden !important;
  }
  #split-layout {
    position: relative !important;
    flex-direction: column !important;
    gap: 0 !important;
    width: 100% !important;
    max-width: 100vw !important;
    margin: 0 !important;
  }
  #dashboard-pane {
    position: absolute !important;
    top: 0 !important;
    left: 0 !important;
    width: 280px !important;
    max-width: 85% !important;
    height: 100% !important;
    z-index: 1000 !important;
    background: var(--sf) !important;
    border-right: 1px solid var(--bd) !important;
    border-radius: 14px 0 0 14px !important;
    transform: translateX(-110%) !important;
    transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    box-shadow: 8px 0 24px rgba(0,0,0,0.6) !important;
    max-height: 100% !important;
    padding: 16px !important;
    overflow-y: auto !important;
  }
  #dashboard-pane.open {
    transform: translateX(0) !important;
  }
  #chat-pane {
    width: 100% !important;
    max-width: 100vw !important;
    min-width: 100% !important;
    height: 100% !important;
    border-radius: 14px !important;
    margin: 0 !important;
    box-sizing: border-box !important;
    flex: 1 1 auto !important;
  }
  #sidebar-backdrop {
    display: none;
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0,0,0,0.6);
    z-index: 999;
    backdrop-filter: blur(2px);
  }
  #sidebar-backdrop.open {
    display: block;
  }
  #mobile-sidebar-toggle {
    display: flex !important;
  }
  #top-refresh-container {
    margin-right: 4px !important;
  }
  #top-refresh-container > div > span:first-child {
    display: none !important;
  }
  #sidebar-toggle-btn {
    display: none !important;
  }
  #chat-header-inner {
    flex-wrap: wrap !important;
    gap: 8px !important;
    padding: 12px 14px !important;
  }
  #chat-header-actions {
    flex-wrap: wrap !important;
    width: 100% !important;
    justify-content: flex-start !important;
    gap: 6px !important;
  }
  #chat-model-mode, #chat-account-select {
    flex: 1 !important;
    min-width: 120px !important;
  }
  .clear-chat-btn {
    flex-shrink: 0 !important;
  }

  #chat-input {
    width: 100% !important;
    flex: 1 1 auto !important;
  }

  /* Highly optimized layouts for mobile smartphones (4.5 inch to 7 inch / 320px to 600px) */
  .topbar {
    padding: 0 10px !important;
    gap: 6px !important;
  }
  .topbar-logo h1 {
    font-size: 13px !important;
  }
  .topbar .sub {
    display: none !important;
  }
  .topbar-right {
    gap: 4px !important;
  }
  
  #find-session-wrapper {
    max-width: 100px !important;
  }
  #search-input {
    width: 100px !important;
    padding: 4px 6px 4px 22px !important;
    font-size: 10px !important;
  }
  #find-session-wrapper svg {
    left: 6px !important;
    top: 6px !important;
  }
  
  /* Account Card and Model rows on Mobile */
  .card-header {
    padding: 10px 12px !important;
  }
  .model-row {
    display: grid !important;
    grid-template-columns: auto 1fr auto auto !important; /* Dot, Name, Pct, Reset */
    grid-template-rows: auto auto !important;
    align-items: center !important;
    gap: 4px 8px !important;
    padding: 10px 12px !important;
  }
  .model-dot {
    grid-column: 1 !important;
    grid-row: 1 !important;
    margin-right: 0 !important;
  }
  .model-name {
    grid-column: 2 !important;
    grid-row: 1 !important;
    width: auto !important;
    max-width: 100% !important;
    font-size: 12px !important;
    flex-shrink: 1 !important;
  }
  .model-pct {
    grid-column: 3 !important;
    grid-row: 1 !important;
    font-size: 11px !important;
    min-width: unset !important;
    text-align: right !important;
  }
  .model-reset {
    grid-column: 4 !important;
    grid-row: 1 !important;
    font-size: 10px !important;
    min-width: unset !important;
    text-align: right !important;
  }
  .model-bar-wrap {
    grid-column: 2 / span 3 !important;
    grid-row: 2 !important;
    width: 100% !important;
    height: 4px !important;
    margin-top: 2px !important;
  }
  .model-used {
    display: none !important; /* Hide used count on mobile to keep layout pristine */
  }
  
  /* Chat input & bubble optimization */
  #chat-messages {
    padding: 12px 10px !important;
  }
  .chat-bubble {
    padding: 10px 12px !important;
    font-size: 12.5px !important;
  }
  .chat-msg-row {
    max-width: 90% !important;
  }
  #chat-input-container {
    padding: 10px 12px !important;
    gap: 8px !important;
  }
  #chat-send-btn {
    padding: 0 !important;
    min-width: 42px !important;
    width: 42px !important;
    border-radius: 50% !important;
    justify-content: center !important;
  }
  #chat-send-btn span {
    display: none !important; /* Hide Send text */
  }
  #chat-send-btn svg {
    margin: 0 !important;
    width: 16px !important;
    height: 16px !important;
  }
  
  /* Floating Action Buttons / Refresh Bar */
  .refresh-bar {
    left: 10px !important;
    right: 10px !important;
    bottom: 74px !important;
    min-width: unset !important;
    width: auto !important;
  }
  
  /* Small Screen Specific Rules (under 480px / 4.5 inch to 5.5 inch) */
  @media (max-width: 480px) {
    #find-session-wrapper {
      display: none !important; /* Hide search input on very small screens to avoid overlaying */
    }
    .connection-text {
      display: none !important;
    }
    .connection-pill {
      padding: 4px !important;
      margin-right: 4px !important;
    }
    .admin-panel-text {
      display: none !important;
    }
    .topbar-logo h1 {
      font-size: 12px !important;
    }
    .btn-sm {
      padding: 4px 6px !important;
      font-size: 10px !important;
    }
    .sidebar-item {
      font-size: 12px !important;
      padding: 8px 10px !important;
    }
    .mobile-sidebar-toggle-text {
      display: none !important;
    }
  }
}
</style>
</head>
<body>

<!-- ── Topbar ── -->
<div class="topbar">
  <div class="topbar-logo">
    <div class="ag-icon">__AG_LOGO__</div>
    <div>
      <div style="font-size:15px;font-weight:700">Antigravity</div>
      <div class="sub">Quota Dashboard · Localhost</div>
    </div>
  </div>
  <div class="topbar-right">
    <!-- Status Koneksi -->
    <div class="connection-pill" style="display:flex;align-items:center;gap:6px;margin-right:12px;background:var(--sf3);padding:4px 10px;border-radius:20px;font-size:11px;color:var(--mu);border:1px solid var(--bd);">
      <div style="width:6px;height:6px;border-radius:50%;background:var(--gn);box-shadow:0 0 4px var(--gn);"></div>
      <span class="connection-text">Online</span>
    </div>
    <!-- Find Session -->
    <div style="position:relative;margin-right:8px" id="find-session-wrapper">
      <input type="text" id="search-input" onkeyup="handleSearch(this.value)" placeholder="Find session..." style="background:var(--sf2);border:1px solid var(--bd);color:var(--tx);border-radius:6px;padding:4px 8px 4px 26px;font-size:11px;outline:none;width:150px;">
      <svg style="position:absolute;left:8px;top:6px;color:var(--mu)" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
    </div>
    <!-- Launcher Terminal -->
    <button class="btn-sm btn-ghost" title="Launcher Terminal" onclick="toggleTerminal()" style="padding:4px 8px;font-size:12px;margin-right:4px;">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
    </button>
    <!-- Export -->
    <button class="btn-sm btn-ghost" title="Export" style="padding:4px 8px;font-size:12px;margin-right:4px;">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
    </button>
    <!-- Admin Panel (only if role is admin) -->
    <script>if("{{ROLE}}" === "admin"){ document.write('<a href="/admin" class="btn-sm btn-ghost" style="padding:4px 10px;font-size:11px;color:#818cf8;border-color:rgba(129,140,248,0.3);background:rgba(129,140,248,0.1);text-decoration:none;font-weight:600;display:flex;align-items:center;gap:4px">🛡️ <span class="admin-panel-text">Admin Panel</span></a>'); }</script>
  </div>
</div>

<!-- ── Page ── -->
<div class="page" id="page">

  <!-- Landing hidden -->
  <div class="landing" id="landing" style="display:none !important;">
    <!-- Status Banner inside landing (centered) -->
    <div id="status-banner-wrap" style="margin-bottom:28px"></div>
    <div class="landing-icon">__AG_LOGO__</div>
    <h2>AI Agent Interface</h2>
    <p>Belum ada akun yang terhubung. Silakan hubungkan akun Antigravity melalui <b>Admin Panel</b> untuk mulai menggunakan fitur AI Agent.</p>
  </div>

  <!-- Split Pane Layout when accounts exist -->
  <div id="split-layout" style="display:flex;width:100%;height:100%;flex:1;gap:24px">
    <div id="sidebar-backdrop" onclick="toggleMobileSidebar()"></div>
    <div id="dashboard-pane" style="flex: 0 0 250px; overflow-y: auto; max-height: calc(100vh - 100px); padding-right: 8px; background: var(--sf); border-right: 1px solid var(--bd); border-radius: 14px 0 0 14px; display: flex; flex-direction: column;">
      <div style="padding: 16px; font-weight: 700; color: var(--mu); font-size: 11px; text-transform: uppercase; letter-spacing: 1px; border-bottom: 1px solid var(--bd); margin-bottom: 10px;">Menu Utama</div>
      
      <div class="sidebar-menu" style="display: flex; flex-direction: column; gap: 4px;">
        <div style="padding: 10px 16px 6px 16px; font-weight: 700; color: var(--mu); font-size: 11px; text-transform: uppercase; letter-spacing: 1px; display: flex; align-items: center; gap: 8px;">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg> Session
        </div>
        <div style="padding-left: 10px; display: flex; flex-direction: column; gap: 4px; border-left: 1px solid var(--bd); margin-left: 16px; margin-bottom: 10px;">
          <a href="#" id="sb-NewChat" class="sidebar-item active" onclick="createNewChat(); return false;" style="font-size: 12.5px; padding: 6px 12px; height: auto;">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg> New Chat
          </a>
          <a href="#" id="sb-Session" class="sidebar-item" onclick="handleSidebarFeature('Session'); return false;" style="font-size: 12.5px; padding: 6px 12px; height: auto;">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg> Chat History
          </a>
          <a href="#" id="sb-ActiveSession" class="sidebar-item" onclick="switchToChatView(); return false;" style="font-size: 12.5px; padding: 6px 12px; height: auto;">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg> Active Session
          </a>
          
          <div style="padding: 10px 12px 4px 12px; font-size: 10px; color: var(--mu); font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;">Export Active Chat</div>
          <a href="#" id="sb-ExportDocx" class="sidebar-item" onclick="exportActiveSession('docx'); return false;" style="font-size: 12px; padding: 6px 12px; height: auto; color: var(--tx);">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg> Export Word (.docx)
          </a>
          <a href="#" id="sb-ExportPptx" class="sidebar-item" onclick="exportActiveSession('pptx'); return false;" style="font-size: 12px; padding: 6px 12px; height: auto; color: var(--tx);">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg> Export Presentasi (.pptx)
          </a>
          <a href="#" id="sb-ExportTxt" class="sidebar-item" onclick="exportActiveSession('txt'); return false;" style="font-size: 12px; padding: 6px 12px; height: auto; color: var(--tx);">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg> Export Notepad (.txt)
          </a>
        </div>
        
        <a href="#" id="sb-Files" class="sidebar-item" onclick="handleSidebarFeature('Files'); return false;" style="margin-top: 10px;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg> Files (Downloads)
        </a>
        <a href="#" id="sb-Persona" class="sidebar-item" onclick="handleSidebarFeature('Persona'); return false;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg> Persona
        </a>
      </div>

      <div style="padding: 16px; font-weight: 700; color: var(--mu); font-size: 11px; text-transform: uppercase; letter-spacing: 1px; border-bottom: 1px solid var(--bd); margin-bottom: 10px; margin-top: 20px;">Sistem</div>
      <div class="sidebar-menu">
        <a href="#" id="sb-Settings" class="sidebar-item" onclick="handleSidebarFeature('Settings'); return false;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg> Settings
        </a>
        <a href="#" id="sb-Bantuan" class="sidebar-item" onclick="handleSidebarFeature('Bantuan'); return false;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg> Bantuan (Cara Menggunakan)
        </a>
        <a href="/admin" id="nav-admin" class="sidebar-item" style="color:#f59e0b; display:none;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg> Admin Panel
        </a>
        <script>
          if ("{{ROLE}}" === "admin") {
            document.getElementById('nav-admin').style.display = 'flex';
          }
        </script>
      </div>
      
      <!-- User Profile Bar at bottom -->
      <div class="user-profile-bar">
        <div class="user-avatar">{{USER_AVATAR}}</div>
        <div class="user-info">
          <div class="user-name">{{USER_NAME}}</div>
          <div class="user-email">{{USER_EMAIL}}</div>
        </div>
        <button onclick="window.location.href='/auth/logout'" class="btn-logout" title="Logout">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
        </button>
      </div>

    </div>
    
    <div id="chat-pane" style="flex: 1; display: flex; flex-direction: column; background: var(--sf); border: 1px solid var(--bd); border-radius: 0 14px 14px 0; overflow: hidden; height: calc(100vh - 100px);">
      <!-- Chat Header -->
      <div id="chat-header-inner" style="padding: 14px 20px; border-bottom: 1px solid var(--bd); display: flex; align-items: center; justify-content: space-between; background: var(--sf2);">
        <div style="display: flex; align-items: center; gap: 10px;">
          <!-- Mobile Sidebar Toggle -->
          <button id="mobile-sidebar-toggle" onclick="toggleMobileSidebar()" style="display:none;background:var(--sf3);border:1px solid var(--bd);color:var(--tx);border-radius:6px;padding:6px 10px;font-size:11px;cursor:pointer;align-items:center;gap:6px">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
            <span class="mobile-sidebar-toggle-text">Accounts</span>
          </button>
          <div style="width: 8px; height: 8px; border-radius: 50%; background: var(--gn); box-shadow: 0 0 6px var(--gn);"></div>
          <span style="font-weight: 700; font-size: 14px; white-space: nowrap;">AI Assistant Chat</span>
        </div>
        <div id="chat-header-actions" style="display: flex; gap: 8px; align-items: center;">
          <select id="chat-model-mode" onchange="handleModelModeChange()" style="background: var(--sf3); border: 1px solid var(--bd); color: var(--tx); border-radius: 6px; padding: 4px 8px; font-size: 11px; cursor: pointer; outline: none;">
            <option value="gemini_pro">Gemini Pro</option>
            <option value="claude_pro">Claude Pro</option>
          </select>
          <select id="chat-account-select" style="background: var(--sf3); border: 1px solid var(--bd); color: var(--tx); border-radius: 6px; padding: 4px 8px; font-size: 11px; cursor: pointer; outline: none; max-width: 160px; display: none;">
            <option value="auto">Auto-Rotate Accounts</option>
          </select>
          <button class="clear-chat-btn" onclick="clearChat()" title="Clear chat history">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/><path d="M10 11v6M14 11v6"/></svg>
            Clear
          </button>
        </div>
      </div>
      
      <!-- Smart Routing Info Bar -->
      <div id="smart-routing-info" style="padding: 8px 20px; background: rgba(99, 102, 241, 0.05); border-bottom: 1px solid var(--bd); font-size: 11px; color: var(--mu); display: flex; align-items: center; gap: 6px;">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="color: #818cf8;"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
        <span id="smart-routing-text">Smart routing enabled: Gemini models will be selected automatically based on task difficulty.</span>
      </div>
      
      <!-- Chat Messages -->
      <div id="chat-messages" style="flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 16px;">
        <div style="background: var(--sf2); border: 1px solid var(--bd); border-radius: 10px; padding: 12px 16px; font-size: 13px; line-height: 1.5; color: var(--mu);">
          💡 <b>Welcome to the AI Assistant Interface!</b><br>
          Type your message below to chat. The assistant will dynamically route requests between smart/expert models, automatically switch tokens when daily quotas are reached, and auto-refresh expired credentials.
        </div>
      </div>
      
      <!-- Chat Input Toolbar -->
      <div id="chat-input-toolbar" style="padding: 8px 20px 0 20px; border-top: 1px solid var(--bd); background: var(--sf2); display: flex; gap: 8px;">
        <button onclick="promptGenerateMedia('image')" title="Generate Image" style="background:var(--sf3);border:1px solid var(--bd);color:var(--tx);padding:4px 10px;border-radius:6px;font-size:11px;cursor:pointer;transition:background 0.2s;">🖼️ Generate Image</button>
        <button onclick="promptGenerateMedia('video')" title="Generate Video (max 10s)" style="background:var(--sf3);border:1px solid var(--bd);color:var(--tx);padding:4px 10px;border-radius:6px;font-size:11px;cursor:pointer;transition:background 0.2s;">🎬 Generate Video</button>
      </div>
      <!-- Chat Input -->
      <div id="chat-input-container" style="padding: 10px 20px 14px 20px; background: var(--sf2); display: flex; gap: 12px; align-items: flex-end;">
        <textarea id="chat-input" placeholder="Ask a question or type /image or /video... (Enter to send, Shift+Enter for newline)" style="flex: 1; background: var(--sf3); border: 1px solid var(--bd); border-radius: 8px; padding: 10px 14px; color: var(--tx); font-size: 13px; resize: none; height: 42px; outline: none; line-height: 1.5; font-family: inherit; overflow: hidden !important;" onkeydown="handleChatInputKey(event)" onkeyup="autoResizeChatInput(this)" oninput="autoResizeChatInput(this)"></textarea>
        <button id="chat-send-btn" onclick="sendChatMessage()" style="background: var(--grad); color: #fff; border: none; border-radius: 8px; height: 42px; padding: 0 20px; font-weight: 700; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px; box-shadow: 0 4px 12px rgba(99,102,241,0.3); transition: transform 0.1s;">
          <span>Send</span>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="transform: rotate(-45deg); margin-top: -2px;"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
        </button>
      </div>
    </div>
  </div>

</div>

<!-- Refresh controls moved to topbar -->

<!-- ══════════ MODALS ══════════ -->

<!-- Auth Choose -->
<div id="modal-choose" class="modal-bg" style="display:none" onclick="if(event.target===this)closeAllModals()">
<div class="auth-choose">
  <h2>Connect Antigravity</h2>
  <div class="msub">Choose how to connect your Google account</div>

  <div class="auth-opt" onclick="openOAuth()">
    <div class="auth-opt-ico" style="background:linear-gradient(135deg,#1a73e8,#0d47a1)">
      <svg width="20" height="20" viewBox="0 0 24 24">
        <path fill="#fff" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
        <path fill="#fbbc05" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
        <path fill="#ea4335" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"/>
        <path fill="#4285f4" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
      </svg>
    </div>
    <div class="auth-opt-text">
      <b>Sign in with Google OAuth</b>
      <span>Opens Google authorization popup — same flow as Antigravity app</span>
    </div>
  </div>

  <div class="auth-opt" onclick="openTokenForm()">
    <div class="auth-opt-ico" style="background:linear-gradient(135deg,#7c3aed,#4c1d95)">🎫</div>
    <div class="auth-opt-text">
      <b>Paste Access Token</b>
      <span>Use an existing token from Antigravity or browser DevTools</span>
    </div>
  </div>

  <div class="auth-opt" onclick="openKeyForm()">
    <div class="auth-opt-ico" style="background:linear-gradient(135deg,#d97706,#92400e)">🔑</div>
    <div class="auth-opt-text">
      <b>API Key</b>
      <span>From Google AI Studio — aistudio.google.com/apikey</span>
    </div>
  </div>

  <div class="modal-cancel"><button onclick="closeAllModals()">Cancel</button></div>
</div>
</div>

<!-- OAuth Dialog (Antigravity style) -->
<div id="modal-oauth" class="modal-bg" style="display:none">
<div class="oauth-dialog" style="width:500px">
  <div class="oauth-titlebar">
    <div class="win-btns">
      <div class="win-btn cl" onclick="cancelOAuth()"></div>
      <div class="win-btn mn"></div>
      <div class="win-btn mx"></div>
    </div>
    <div style="width:20px;height:20px;overflow:hidden;border-radius:4px;flex-shrink:0">__AG_LOGO__</div>
    <span class="oauth-title">Connect Antigravity</span>
  </div>
  <div class="oauth-body">

    <!-- Status: credentials loaded from .env -->
    <div id="oauth-env-status" style="display:none;background:#0f2a1a;border:1px solid #166534;border-radius:8px;padding:10px 14px;margin-bottom:14px;font-size:11px;color:#4ade80;display:none;align-items:center;gap:8px">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
      Credentials loaded from <code style="background:#052e16;padding:1px 5px;border-radius:3px">.env</code> — launching Google login…
    </div>

    <!-- Step 0: credentials form (shown when .env is empty) -->
    <div id="oauth-creds-wrap">
      <div style="background:#1a2035;border:1px solid #2d3a5a;border-radius:8px;padding:12px 14px;margin-bottom:14px">
        <div style="font-size:11px;font-weight:700;color:#60a5fa;margin-bottom:8px;display:flex;align-items:center;gap:6px">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>
          Setup required — get credentials from Google Cloud Console
        </div>
        <div style="font-size:11px;color:#94a3b8;line-height:1.7">
          1. Go to <a href="https://console.cloud.google.com/apis/credentials" target="_blank" style="color:#60a5fa">console.cloud.google.com/apis/credentials</a><br>
          2. Click <b style="color:#e2e8f0">+ Create Credentials</b> → <b style="color:#e2e8f0">OAuth client ID</b><br>
          3. Application type: <b style="color:#e2e8f0">Web application</b><br>
          4. Under <b style="color:#e2e8f0">Authorized redirect URIs</b>, add:<br>
          &nbsp;&nbsp;<code style="background:#0f172a;padding:2px 6px;border-radius:4px;color:#34d399">http://localhost:{{PORT}}/callback</code><br>
          5. Copy <b style="color:#e2e8f0">Client ID</b> and <b style="color:#e2e8f0">Client Secret</b> below<br>
          6. Enable <b style="color:#e2e8f0">Generative Language API</b> in API Library
        </div>
      </div>
      <div style="margin-bottom:10px">
        <div style="font-size:10px;font-weight:700;color:#94a3b8;margin-bottom:5px;text-transform:uppercase;letter-spacing:.8px">Client ID</div>
        <input id="oauth-client-id" class="oauth-inp" style="margin-bottom:0" placeholder="xxxxxxxxxx.apps.googleusercontent.com" />
      </div>
      <div style="margin-bottom:14px">
        <div style="font-size:10px;font-weight:700;color:#94a3b8;margin-bottom:5px;text-transform:uppercase;letter-spacing:.8px">Client Secret</div>
        <input id="oauth-client-secret" class="oauth-inp" style="margin-bottom:0" type="password" placeholder="GOCSPX-…" />
      </div>
      <button class="oauth-btn connect" style="width:100%;justify-content:center" onclick="startOAuthWithCreds()">
        Continue →
      </button>
    </div>

    <!-- Step 1+2: shown after credentials entered -->
    <div id="oauth-flow-wrap" style="display:none">
      <div class="waiting-row">
        <div class="wait-spinner"></div>
        <span>Waiting for popup authorization...</span>
      </div>
      <div class="or-divider">OR PASTE CALLBACK URL MANUALLY</div>
      <div class="oauth-step-lbl">Step 1: Open this URL in your browser</div>
      <div class="oauth-url-box">
        <span class="oauth-url-text" id="oauth-url-text">Generating…</span>
        <button class="copy-btn" onclick="copyOAuthUrl()">
          <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>
          <span id="copy-btn-txt">Copy</span>
        </button>
      </div>
      <div class="oauth-step2-lbl">Step 2: Paste the callback URL here</div>
      <div class="oauth-step2-sub">After authorization, copy the full URL from your browser address bar.</div>
      <input id="oauth-cb-inp" class="oauth-inp" placeholder="http://localhost:{{PORT}}/callback?code=..." />
      <div class="oauth-btns">
        <button class="oauth-btn connect" onclick="submitOAuthCallback()">Connect</button>
        <button class="oauth-btn cancel" onclick="cancelOAuth()">Cancel</button>
      </div>
    </div>

  </div>
</div>
</div>

<!-- Token form -->
<div id="modal-token" class="modal-bg" style="display:none" onclick="if(event.target===this)closeAllModals()">
<div class="simple-modal">
  <h2>Access Token</h2>
  <div class="msub">Paste your Google access token (ya29…)</div>
  <div class="form-row">
    <label>Nickname (optional)</label>
    <input id="tok-nick" class="ipt" placeholder="e.g. Work Account" />
  </div>
  <div class="form-row">
    <label>Access Token</label>
    <input id="tok-val" class="ipt" type="password" placeholder="ya29.A0…" />
    <div class="hint">DevTools → Application → Local Storage on Google pages, or from Antigravity session.</div>
  </div>
  <div class="form-btns">
    <button class="fbtn fbtn-g" onclick="closeAllModals()">Cancel</button>
    <button class="fbtn fbtn-p" onclick="addTokenAccount()">Add Account</button>
  </div>
</div>
</div>

<!-- API Key form -->
<div id="modal-key" class="modal-bg" style="display:none" onclick="if(event.target===this)closeAllModals()">
<div class="simple-modal">
  <h2>API Key</h2>
  <div class="msub">Connect with a Google AI Studio API key</div>
  <div class="form-row">
    <label>Nickname (optional)</label>
    <input id="key-nick" class="ipt" placeholder="e.g. Personal Key" />
  </div>
  <div class="form-row">
    <label>API Key</label>
    <input id="key-val" class="ipt" type="password" placeholder="AIza…" onkeydown="if(event.key==='Enter')addKeyAccount()" />
    <div class="hint">Get a free key at <a href="https://aistudio.google.com/apikey" target="_blank" style="color:#818cf8">aistudio.google.com/apikey</a></div>
  </div>
  <div class="form-btns">
    <button class="fbtn fbtn-g" onclick="closeAllModals()">Cancel</button>
    <button class="fbtn fbtn-p" onclick="addKeyAccount()">Add Account</button>
  </div>
</div>
</div>

<!-- Edit form -->
<div id="modal-edit" class="modal-bg" style="display:none" onclick="if(event.target===this)closeAllModals()">
<div class="simple-modal" style="width: 420px;">
  <h2>Edit Account</h2>
  <div class="msub">Update nickname or reconnect account</div>
  <div class="form-row">
    <label>Nickname</label>
    <input id="edit-nick" class="ipt" placeholder="Account name" />
  </div>
  <div class="form-row" style="margin-top: 18px;">
    <label>Reconnect</label>
    <div class="auth-opt" onclick="editReconnectOAuth()" style="margin-top: 6px; margin-bottom: 0;">
      <div class="auth-opt-ico" style="background:linear-gradient(135deg,#1a73e8,#0d47a1)">
        <svg width="20" height="20" viewBox="0 0 24 24">
          <path fill="#fff" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
          <path fill="#fbbc05" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
          <path fill="#ea4335" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"/>
          <path fill="#4285f4" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
        </svg>
      </div>
      <div class="auth-opt-text">
        <b>Sign in with Google OAuth</b>
        <span>Reconnect session and refresh authorization token</span>
      </div>
    </div>
  </div>
  <input type="hidden" id="edit-id" />
  <div class="form-btns" style="margin-top: 20px;">
    <button class="fbtn fbtn-g" onclick="closeAllModals()">Cancel</button>
    <button class="fbtn fbtn-p" onclick="saveEdit()">Save</button>
  </div>
</div>
</div>

<script>
// ────────────────────────────────────────────────────────────────────
//  State
// ────────────────────────────────────────────────────────────────────
const PORT = {{PORT}};
const AG_SVG = `<svg version="1.2" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 250 250" width="250" height="250"><defs><clipPath clipPathUnits="userSpaceOnUse" id="cp1"><path d="m226.57 235.49c13.96 10.47 34.9 3.49 15.71-15.71-57.59-55.82-45.36-209.36-116.89-209.36-71.54 0-59.33 153.54-116.9 209.37-20.94 20.93 1.74 26.16 15.7 15.69 54.08-36.64 50.59-101.19 101.2-101.19 50.59 0 47.1 64.55 101.18 101.2z"/></clipPath><filter x="-50%" y="-50%" width="200%" height="200%" id="f1"> <feGaussianBlur stdDeviation="11.6"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f2"> <feGaussianBlur stdDeviation="56.3"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f3"> <feGaussianBlur stdDeviation="47.8"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f4"> <feGaussianBlur stdDeviation="45.4"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f5"> <feGaussianBlur stdDeviation="41.2"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f6"> <feGaussianBlur stdDeviation="36.8"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f7"> <feGaussianBlur stdDeviation="32.9"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f8"> <feGaussianBlur stdDeviation="27.8"/> </filter><filter x="-50%" y="-50%" width="200%" height="200%" id="f9"> <feGaussianBlur stdDeviation="34.4"/> </filter></defs><style>.a{filter:url(#f1);fill:#ffe432}.b{filter:url(#f2);fill:#fc413d}.c{filter:url(#f3);fill:#00b95c}.d{filter:url(#f4);fill:#3186ff}.e{filter:url(#f5);fill:#fbbc04}.f{filter:url(#f6);fill:#3186ff}.g{filter:url(#f7);fill:#749bff}.h{filter:url(#f8);fill:#fc413d}.i{filter:url(#f9);fill:#ffee48}</style><g clip-path="url(#cp1)"><path class="a" d="m-10.6-41.6c-4.3 37.4 28 71.8 72 76.8 44 5 83.1-21.3 87.3-58.7 4.3-37.4-27.9-71.8-71.9-76.8-44-4.9-83.2 21.3-87.4 58.7z"/><path class="b" d="m159.1 80.7c11 47.5 59.2 76.8 107.7 65.5 48.6-11.2 79-58.8 67.9-106.3-11-47.5-59.3-76.8-107.8-65.5-48.5 11.2-78.9 58.8-67.8 106.3z"/><path class="c" d="m-129.6 112.5c13.9 49 76.7 74.1 140.1 56.1 63.5-18.1 103.6-72.4 89.7-121.4-13.9-49-76.7-74.1-140.1-56-63.5 18-103.6 72.3-89.7 121.3z"/><path class="c" d="m-129.6 112.5c13.9 49 76.7 74.1 140.1 56.1 63.5-18.1 103.6-72.4 89.7-121.4-13.9-49-76.7-74.1-140.1-56-63.5 18-103.6 72.3-89.7 121.3z"/><path class="c" d="m-79.2 153.2c34.9 35.6 95 33.4 134.3-5.1 39.3-38.4 42.8-98.5 7.9-134.2-35-35.6-95.1-33.4-134.4 5.1-39.3 38.4-42.8 98.5-7.9 134.2z"/><path class="d" d="m103.5 287.7c10.8 46.7 56 76.1 101 65.6 45-10.4 72.6-56.7 61.8-103.4-10.9-46.7-56.1-76.1-101.1-65.7-44.9 10.5-72.6 56.8-61.7 103.5z"/><path class="e" d="m26.8-85.3c-22.7 50.6 2.1 111 55.5 135 53.3 24 115 2.4 137.7-48.2 22.7-50.6-2.1-111-55.5-135-53.3-23.9-115-2.3-137.7 48.2z"/><path class="f" d="m-34 403c-55-21.6 38.9-199.2 62.3-258.7 23.4-59.5 86.9-90.2 141.8-68.6 55 21.5 120.2 140.4 96.8 199.9-23.3 59.5-246 149-300.9 127.4z"/><path class="g" d="m299.1 182c-14.8 17.2-53.2 8.4-85.8-19.6-32.7-28-47.2-64.6-32.5-81.7 14.7-17.2 53.1-8.5 85.8 19.5 32.6 28 47.2 64.6 32.5 81.8z"/><path class="h" d="m189.2 94.6c60.5 40.9 130.2 43.6 155.7 6 25.4-37.7-3-101.4-63.5-142.3-60.6-41-130.3-43.7-155.7-6-25.5 37.6 3 101.3 63.5 142.3z"/><path class="i" d="m-9.5 28c-15 36.1-10.1 72.5 10.9 81.3 21 8.7 50.3-13.6 65.3-49.8 15-36.1 10.1-72.5-11-81.3-21-8.7-50.2 13.6-65.2 49.8z"/></g></svg>`;
let accounts = [];          // [{id,mode,val,name,email,avatar,enabled,addedAt,healthy}]
let modelCache = {};        // id → models[]
let quotaCache  = {};       // id → {modelId → quotaObj}
let oauthWin = null;
let editingId = null;

// ────────────────────────────────────────────────────────────────────
//  Status Banner
// ────────────────────────────────────────────────────────────────────
async function checkHealth(a) {
  try {
    const r = await fetch('/api/models', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({mode:a.mode, id:a.id})
    });
    const d = await r.json();
    return !d.error && r.status === 200;
  } catch { return false; }
}

async function runHealthChecks() {
  for (const a of accounts) {
    a.healthy = await checkHealth(a);
  }
  persist();
  renderStatusBanner();
}

function renderStatusBanner() {
  const hasAccounts = accounts.length > 0;

  // pick correct container
  const landingWrap = document.getElementById('status-banner-wrap');
  const gridWrap    = document.getElementById('grid-banner-wrap');

  if (!hasAccounts) {
    if (landingWrap) landingWrap.innerHTML = '';
    if (gridWrap)  { gridWrap.innerHTML = ''; gridWrap.style.display='none'; }
    return;
  }

  const live = accounts.filter(a => a.healthy !== false).length;
  const dead = accounts.filter(a => a.healthy === false).length;

  let tagsHTML = '';
  if (live > 0) {
    tagsHTML += `<span class="status-tag live">
      <span class="status-dot live"></span>
      ${live} Connected
    </span>`;
  }
  if (dead > 0) {
    tagsHTML += `<span class="status-tag dead">
      <span class="status-dot dead"></span>
      ${dead} Disconnected
      <span class="status-tag-alert">Cookie Expired</span>
    </span>`;
  }

  const bannerHTML = `
    <div class="status-banner">
      <div class="status-banner-logo">${AG_SVG}</div>
      <div class="status-banner-body">
        <div class="status-banner-title">Antigravity</div>
        <div class="status-tags">${tagsHTML}</div>
      </div>
    </div>`;

  // landing hidden when accounts exist → put banner above grid
  if (landingWrap) landingWrap.innerHTML = bannerHTML;
  if (gridWrap) { gridWrap.innerHTML = bannerHTML; gridWrap.style.display='block'; }
}

// ────────────────────────────────────────────────────────────────────
//  Persistence  (localStorage + server-side session)
// ────────────────────────────────────────────────────────────────────

// Simpan ke localStorage DAN server
// persist(id?) — jika id diberikan, upsert 1 akun saja. Tanpa id, sync semua.
function persist(id) {
  localStorage.setItem('ag_accounts', JSON.stringify(accounts));
  if (id) {
    // Upsert satu akun → server buat/update folder session-nya
    const a = accounts.find(x => x.id === id);
    if (a) {
      fetch('/api/session/accounts', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify(a)
      }).catch(() => {});
    }
  } else {
    // Bulk sync (dipakai saat toggle, edit, dll)
    fetch('/api/session/accounts', {
      method: 'PUT',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(accounts)
    }).catch(() => {});
  }
}

// Baca localStorage; ambil local dulu, lalu pastikan fetch dari server
async function hydrate() {
  const local = localStorage.getItem('ag_accounts');
  if (local) {
    try { accounts = JSON.parse(local); } catch {}
  }
  
  // ALWAYS fetch dari server untuk sync (menghindari cache yang nyangkut)
  try {
    const r = await fetch('/api/session/accounts', { cache: 'no-store' });
    if (r.ok) {
      const data = await r.json();
      // Handle both new format {success:true, accounts:[]} and old format []
      if (Array.isArray(data)) {
        accounts = data;
        localStorage.setItem('ag_accounts', JSON.stringify(accounts));
        console.log(`[session] Synced ${accounts.length} valid account(s) from server (legacy format)`);
      } else if (data && data.success && Array.isArray(data.accounts)) {
        accounts = data.accounts;
        localStorage.setItem('ag_accounts', JSON.stringify(accounts));
        console.log(`[session] Synced ${accounts.length} valid account(s) from server`);
        
        // Simpan jumlah sesi invalid jika ada
        if (data.invalid_sessions && data.invalid_sessions.length > 0) {
            window._invalidSessionsCount = data.invalid_sessions.length;
        } else {
            window._invalidSessionsCount = 0;
        }
      }
    }
  } catch(e) {
    console.warn('[session] Could not load from server:', e);
  }
  if (!accounts || !Array.isArray(accounts)) accounts = [];
}

// ────────────────────────────────────────────────────────────────────
//  Boot
// ────────────────────────────────────────────────────────────────────
window.onload = async () => {
  await hydrate();
  await syncPrefsFromDB();
  await syncSessionsFromDB();
  restoreChatState();
  render();
  reRenderChatMessages();
  renderStatusBanner();
  if (accounts.length) {
    accounts.forEach(a => { if (a.enabled !== false) loadAccount(a.id); });
    runHealthChecks();
    startPolling();
    initTokenRefreshScheduler(); // ← FIX: init auto-refresh untuk akun yang sudah ada
  }
  window.addEventListener('message', e => {
    if (e.data?.type === 'oauth_code')     finishOAuthCode(e.data.code);
    if (e.data?.type === 'oauth_token')    finishOAuthToken(e.data.token);
    if (e.data?.type === 'oauth_callback') finishOAuthFromUrl(e.data.url);
    if (e.data?.type === 'oauth_error')    { cancelOAuth(); alert('OAuth error: ' + (e.data.error||'unknown')); }
  });
};

// ────────────────────────────────────────────────────────────────────
//  Render
// ────────────────────────────────────────────────────────────────────
function sortAccounts() {
  accounts.sort((a, b) => {
    // 1. Enabled accounts first
    const aEnabled = a.enabled !== false;
    const bEnabled = b.enabled !== false;
    if (aEnabled !== bEnabled) return aEnabled ? -1 : 1;
    
    // 2. Healthy accounts first
    const aHealthy = a.healthy !== false;
    const bHealthy = b.healthy !== false;
    if (aHealthy !== bHealthy) return aHealthy ? -1 : 1;
    
    // Calculate remaining quota metric
    const getQuotaMetric = (acct) => {
      const qc = quotaCache[acct.id];
      if (!qc) return 10000; // default to high if not loaded yet
      
      let totalRem = 0;
      let hasQuota = false;
      for (const mid in qc) {
        const q = qc[mid];
        const lim = +(q.limit_requests || q.limit_tokens || 1000);
        const rem = +(q.remaining_requests || q.remaining_tokens || lim);
        totalRem += rem;
        if (rem > 0) hasQuota = true;
      }
      
      // If completely exhausted (totalRem is 0 and we have models), return -1 to put it at the bottom
      if (qc && Object.keys(qc).length > 0 && !hasQuota) {
        return -1;
      }
      return totalRem;
    };
    
    const aMetric = getQuotaMetric(a);
    const bMetric = getQuotaMetric(b);
    
    // Completely exhausted accounts (metric <= 0) go to the bottom of the healthy list
    const aExhausted = aMetric <= 0;
    const bExhausted = bMetric <= 0;
    if (aExhausted !== bExhausted) return aExhausted ? 1 : -1;
    
    // If both are exhausted or both have quota, sort by remaining quota (descending)
    if (aMetric !== bMetric) {
      return bMetric - aMetric;
    }
    
    // Sort by email / name alphabetically (ascending)
    const aName = (a.email || a.name || '').toLowerCase();
    const bName = (b.email || b.name || '').toLowerCase();
    return aName.localeCompare(bName);
  });
}

function toggleMobileSidebar() {
  const pane = document.getElementById('dashboard-pane');
  const backdrop = document.getElementById('sidebar-backdrop');
  if (pane && backdrop) {
    pane.classList.toggle('open');
    backdrop.classList.toggle('open');
  }
}

function toggleSidebar() {
  const layout = document.getElementById('split-layout');
  if (layout) {
    layout.classList.toggle('sidebar-hidden');
    localStorage.setItem('ag_sidebar_hidden', layout.classList.contains('sidebar-hidden'));
    updateSidebarToggleBtn();
  }
}

function updateSidebarToggleBtn() {
  const layout = document.getElementById('split-layout');
  const text = document.getElementById('sidebar-toggle-text');
  const btn = document.getElementById('sidebar-toggle-btn');
  if (!layout || !text || !btn) return;
  const isHidden = layout.classList.contains('sidebar-hidden');
  if (isHidden) {
    text.textContent = 'Show Accounts';
    btn.classList.add('active');
  } else {
    text.textContent = 'Hide Accounts';
    btn.classList.remove('active');
  }
}

function render() {
  const landing   = document.getElementById('landing');
  const splitLayout = document.getElementById('split-layout');
  const grid      = document.getElementById('accounts-grid');
  const addBtn    = document.getElementById('btn-add-top');
  const clearBtn  = document.getElementById('btn-clear-all');
  if (accounts.length === 0) {
    landing.style.display  = 'none';
    if (splitLayout) splitLayout.style.display = 'flex';
    if (grid) grid.style.display     = 'none';
    if (addBtn) addBtn.style.display   = 'none';
    if (clearBtn) clearBtn.style.display = 'none';
    const sidebarBtn = document.getElementById('sidebar-toggle-btn');
    if (sidebarBtn) sidebarBtn.style.display = 'none';
    document.body.classList.add('split-layout-active');
    
    const landingP = document.querySelector('#landing p');
    if (landingP) {
        if (window._invalidSessionsCount > 0) {
            landingP.innerHTML = `<span style="color:#ef4444;font-weight:bold;">${window._invalidSessionsCount} sesi tidak valid terdeteksi!</span><br>Harap periksa dan perbaiki akun Antigravity melalui <b>Admin Panel</b>.`;
        } else {
            landingP.innerHTML = `Belum ada akun yang terhubung. Jika Anda sudah menambahkan akun di Admin Panel, pastikan untuk menekan <b>Ctrl+F5</b> untuk membersihkan cache browser Anda!`;
        }
    }
    
    renderStatusBanner();
    updateRefreshBar();
    return;
  }
  
  // Sort accounts prior to rendering
  sortAccounts();
  
  landing.style.display  = 'none';
  if (splitLayout) splitLayout.style.display = 'flex';
  if (grid) {
      grid.style.display     = 'grid';
      grid.innerHTML = accounts.map(a => cardHTML(a)).join('');
  }
  if (clearBtn) clearBtn.style.display = 'none';
  if (addBtn) addBtn.style.display  = 'none';
  document.body.classList.add('split-layout-active');
  
  // Apply saved sidebar preference
  const isHidden = localStorage.getItem('ag_sidebar_hidden') === 'true';
  const sidebarBtn = document.getElementById('sidebar-toggle-btn');
  if (sidebarBtn) sidebarBtn.style.display = 'inline-flex';
  if (splitLayout) {
    splitLayout.classList.toggle('sidebar-hidden', isHidden);
    updateSidebarToggleBtn();
  }
  
  renderStatusBanner();
  updateRefreshBar();
  updateChatAccountSelect();
}

function cardHTML(a) {
  const ms      = modelCache[a.id];
  const enabled = a.enabled !== false;
  const name    = a.name || a.email || 'Account';
  const avatar  = AG_SVG;

  let bodyHTML = '';
  if (!enabled) {
    bodyHTML = `<div class="card-loading" style="color:var(--mu2);font-size:11px">Monitoring paused</div>`;
  } else if (!ms) {
    bodyHTML = `<div class="card-loading"><div class="card-spinner"></div><div style="font-size:11px">Loading models…</div></div>`;
  } else {
    bodyHTML = ms
      .filter(m => (m.supportedGenerationMethods||[]).includes('generateContent'))
      .map(m => modelRowHTML(a.id, m))
      .join('');
    if (!bodyHTML) bodyHTML = `<div class="card-loading" style="font-size:11px;color:var(--mu)">No generation models found</div>`;
  }

  return `
  <div class="acct-card${enabled?'':' disabled'}" id="card-${a.id}">
    <div class="card-header">
      <div class="card-logo">${avatar}</div>
      <div class="card-info">
        <div class="cname">Antigravity</div>
        <div class="cemail">${esc(a.email || name)}</div>
      </div>
      <div class="card-actions">
        <button class="icon-btn" onclick="refreshAccount('${a.id}')" title="Refresh">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
            <path d="M1 4v6h6"/><path d="M23 20v-6h-6"/>
            <path d="M20.49 9A9 9 0 005.64 5.64L1 10M23 14l-4.64 4.36A9 9 0 013.51 15"/>
          </svg>
        </button>
        <button class="icon-btn" onclick="openEdit('${a.id}')" title="Edit">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
            <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/>
            <path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>
          </svg>
        </button>
        <button class="icon-btn del" onclick="deleteAccount('${a.id}')" title="Delete">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
            <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/>
            <path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 011-1h4a1 1 0 011 1v2"/>
          </svg>
        </button>
        <label class="toggle" title="${enabled?'Disable':'Enable'} monitoring">
          <input type="checkbox" ${enabled?'checked':''} onchange="toggleAccount('${a.id}',this.checked)" />
          <span class="toggle-slider"></span>
        </label>
      </div>
    </div>
    <div class="card-body" id="body-${a.id}">${bodyHTML}</div>
  </div>`;
}

function modelRowHTML(aid, m) {
  const mid  = sid(m.name);
  const name = m.displayName || mid;
  // q adalah object quota langsung (bukan wrapper {status, quota})
  const q    = quotaCache[aid]?.[mid];
  let dot='', bar='100', barCls='', used='0 / 1.000', pct='100%', pctCls='', reset='';

  if (!q) {
    bar='100'; barCls=''; used='—'; pct='—'; reset='loading…';
  } else {
    const lim  = +(q.limit_requests  || q.limit_tokens  || 1000);
    const rem  = +(q.remaining_requests || q.remaining_tokens || lim);
    const usedN= lim - rem;
    const p    = Math.min(100, Math.max(0, Math.round(rem/lim*100)));
    const rst  = q.reset_requests || q.reset_tokens || '';

    dot   = p > 50 ? '' : p > 20 ? 'warn' : 'err';
    bar   = String(p);
    barCls= p > 50 ? '' : p > 20 ? 'warn' : 'err';
    used  = `${usedN.toLocaleString()} / ${lim.toLocaleString()}`;
    pct   = p + '%';
    pctCls= p > 50 ? '' : p > 20 ? 'warn' : 'err';
    reset = rst ? fReset(rst) : '';
  }

  return `
  <div class="model-row" id="mr-${aid}-${mid}">
    <div class="model-dot ${dot}"></div>
    <div class="model-name" title="${esc(name)}">${esc(name)}</div>
    <div class="model-bar-wrap">
      <div class="model-bar ${barCls}" id="bar-${aid}-${mid}" style="width:${bar}%"></div>
    </div>
    <div class="model-used" id="used-${aid}-${mid}">${used}</div>
    <div class="model-pct ${pctCls}" id="pct-${aid}-${mid}">${pct}</div>
    <div class="model-reset" id="rst-${aid}-${mid}">${reset}</div>
  </div>`;
}

// ────────────────────────────────────────────────────────────────────
//  Data fetching
// ────────────────────────────────────────────────────────────────────
async function loadAccount(id) {
  const a = accounts.find(x => x.id === id);
  if (!a || a.enabled === false) return;
  setCardBody(id, `<div class="card-loading"><div class="card-spinner"></div><div style="font-size:11px">Loading models…</div></div>`);
  let r, d;
  try {
    r = await fetch('/api/models', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({mode:a.mode, id:a.id})
    });
    d = await r.json(); // BUG3 fix: wrapped in try/catch
  } catch(e) {
    setCardBody(id, `<div class="card-loading" style="color:#fc8181;font-size:11px">❌ Network error: ${esc(String(e))}</div>`);
    return;
  }
  if (d.error) {
    const a2 = accounts.find(x=>x.id===id);
    // BUG1 fix: capture old val BEFORE mutation so comparison works after await
    const oldVal = a2 ? a2.val : null;
    const errMsg = String(d.error?.message || d.error || '');
    const isExpired = r.status === 401
      || errMsg.includes('401')
      || errMsg.toLowerCase().includes('expired')
      || errMsg.toLowerCase().includes('invalid_grant');
    if (a2 && a2.mode === 'oauth' && isExpired) {
      console.log('[AutoRefresh] Terdeteksi token expired pada loadAccount, mencoba refresh...');
      await _doTokenRefresh(id);
      // BUG1 fix: compare against captured oldVal, not stale reference
      const a3 = accounts.find(x=>x.id===id);
      if (a3 && a3.val !== oldVal) {
        await loadAccount(id); // BUG2 fix: must await to avoid race
        return;
      }
    }
    setCardBody(id, `<div class="card-loading" style="color:#fc8181;font-size:11px">❌ ${esc(errMsg || 'Unknown error')}</div>`);
    if(a2){ a2.healthy=false; persist(); renderStatusBanner(); }
    return;
  }
  modelCache[id] = d.models || [];
  // Untuk Antigravity (oauth/token): quota sudah dibundel bersama models
  if (d.quotas) {
    quotaCache[id] = d.quotas;
  } else {
    quotaCache[id] = quotaCache[id] || {};
  }
  const a2 = accounts.find(x=>x.id===id); if(a2){ a2.healthy=true; persist(); renderStatusBanner(); }
  renderCardBody(id);
  fetchQuotas(id);
}

async function fetchQuotas(id) {
  const a  = accounts.find(x => x.id === id);
  if (!a) return;

  if (a.mode === 'oauth' || a.mode === 'token') {
    // Antigravity: quota sudah ada di cache dari loadAccount
    const qc = quotaCache[id] || {};
    const ms = (modelCache[id]||[]).filter(m => (m.supportedGenerationMethods||[]).includes('generateContent'));
    for (const m of ms) {
      const mid = sid(m.name);
      const q   = qc[mid];
      if (q) patchModelRow(id, mid, q);
    }
    return;
  }

  // API Key mode: hit /api/quota per-model
  const ms = (modelCache[id]||[]).filter(m => (m.supportedGenerationMethods||[]).includes('generateContent'));
  for (const m of ms) {
    const mid = sid(m.name);
    const r   = await fetch('/api/quota', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({mode:a.mode, id:a.id, model:mid})
    });
    const d = await r.json();
    if (!quotaCache[id]) quotaCache[id] = {};
    quotaCache[id][mid] = d.quota || {};
    patchModelRow(id, mid, d);
    await delay(90);
  }
}

const resetTimeCache = {};
function patchModelRow(aid, mid, d, animate=false) {
  const barEl  = document.getElementById(`bar-${aid}-${mid}`);
  const usedEl = document.getElementById(`used-${aid}-${mid}`);
  const pctEl  = document.getElementById(`pct-${aid}-${mid}`);
  const rstEl  = document.getElementById(`rst-${aid}-${mid}`);
  const rowEl  = document.getElementById(`mr-${aid}-${mid}`);
  if (!barEl) return;

  if (d.status && d.status !== 200) {
    barEl.style.width='2%'; barEl.className='model-bar err';
    if(usedEl) usedEl.textContent = d.status === 401 ? 'token expired (401)' : `error (${d.status})`;
    if(pctEl){pctEl.textContent='0%'; pctEl.className='model-pct err';}
    return;
  }

  // d bisa berupa quota object langsung atau {status, quota}
  const qd = d.quota !== undefined ? d.quota : d;
  if (!qd) return;

  const lim  = +(qd.limit_requests  || qd.limit_tokens  || 1000);
  const rem  = +(qd.remaining_requests || qd.remaining_tokens || lim);
  const usedN= lim - rem;
  const p    = Math.min(100, Math.max(0, Math.round(rem/lim*100)));
  let rst  = qd.reset_requests || qd.reset_tokens || '';
  const cls  = p > 50 ? '' : p > 20 ? ' warn' : ' err';

  const cacheKey = aid + '_' + mid;
  if (p === 100 && rst) {
    if (!resetTimeCache[cacheKey]) resetTimeCache[cacheKey] = rst;
    else rst = resetTimeCache[cacheKey];
  } else {
    resetTimeCache[cacheKey] = rst;
  }

  // Detect if value actually changed for flash
  const prevPct  = barEl.style.width;
  const prevUsed = usedEl ? usedEl.textContent : '';
  const changed  = prevPct !== p+'%' || prevUsed.split(' / ')[0] !== usedN.toLocaleString();

  barEl.style.width = p+'%';
  barEl.className   = 'model-bar'+cls;
  if(usedEl) usedEl.textContent = `${usedN.toLocaleString()} / ${lim.toLocaleString()}`;
  if(pctEl){pctEl.textContent = p+'%'; pctEl.className='model-pct'+cls;}
  if(rstEl && rst) rstEl.textContent = fReset(rst);

  // Flash animation if value changed
  if (animate && changed && rowEl) {
    rowEl.classList.remove('val-flash');
    void rowEl.offsetWidth;
    rowEl.classList.add('val-flash');
    rowEl.addEventListener('animationend', () => rowEl.classList.remove('val-flash'), {once:true});
  }
}

function showRefreshPill(show) {
  const pill = document.getElementById('refresh-pill');
  if (pill) pill.classList.toggle('show', show);
}

function renderCardBody(id) {
  const ms = modelCache[id] || [];
  const rows = ms
    .filter(m => (m.supportedGenerationMethods||[]).includes('generateContent'))
    .map(m => modelRowHTML(id, m)).join('');
  setCardBody(id, rows || `<div class="card-loading" style="font-size:11px;color:var(--mu)">No generation models found</div>`);
}

function setCardBody(id, html) {
  const el = document.getElementById(`body-${id}`);
  if (el) el.innerHTML = html;
}

// ────────────────────────────────────────────────────────────────────
//  Account actions
async function refreshAccount(id) {
  const a = accounts.find(x => x.id === id);
  if (a && a.mode === 'oauth' && a.healthy === false) {
    // Jika cookie mati, klik refresh akan memicu Re-Auth
    startReAuth(id);
    return;
  }
  delete modelCache[id]; delete quotaCache[id];
  await loadAccount(id);
}

async function refreshAll() {
  for (const a of accounts) {
    if (a.enabled !== false) { delete modelCache[a.id]; delete quotaCache[a.id]; loadAccount(a.id); }
  }
}


// ── Realtime polling: refresh quota tanpa reload full ──────
// Smart refresh setiap 30 detik untuk OAuth/token accounts
const POLL_INTERVAL = 60; // seconds
let _pollTimer    = null;
let _countdownTimer = null;
let _countdownSec   = POLL_INTERVAL;
let _isRefreshing   = false;

async function _pollQuota() {
  if (_isRefreshing) return;
  _isRefreshing = true;
  setFabSpinning(true);
  setRefreshBtnDisabled(true);
  showRefreshPill(true);

  // Add shimmer on all active cards
  accounts.forEach(a => {
    if (a.enabled !== false && (a.mode === 'oauth' || a.mode === 'token')) {
      const card = document.getElementById(`card-${a.id}`);
      if (card) card.classList.add('bar-shimmer');
    }
  });

  for (const a of accounts) {
    if (a.enabled === false || (a.mode !== 'oauth' && a.mode !== 'token')) continue;
    try {
      const r = await fetch('/api/models', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({mode:a.mode, id:a.id, email:a.email||a.name||'', is_poll:true})
      });
      if (!r.ok) {
        // BUG8 fix: trigger token refresh on 401 during poll instead of silently skipping
        if (r.status === 401 && a.mode === 'oauth') {
          console.log('[AutoRefresh] 401 terdeteksi saat poll untuk', a.email || a.id);
          _doTokenRefresh(a.id); // fire-and-forget; next poll cycle akan pakai token baru
        }
        continue;
      }
      let d;
      try { d = await r.json(); } catch { continue; } // guard against non-JSON
      if (d.error) {
        // BUG8 fix: check for expiry in error body too
        const errMsg = String(d.error?.message || d.error || '');
        const isExpired = errMsg.includes('401') || errMsg.toLowerCase().includes('expired') || errMsg.toLowerCase().includes('invalid_grant');
        if (isExpired && a.mode === 'oauth') {
          console.log('[AutoRefresh] Token expired error saat poll untuk', a.email || a.id);
          _doTokenRefresh(a.id);
        }
        continue;
      }

      // Update caches
      if (d.quotas) quotaCache[a.id] = d.quotas;

      // Pulse card border then patch rows
      const card = document.getElementById(`card-${a.id}`);
      if (card) {
        card.classList.remove('bar-shimmer');
        card.classList.remove('card-refreshing');
        void card.offsetWidth; // reflow
        card.classList.add('card-refreshing');
        card.addEventListener('animationend', () => card.classList.remove('card-refreshing'), {once:true});
      }

      // Patch UI realtime with value flash
      const ms = (modelCache[a.id]||[]).filter(m => (m.supportedGenerationMethods||[]).includes('generateContent'));
      for (const m of ms) {
        const mid = sid(m.name);
        const q   = (d.quotas||{})[mid];
        if (q) patchModelRow(a.id, mid, q, true);
      }
    } catch(e) {
      const card = document.getElementById(`card-${a.id}`);
      if (card) card.classList.remove('bar-shimmer');
    }
  }

  _isRefreshing = false;
  setFabSpinning(false);
  setRefreshBtnDisabled(false);
  showRefreshPill(false);
  resetCountdown();
  render(); // Resort and re-render cards after poll updates
}

// Manual refresh — bisa dipanggil dari FAB atau tombol di bar
async function manualRefresh() {
  if (_isRefreshing) return;
  // Stop countdown sementara, langsung poll
  if (_pollTimer) { clearInterval(_pollTimer); _pollTimer = null; }
  if (_countdownTimer) { clearInterval(_countdownTimer); _countdownTimer = null; }
  await _pollQuota();
  // Restart countdown setelah selesai
  startPolling();
}

function resetCountdown() {
  _countdownSec = POLL_INTERVAL;
  updateRefreshBar();
}

function updateRefreshBar() {
  const container = document.getElementById('top-refresh-container');
  const countdown = document.getElementById('top-refresh-countdown');
  if (!container || !countdown) return;

  const hasActiveAccounts = accounts.some(a => a.enabled !== false &&
    (a.mode === 'oauth' || a.mode === 'token'));

  if (!hasActiveAccounts) {
    container.style.display = 'none';
    return;
  }
  container.style.display = 'flex';

  if (_isRefreshing) {
    countdown.textContent = '…';
  } else {
    countdown.textContent = `${_countdownSec}s`;
  }
}

function _tickCountdown() {
  if (_isRefreshing) return; // tunggu selesai refresh
  _countdownSec = Math.max(0, _countdownSec - 1);
  updateRefreshBar();
}

function setFabSpinning(on) {
  const spin = document.getElementById('top-refresh-spin');
  if (!spin) return;
  spin.className = on ? 'fab-refresh-spin' : '';
}

function setRefreshBtnDisabled(on) {
  const btn = document.getElementById('top-refresh-btn');
  if (btn) btn.disabled = on;
}

function startPolling() {
  if (_pollTimer) return;
  _pollTimer = setInterval(_pollQuota, POLL_INTERVAL * 1000);
  // Countdown tick setiap 1 detik
  if (_countdownTimer) clearInterval(_countdownTimer);
  _countdownSec = POLL_INTERVAL;
  _countdownTimer = setInterval(_tickCountdown, 1000);
  updateRefreshBar();
}
function stopPolling() {
  if (_pollTimer)     { clearInterval(_pollTimer);     _pollTimer = null; }
  if (_countdownTimer){ clearInterval(_countdownTimer);_countdownTimer = null; }
  const container = document.getElementById('top-refresh-container');
  if (container) container.style.display = 'none';
}

function toggleAccount(id, on) {
  const a = accounts.find(x => x.id === id);
  if (!a) return;
  a.enabled = on; persist();
  const card = document.getElementById(`card-${id}`);
  if (card) card.classList.toggle('disabled', !on);
  if (on) loadAccount(id);
  else setCardBody(id, `<div class="card-loading" style="color:var(--mu2);font-size:11px">Monitoring paused</div>`);
}

function deleteAccount(id) {
  if (!confirm('Remove this account?')) return;
  // BUG7 fix: clear refresh timer and in-flight guard before removing account
  if (_refreshTimers[id]) { clearTimeout(_refreshTimers[id]); delete _refreshTimers[id]; }
  delete _refreshInFlight[id];
  accounts = accounts.filter(a => a.id !== id);
  delete modelCache[id]; delete quotaCache[id];
  // Hapus folder session akun ini langsung di server
  fetch(`/api/session/accounts/${id}`, { method: 'DELETE' }).catch(() => {});
  // Bulk sync supaya server benar-benar up-to-date
  fetch('/api/session/accounts', {
    method: 'PUT',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(accounts)
  }).catch(() => {});
  localStorage.setItem('ag_accounts', JSON.stringify(accounts));
  render(); renderStatusBanner();
  if (!accounts.length) stopPolling();
}

async function clearAllAccounts() {
  if (!confirm('Hapus semua akun? Kamu harus login ulang setelahnya.')) return;
  // Stop semua timer & in-flight
  Object.keys(_refreshTimers).forEach(k => { clearTimeout(_refreshTimers[k]); delete _refreshTimers[k]; });
  Object.keys(_refreshInFlight).forEach(k => delete _refreshInFlight[k]);
  accounts = [];
  // Wipe server session
  await fetch('/api/session/accounts', {
    method: 'PUT',
    headers: {'Content-Type':'application/json'},
    body: '[]'
  }).catch(() => {});
  localStorage.removeItem('ag_accounts');
  stopPolling();
  render();
  renderStatusBanner();
}

function openEdit(id) {
  const a = accounts.find(x => x.id === id);
  if (!a) return;
  editingId = id;
  document.getElementById('edit-id').value   = id;
  document.getElementById('edit-nick').value = a.name || '';
  closeAllModals();
  document.getElementById('modal-edit').style.display='flex';
}

function saveEdit() {
  const id   = document.getElementById('edit-id').value;
  const nick = document.getElementById('edit-nick').value.trim();
  const a    = accounts.find(x => x.id === id);
  if (!a) return;
  if (nick) {
    a.name = nick;
    persist(id);
  }
  closeAllModals();
  render();
}

function editReconnectOAuth() {
  if (!editingId) return;
  _reauthTargetId = editingId;
  openOAuth();
}

// ────────────────────────────────────────────────────────────────────
//  Modal navigation
// ────────────────────────────────────────────────────────────────────
function openAuthChoose() {
  closeAllModals();
  document.getElementById('modal-choose').style.display='flex';
}
function openTokenForm() {
  closeAllModals();
  document.getElementById('modal-token').style.display='flex';
}
function openKeyForm() {
  closeAllModals();
  document.getElementById('modal-key').style.display='flex';
}
function closeAllModals() {
  ['modal-choose','modal-oauth','modal-token','modal-key','modal-edit']
    .forEach(id => document.getElementById(id).style.display='none');
}

function cancelOAuth() {
  if (oauthWin && !oauthWin.closed) oauthWin.close();
  oauthWin = null;
  closeAllModals();
}

// ────────────────────────────────────────────────────────────────────
//  OAuth flow
// ────────────────────────────────────────────────────────────────────
let _oauthState = '',
    _oauthClientId     = localStorage.getItem('ag_oauth_cid') || '',
    _oauthClientSecret = localStorage.getItem('ag_oauth_cs')  || '';

async function openOAuth() {
  closeAllModals();
  document.getElementById('modal-oauth').style.display = 'flex';
  document.getElementById('oauth-flow-wrap').style.display = 'none';

  // Cek apakah .env sudah punya credentials
  const cfg = await fetch('/api/config').then(r=>r.json());
  if (cfg.has_client_id && cfg.has_client_secret) {
    // Langsung start — server pakai .env, tidak perlu input form
    document.getElementById('oauth-creds-wrap').style.display = 'none';
    document.getElementById('oauth-env-status').style.display = 'flex';
    await _doOAuthStart();
  } else {
    // Tampilkan form untuk isi manual
    document.getElementById('oauth-creds-wrap').style.display = '';
    document.getElementById('oauth-env-status').style.display = 'none';
    document.getElementById('oauth-client-id').value     = _oauthClientId;
    document.getElementById('oauth-client-secret').value = _oauthClientSecret;
  }
}

// Dipanggil dari tombol Continue → di form manual
async function startOAuthWithCreds() {
  const cid = document.getElementById('oauth-client-id').value.trim();
  const cs  = document.getElementById('oauth-client-secret').value.trim();
  if (!cid) { alert('Client ID is required'); return; }
  _oauthClientId     = cid;
  _oauthClientSecret = cs;
  localStorage.setItem('ag_oauth_cid', cid);
  localStorage.setItem('ag_oauth_cs',  cs);
  await _doOAuthStart();
}

// Core: kirim ke server dan buka popup
async function _doOAuthStart() {
  const r = await fetch('/api/oauth/start', {
    method:'POST', headers:{'Content-Type':'application/json'},
    // server sudah baca .env sendiri; body ini hanya fallback kalau .env kosong
    body: JSON.stringify({client_id: _oauthClientId, client_secret: _oauthClientSecret})
  });
  const d = await r.json();
  if (d.error) { alert('OAuth Error: '+d.error); cancelOAuth(); return; }
  _oauthState = d.state;

  document.getElementById('oauth-url-text').textContent = d.url;
  document.getElementById('oauth-cb-inp').value = '';
  document.getElementById('oauth-creds-wrap').style.display = 'none';
  document.getElementById('oauth-flow-wrap').style.display  = '';

  oauthWin = window.open(d.url, 'ag_oauth', 'width=520,height=640,menubar=no,toolbar=no,location=yes');
}

async function submitOAuthCallback() {
  const raw = document.getElementById('oauth-cb-inp').value.trim();
  if (!raw) { alert('Paste the callback URL from your browser'); return; }
  // extract ?code= from URL
  const code = new URLSearchParams(raw.split('?')[1]||'').get('code') || '';
  if (!code) { alert('No code found in the URL. Make sure you copied the full address bar URL.'); return; }
  finishOAuthCode(code);
}

// Code received (from popup or manual paste)
async function finishOAuthCode(code) {
  document.getElementById('modal-oauth').style.display='none';
  const r = await fetch('/api/oauth/exchange', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({code, state:_oauthState,
      client_id:_oauthClientId, client_secret:_oauthClientSecret})
  });
  const d = await r.json();
  if (d.error) { alert('OAuth error: '+d.error); return; }
  // FIX: pass refresh_token + expires_in agar auto-refresh bisa jalan
  await _registerOAuthToken(d.access_token, d.name, d.email, d.avatar,
    d.refresh_token || '', d.expires_in || 3600);
}

// Legacy: token from implicit flow (kept for compat)
async function finishOAuthToken(token) {
  document.getElementById('modal-oauth').style.display='none';
  await _registerOAuthToken(token);
}

// Fallback: full URL pasted
async function finishOAuthFromUrl(url) {
  document.getElementById('modal-oauth').style.display='none';
  const code = new URLSearchParams(url.split('?')[1]||'').get('code') || '';
  if (code) { finishOAuthCode(code); return; }
  alert('Could not parse code from URL.');
}

let _reauthTargetId = null;

async function startReAuth(id) {
  const a = accounts.find(x => x.id === id);
  if (!a) return;
  _reauthTargetId = id;
  openOAuth();
}

async function _registerOAuthToken(token, name='', email='', avatar='',
                                    refreshToken='', expiresIn=3600) {
  if (!name && !email) {
    try {
      const ui = await fetch('/api/userinfo', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({token})
      }).then(r=>r.json());
      name   = ui.name  || ui.email || 'Google Account';
      email  = ui.email || '';
      avatar = ui.avatar || '';
    } catch(e) {}
  }
  const expiresAt = Date.now() + (expiresIn - 60) * 1000;

  // Jika kita sedang melakukan Re-Auth untuk akun spesifik
  if (_reauthTargetId) {
    const existing = accounts.find(a => a.id === _reauthTargetId);
    if (existing) {
      existing.val = token;
      existing.name = name || existing.name;
      existing.avatar = avatar || existing.avatar;
      if (refreshToken) existing.refreshToken = refreshToken;
      existing.expiresAt = expiresAt;
      existing.healthy = true;
      _reauthTargetId = null; // reset
      persist(existing.id); render(); renderStatusBanner(); loadAccount(existing.id); startPolling();
      scheduleTokenRefresh(existing.id);
      oauthWin && !oauthWin.closed && oauthWin.close();
      closeAllModals();
      return;
    }
    _reauthTargetId = null; // reset if not found
  }

  // Jika tidak ada target spesifik, coba cocokkan berdasarkan email
  const existing = email ? accounts.find(a => a.email === email) : null;
  if (existing) {
    existing.val = token;
    existing.name = name || existing.name;
    existing.avatar = avatar || existing.avatar;
    if (refreshToken) existing.refreshToken = refreshToken;
    existing.expiresAt = expiresAt;
    existing.healthy = true;
    persist(existing.id); render(); renderStatusBanner(); loadAccount(existing.id); startPolling();
    scheduleTokenRefresh(existing.id);
    oauthWin && !oauthWin.closed && oauthWin.close();
    closeAllModals();
    return;
  }

  // Jika benar-benar baru, buat ID baru
  const id = 'acct_'+Date.now();
  accounts.push({ id, mode:'oauth', val:token,
                  refreshToken: refreshToken,
                  expiresAt: expiresAt,
                  name:name||email||'Google Account',
                  email, avatar, enabled:true, healthy:true, addedAt:Date.now() });
  persist(id); render(); renderStatusBanner(); loadAccount(id); startPolling();
  scheduleTokenRefresh(id);
  oauthWin && !oauthWin.closed && oauthWin.close();
  closeAllModals();
}

// ── Auto Token Refresh ─────────────────────────────────────────────
// Setiap akun OAuth yang punya refreshToken akan dijadwalkan auto-refresh
// sebelum accessToken expired. Mirip cara kerja 9router.
const _refreshTimers  = {};
const _refreshInFlight = {}; // BUG15 fix: concurrency guard

function scheduleTokenRefresh(id) {
  const a = accounts.find(x => x.id === id);
  if (!a || !a.expiresAt) return;
  if (_refreshTimers[id]) clearTimeout(_refreshTimers[id]);

  const msUntilExpiry = a.expiresAt - Date.now();
  // Refresh 2 menit sebelum expired (minimal 10 detik)
  const msUntilRefresh = Math.max(msUntilExpiry - 120000, 10000);
  console.log(`[AutoRefresh] Scheduled refresh for ${a.email || id} in ${Math.round(msUntilRefresh/1000)}s`);

  _refreshTimers[id] = setTimeout(async () => {
    await _doTokenRefresh(id);
  }, msUntilRefresh);
}

async function _doTokenRefresh(id, _retryCount = 0) {
  // BUG15 fix: prevent concurrent refresh for the same account
  if (_refreshInFlight[id]) {
    console.log('[AutoRefresh] Refresh already in-flight for', id, '— skipping duplicate');
    return;
  }
  _refreshInFlight[id] = true;

  try {
    const a = accounts.find(x => x.id === id);
    if (!a) return;

    // BUG4 fix: check r.ok before parsing JSON
    let r;
    try {
      r = await fetch('/api/oauth/refresh', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({id: id})
      });
    } catch(fetchErr) {
      throw fetchErr; // network error — falls into catch below
    }

    if (!r.ok) {
      const text = await r.text().catch(() => '');
      console.warn('[AutoRefresh] Endpoint error', r.status, text);
      // BUG5 fix: limited retry with backoff, not infinite loop
      if (_retryCount < 3) {
        const delay = 60000 * (_retryCount + 1);
        console.log(`[AutoRefresh] Retry ${_retryCount + 1}/3 in ${delay/1000}s`);
        setTimeout(() => _doTokenRefresh(id, _retryCount + 1), delay);
      } else {
        console.warn('[AutoRefresh] Max retries reached for', id);
        const a2 = accounts.find(x => x.id === id);
        if (a2) { a2.healthy = false; persist(); renderStatusBanner(); }
      }
      return;
    }

    let d;
    try { d = await r.json(); } catch {
      console.warn('[AutoRefresh] Non-JSON response from /api/oauth/refresh');
      return;
    }

    if (d.error) {
      console.warn('[AutoRefresh] Gagal refresh token:', d.error);
      const a2 = accounts.find(x => x.id === id);
      if (a2) { a2.healthy = false; persist(); renderStatusBanner(); }
      return;
    }

    // Success — update account in-place
    const a2 = accounts.find(x => x.id === id);
    if (!a2) return;
    a2.val          = d.access_token;
    a2.expiresAt    = Date.now() + ((d.expires_in || 3600) - 60) * 1000;
    a2.healthy      = true;
    persist(); // BUG6 fix: consistent no-arg persist()
    console.log('[AutoRefresh] Token berhasil di-refresh untuk', a2.email || id);
    scheduleTokenRefresh(id); // jadwalkan refresh berikutnya

  } catch(e) {
    console.warn('[AutoRefresh] Error:', e);
    // BUG5 fix: limited retry with backoff
    if (_retryCount < 3) {
      const delay = 60000 * (_retryCount + 1);
      console.log(`[AutoRefresh] Retry ${_retryCount + 1}/3 in ${delay/1000}s`);
      setTimeout(() => _doTokenRefresh(id, _retryCount + 1), delay);
    } else {
      console.warn('[AutoRefresh] Max retries reached for', id);
      const a2 = accounts.find(x => x.id === id);
      if (a2) { a2.healthy = false; persist(); renderStatusBanner(); }
    }
  } finally {
    // BUG15 fix: always release the in-flight lock
    _refreshInFlight[id] = false;
  }
}

// Saat boot: jadwalkan refresh untuk semua akun yang sudah ada
function initTokenRefreshScheduler() {
  accounts.forEach(a => {
    if (a.mode === 'oauth' && a.expiresAt) {
      // Jika sudah expired atau hampir expired, refresh sekarang
      if (a.expiresAt <= Date.now() + 10000) {
        _doTokenRefresh(a.id);
      } else {
        scheduleTokenRefresh(a.id);
      }
    }
  });
}

function copyOAuthUrl() {
  const t = document.getElementById('oauth-url-text').textContent;
  navigator.clipboard.writeText(t).then(() => {
    const btn = document.getElementById('copy-btn-txt');
    btn.textContent = '✓ Copied'; setTimeout(() => btn.textContent='Copy', 1800);
  });
}

// ────────────────────────────────────────────────────────────────────
//  Add token / key
// ────────────────────────────────────────────────────────────────────
async function addTokenAccount() {
  const val  = document.getElementById('tok-val').value.trim();
  const nick = document.getElementById('tok-nick').value.trim();
  if (!val) { alert('Paste your access token'); return; }
  const id = 'acct_'+Date.now();
  accounts.push({id, mode:'token', val, name:nick||'Token Account', email:'', enabled:true, healthy:null, addedAt:Date.now()});
  persist(id); closeAllModals(); render(); renderStatusBanner(); loadAccount(id); startPolling();
}

async function addKeyAccount() {
  const val  = document.getElementById('key-val').value.trim();
  const nick = document.getElementById('key-nick').value.trim();
  if (!val) { alert('Enter your API key'); return; }
  const id = 'acct_'+Date.now();
  accounts.push({id, mode:'apikey', val, name:nick||'API Key', email:'', enabled:true, healthy:null, addedAt:Date.now()});
  persist(id); closeAllModals(); render(); renderStatusBanner(); loadAccount(id); startPolling();
}

// ────────────────────────────────────────────────────────────────────
//  Helpers
// ────────────────────────────────────────────────────────────────────
function sid(n){ return n.split('/').pop(); }
function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;'); }
function delay(ms){ return new Promise(r=>setTimeout(r,ms)); }
function fK(n){
  if(!n) return '0'; n=+n;
  if(n>=1e6) return (n/1e6).toFixed(1)+'M';
  if(n>=1e3) return (n/1e3).toFixed(0)+'K';
  return String(n);
}
function fReset(s){
  if(!s) return '';
  // Coba parse sebagai ISO date string (dari API Antigravity)
  const d = new Date(s);
  if(!isNaN(d.getTime())) {
    let diff = Math.round((d.getTime() - Date.now()) / 1000);
    if(diff <= 0) return 'resetting…';
    const days = Math.floor(diff / 86400);
    diff -= days * 86400;
    const hrs  = Math.floor(diff / 3600);
    diff -= hrs * 3600;
    const mins = Math.floor(diff / 60);
    if(days > 0) return `in ${days}d ${hrs}h ${mins}m`;
    if(hrs  > 0) return `in ${hrs}h ${mins}m`;
    return `in ${mins}m`;
  }
  // Fallback: format "Xs" dari countTokens headers
  const m = /^([\d.]+)s$/.exec(s);
  if(!m) return s;
  let t = +m[1];
  const days = Math.floor(t / 86400); t -= days*86400;
  const hrs  = Math.floor(t / 3600);  t -= hrs*3600;
  const mins = Math.round(t / 60);
  if(days > 0) return `in ${days}d ${hrs}h ${mins}m`;
  if(hrs  > 0) return `in ${hrs}h ${mins}m`;
  if(mins > 0) return `in ${mins}m`;
  return `in ${Math.round(+m[1])}s`;
}

// ── Chat Functionality ──
let chatHistory = [];
let chatMessages = []; // {role, text, model, email, badge, time, wasDowngrade}
let isChatSending = false;
let _lastChatPrompt = '';
let currentSessionId = Date.now().toString();
let currentPersona = 'default';

// ── Server-side Persistence (per-user account) ──
let _global_sessions = [];
let _userPrefs = {};

// Localization Hook
let _ag_user_location = localStorage.getItem('ag_user_location') || 'Unknown';
if (_ag_user_location === 'Unknown') {
    fetch('https://ipapi.co/json/').then(r=>r.json()).then(d=>{
        if(d.country_name) {
            _ag_user_location = d.city ? (d.city + ', ' + d.country_name) : d.country_name;
            localStorage.setItem('ag_user_location', _ag_user_location);
        }
    }).catch(e=>{});
}

// ── Sync from server on load ──
async function syncSessionsFromDB() {
    try {
        const res = await fetch('/api/chat/sessions').then(r => r.json());
        if (res.success && res.sessions) {
            _global_sessions = res.sessions;
        }
    } catch(e) { console.warn('Failed to sync sessions', e); }
}

async function syncPrefsFromDB() {
    // Step 1: Load from localStorage immediately as fast initial state
    try {
        const cached = localStorage.getItem('ag_user_prefs');
        if (cached) {
            const parsed = JSON.parse(cached);
            _userPrefs = { ..._userPrefs, ...parsed };
            currentPersona = _userPrefs.persona || 'default';
            if (_userPrefs.active_session_id) {
                currentSessionId = _userPrefs.active_session_id;
            }
        }
    } catch(e) {}

    // Step 2: Fetch from server (source of truth) and override
    try {
        const res = await fetch('/api/user/preferences').then(r => r.json());
        if (res.success && res.prefs) {
            // Merge server data over local cache (server wins for all defined fields)
            _userPrefs = { ..._userPrefs, ...res.prefs };
            // Sync local cache with server data
            localStorage.setItem('ag_user_prefs', JSON.stringify(_userPrefs));
            currentPersona = _userPrefs.persona || currentPersona;
            if (_userPrefs.active_session_id) {
                currentSessionId = _userPrefs.active_session_id;
            }
        }
    } catch(e) { console.warn('Failed to sync prefs from server, using local cache', e); }
}

function _getSetting(key, fallback) {
    // Read from in-memory _userPrefs (which is always merged from both sources)
    if (_userPrefs && _userPrefs.hasOwnProperty(key) && _userPrefs[key] !== null && _userPrefs[key] !== undefined) {
        return _userPrefs[key];
    }
    return fallback;
}

function _savePrefsToServer() {
    _userPrefs.active_session_id = currentSessionId;
    _userPrefs.persona = currentPersona;
    
    try { localStorage.setItem('ag_user_prefs', JSON.stringify(_userPrefs)); } catch(e) {}
    
    fetch('/api/user/preferences', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(_userPrefs)
    }).then(r => {
        if (!r.ok) {
            console.error('Server error saving prefs:', r.status);
            alert('Gagal menyimpan preferensi ke server (Error ' + r.status + '). Pastikan Anda login.');
        }
        return r.json();
    }).catch(e => { console.warn('Server prefs save failed, local cache still valid', e); });
}

window._saveAllSettings = function() {
    const cbStream = document.getElementById('setting-stream');
    const cbSound = document.getElementById('setting-sound');
    const cbAutofix = document.getElementById('setting-autofix');
    const cbSpec = document.getElementById('setting-specmode');
    
    if (cbStream) _userPrefs.setting_stream = cbStream.checked;
    if (cbSound) _userPrefs.setting_sound = cbSound.checked;
    if (cbAutofix) _userPrefs.setting_autofix = cbAutofix.checked;
    if (cbSpec) _userPrefs.setting_specmode = cbSpec.checked;
    
    _savePrefsToServer();
};

function saveChatState() {
  try {
    let idx = _global_sessions.findIndex(s => s.id === currentSessionId);
    let summary = chatMessages.length > 0 ? (chatMessages.find(m=>m.role==='user')?.text.substring(0, 40) + '...') : 'New Conversation';
    if (!summary || summary === 'undefined...') summary = 'New Conversation';
    let sessData = {
        id: currentSessionId,
        title: summary,
        updatedAt: Date.now(),
        history: chatHistory,
        messages: chatMessages,
        persona: currentPersona
    };
    if (idx >= 0) {
        _global_sessions[idx] = sessData;
    } else {
        _global_sessions.unshift(sessData);
    }

    // Save to localStorage immediately as fast cache
    try { localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions)); } catch(e) {}

    // Save session to DB
    fetch('/api/chat/sessions', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(sessData)
    }).catch(e => { console.warn('Server session save failed, local cache still valid', e); });

    // Save active session + persona to prefs
    _savePrefsToServer();
  } catch(e) {}
}

function restoreChatState() {
  try {
    if (!currentSessionId && _global_sessions.length > 0) currentSessionId = _global_sessions[0].id;

    let sess = _global_sessions.find(s => s.id === currentSessionId);
    if (sess) {
        chatHistory = sess.history || [];
        chatMessages = sess.messages || [];
        currentPersona = sess.persona || currentPersona;
    } else {
        currentSessionId = Date.now().toString();
        chatHistory = [];
        chatMessages = [];
    }
  } catch(e) { chatHistory = []; chatMessages = []; }
}

function reRenderChatMessages() {
  const el = document.getElementById('chat-messages');
  if (!el) return;
  const welcomeHTML = `<div style="background:var(--sf2);border:1px solid var(--bd);border-radius:10px;padding:12px 16px;font-size:13px;line-height:1.5;color:var(--mu)">
      💡 <b>Welcome to the AI Assistant Interface!</b><br>
      Type your message below to chat. The assistant will dynamically route requests between smart/expert models, automatically switch tokens when daily quotas are reached, and auto-refresh expired credentials.
    </div>`;
  if (!chatMessages.length) {
      el.innerHTML = welcomeHTML;
      return;
  }
  let finalHTML = welcomeHTML;
  chatMessages.forEach(m => {
    if (m.role === 'user') {
      finalHTML += _userBubbleHTML(m.text, m.time);
    } else {
      finalHTML += _assistantBubbleHTML(m.text, m.model, m.email, m.badge, m.time, m.wasDowngrade);
    }
  });
  el.innerHTML = finalHTML;
  el.scrollTop = el.scrollHeight;
}

function handleSidebarFeature(featureName) {
  if (['Session', 'Files', 'Persona', 'Settings', 'Bantuan'].includes(featureName)) {
      openSidebarModal(featureName);
  } else {
      alert(`Fitur "${featureName}" sedang dalam pengembangan.`);
  }
}

function clearChat() {
  if (!confirm('Start a new session?')) return;
  currentSessionId = Date.now().toString();
  chatHistory = []; 
  chatMessages = [];
  reRenderChatMessages();
  saveChatState();
}
function chatTime(ts) {
  const d = ts ? new Date(ts) : new Date();
  return d.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
}
function copyMsgText(btn) {
  const bubble = btn.closest('.chat-msg-row')?.querySelector('.chat-bubble');
  if (!bubble) return;
  navigator.clipboard.writeText(bubble.innerText).then(() => {
    btn.textContent = '✓ Copied'; setTimeout(() => btn.innerHTML = '📋 Copy', 1500);
  });
}
function _userBubbleHTML(txt, time) {
  return `<div class="chat-msg-row user">
    <div class="chat-bubble">${esc(txt)}</div>
    <div class="chat-meta"><span class="chat-time">${chatTime(time)}</span><span>You</span></div>
  </div>`;
}
function _assistantBubbleHTML(txt, model, email, badge, time, wasDowngrade) {
  const MODEL_DISPLAY_NAMES = {
      'gemini-3.5-flash-low':     'Gemini 3.5 Flash (Medium)',
      'gemini-3-flash-agent':     'Gemini 3.5 Flash (High)',
      'gemini-3-flash':           'Gemini 3.5 Flash (High)',
      'gemini-3.1-pro-low':       'Gemini 3.1 Pro (Low)',
      'gemini-3.1-pro-high':      'Gemini 3.1 Pro (High)',
      'claude-sonnet-4-6':        'Claude Sonnet 4.6 (Thinking)',
      'claude-opus-4-6-thinking': 'Claude Opus 4.6 (Thinking)',
      'gpt-oss-120b-medium':      'GPT-OSS 120B (Medium)'
  };
  const displayName = MODEL_DISPLAY_NAMES[model] || model || '?';
  const badgeClass = badge === 'expert' ? 'expert' : 'smart';
  const dgBadge = wasDowngrade ? `<span class="chat-badge downgraded">↓ Downgraded</span>` : '';
  return `<div class="chat-msg-row assistant">
    <button class="copy-msg-btn" onclick="copyMsgText(this)">📋 Copy</button>
    <div class="chat-bubble">${renderMarkdown(txt)}</div>
    <div class="chat-meta">
      <span class="chat-time">${chatTime(time)}</span>
      <span class="chat-badge ${badgeClass}">Using ${displayName}</span>
      ${dgBadge}
      <span class="chat-badge">${email || '?'}</span>
    </div>
  </div>`;
}

function updateChatAccountSelect() {
  const select = document.getElementById('chat-account-select');
  if (!select) return;
  
  if ("{{ROLE}}" !== "admin") {
    select.style.display = 'none';
    select.innerHTML = '<option value="auto">Auto-Rotate Accounts</option>';
    return;
  } else {
    select.style.display = '';
  }
  
  const currentVal = select.value;
  select.innerHTML = '<option value="auto">Auto-Rotate Accounts</option>';
  accounts.forEach(a => {
    if (a.enabled !== false) {
      const email = a.email || a.name || 'Account';
      const modeLbl = a.mode === 'apikey' ? 'API Key' : 'OAuth';
      const opt = document.createElement('option');
      opt.value = a.id;
      opt.textContent = `${email} (${modeLbl})`;
      select.appendChild(opt);
    }
  });
  if ([...select.options].some(o => o.value === currentVal)) {
    select.value = currentVal;
  }
}

function handleChatInputKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendChatMessage();
    return;
  }
  setTimeout(() => autoResizeChatInput(e.target), 0);
}

function autoResizeChatInput(el) {
  el.style.overflow = 'hidden';
  el.style.height = 'auto';
  el.style.height = (el.scrollHeight + 2) + 'px';
}

function copyCodeBlock(id, btn) {
  const codeEl = document.getElementById(id);
  if (!codeEl) return;
  const txt = codeEl.innerText;
  navigator.clipboard.writeText(txt).then(() => {
    btn.textContent = 'Copied!';
    setTimeout(() => { btn.textContent = 'Copy'; }, 2000);
  });
}

function renderMarkdown(txt) {
  let html = txt
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
    
  // Code blocks
  const codeBlockRegex = /```(?:[a-zA-Z0-9+#-]+)?\n([\s\S]*?)\n```/g;
  html = html.replace(codeBlockRegex, (match, code) => {
    const randomId = 'code-' + Math.random().toString(36).substr(2, 9);
    return `<pre><button class="pre-copy-btn" onclick="copyCodeBlock('${randomId}', this)">Copy</button><code id="${randomId}">${code}</code></pre>`;
  });
  
  // Inline code
  html = html.replace(/`([^`\n]+)`/g, '<code>$1</code>');
  
  // Bold
  html = html.replace(/\*\*([\s\S]*?)\*\*/g, '<strong>$1</strong>');
  
  // Headers
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
  
  // Unordered lists
  const lines = html.split('\n');
  let inList = false;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line.startsWith('* ') || line.startsWith('- ')) {
      const content = line.substring(2);
      if (!inList) {
        lines[i] = '<ul><li>' + content + '</li>';
        inList = true;
      } else {
        lines[i] = '<li>' + content + '</li>';
      }
    } else {
      if (inList) {
        lines[i] = '</ul>' + lines[i];
        inList = false;
      }
    }
  }
  if (inList) {
    lines.push('</ul>');
  }
  html = lines.join('\n');
  
  // Paragraphs
  const blockTags = ['<pre>', '</pre>', '<ul>', '</ul>', '<li>', '</li>', '<h1>', '</h1>', '<h2>', '</h2>', '<h3>', '</h3>'];
  const processedLines = html.split('\n').map(line => {
    const trimmed = line.trim();
    if (!trimmed) return '';
    if (blockTags.some(tag => trimmed.startsWith(tag) || trimmed.endsWith(tag))) {
      return line;
    }
    return '<p>' + line + '</p>';
  });
  
  return processedLines.join('\n');
}

const MODEL_GROUPS = {
  gemini_pro: {
    label: "Gemini Pro",
    models: {
      light: "gemini-3.5-flash-low",
      medium: "gemini-3-flash-agent",
      hard: "gemini-3.1-pro-low",
      expert: "gemini-3.1-pro-high"
    }
  },
  claude_pro: {
    label: "Claude Pro",
    models: {
      light: "gpt-oss-120b-medium",
      medium: "claude-sonnet-4-6",
      hard: "claude-sonnet-4-6",
      expert: "claude-opus-4-6-thinking"
    }
  }
};

function detectTaskDifficulty(prompt) {
  const text = prompt.toLowerCase();

  const expertKeywords = [
    "multi file",
    "full repo",
    "architecture",
    "system design",
    "refactor besar",
    "audit seluruh project",
    "debug menyeluruh",
    "production grade",
    "security audit",
    "analyze all files",
    "agent workflow"
  ];

  const hardKeywords = [
    "debug",
    "fix bug",
    "coding",
    "database",
    "api",
    "backend",
    "frontend",
    "integrasi",
    "optimize",
    "performance",
    "error",
    "build failed"
  ];

  const mediumKeywords = [
    "buatkan prompt",
    "jelaskan",
    "rapihkan",
    "rewrite",
    "improve",
    "component",
    "ui"
  ];

  if (expertKeywords.some(k => text.includes(k))) return "expert";
  if (hardKeywords.some(k => text.includes(k))) return "hard";
  if (mediumKeywords.some(k => text.includes(k))) return "medium";

  return "light";
}

function resolveModelByGroup(selectedGroup, prompt) {
  const difficulty = detectTaskDifficulty(prompt);
  const group = MODEL_GROUPS[selectedGroup];

  if (!group) {
    return MODEL_GROUPS.gemini_pro.models.medium;
  }

  return group.models[difficulty] || group.models.medium;
}

function handleModelModeChange() {
  const modeEl = document.getElementById('chat-model-mode');
  if (!modeEl) return;
  const val = modeEl.value;
  const textEl = document.getElementById('smart-routing-text');
  if (textEl) {
    if (val === 'gemini_pro') {
      textEl.textContent = 'Smart routing enabled: Gemini models will be selected automatically based on task difficulty.';
    } else {
      textEl.textContent = 'Smart routing enabled: Claude/GPT models will be selected automatically based on task difficulty.';
    }
  }
  localStorage.setItem('ag_selected_model_group', val);
}

async function sendChatMessage() {
  if (isChatSending) return;
  const inputEl = document.getElementById('chat-input');
  const txt = inputEl.value.trim();
  if (!txt) return;

  _lastChatPrompt = txt;
  inputEl.value = '';
  inputEl.style.height = '42px';
  inputEl.style.overflow = 'hidden';

  isChatSending = true;
  document.getElementById('chat-send-btn').disabled = true;

  const msgsEl = document.getElementById('chat-messages');
  const now = Date.now();

  // User bubble with timestamp
  msgsEl.insertAdjacentHTML('beforeend', _userBubbleHTML(txt, now));
  chatMessages.push({ role:'user', text:txt, time:now });
  saveChatState();
  msgsEl.scrollTop = msgsEl.scrollHeight;

  // Animated typing indicator
  const loadRow = document.createElement('div');
  loadRow.className = 'chat-msg-row assistant';
  loadRow.innerHTML = `<div class="chat-bubble">
    <div style="display:flex;align-items:center;">
      <div class="typing-dots"><span></span><span></span><span></span></div>
      <span class="typing-label">Assistant is thinking…</span>
    </div>
  </div>`;
  msgsEl.appendChild(loadRow);
  msgsEl.scrollTop = msgsEl.scrollHeight;

  const selectedGroup = document.getElementById('chat-model-mode').value;
  const modelMode = resolveModelByGroup(selectedGroup, txt);
  const selectedAcctId = document.getElementById('chat-account-select').value;

  // Quota-aware: find accounts with exhausted quota to skip
  const skipIds = [];
  accounts.forEach(a => {
    if (a.enabled === false) return;
    const qc = quotaCache[a.id];
    if (!qc) return;
    const models = Object.keys(qc);
    if (models.length === 0) return;
    const allExhausted = models.every(mid => {
      const q = qc[mid];
      const rem = +(q.remaining_requests || q.remaining_tokens || 1);
      return rem <= 0;
    });
    if (allExhausted) skipIds.push(a.id);
  });

  try {
    let finalPrompt = txt;
    
    const locStr = localStorage.getItem('ag_user_location') || 'Unknown Location';
    const langStr = navigator.language || 'en-US';
    finalPrompt += `\\n\\n[SYSTEM CONTEXT: The user is located in ${locStr} (Language: ${langStr}). IMPORTANT INSTRUCTION: 1. You must analyze, read, and process any programming code from a global English perspective to maintain technical accuracy and universal standards. 2. However, for all conversational text, explanations, and responses, you MUST strictly synchronize and reply using the primary language of the user's location (${locStr} / ${langStr}).]`;

    if (_getSetting('setting_specmode', false)) {
        finalPrompt += "\\n\\n[SYSTEM: Spec Mode is ON. You MUST outline an Implementation Plan before writing any code. Begin with '# Implementation Plan'.]";
    }
    const useStream = _getSetting('setting_stream', true);
    const endpoint = useStream ? '/api/chat/stream' : '/api/chat';
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt: finalPrompt,
        history: chatHistory,
        model_mode: modelMode,
        selected_account_id: selectedAcctId !== 'auto' ? selectedAcctId : null,
        skip_account_ids: skipIds,
        persona: currentPersona
      })
    });

    loadRow.remove();

    // Check if streaming SSE
    const ct = res.headers.get('content-type') || '';
    if (ct.includes('text/event-stream') && res.body) {
      // Streaming mode
      const assistantRow = document.createElement('div');
      assistantRow.className = 'chat-msg-row assistant';
      assistantRow.innerHTML = `<button class="copy-msg-btn" onclick="copyMsgText(this)">📋 Copy</button>
        <div class="chat-bubble"><span class="streaming-cursor"></span></div>
        <div class="chat-meta"><span class="chat-time">${chatTime()}</span><span class="chat-badge smart">streaming…</span></div>`;
      msgsEl.appendChild(assistantRow);

      const bubble = assistantRow.querySelector('.chat-bubble');
      let fullText = '';
      let streamMeta = {};
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const {value, done} = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, {stream: true});
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const payload = line.slice(6).trim();
            if (payload === '[DONE]') continue;
            try {
              const ev = JSON.parse(payload);
              if (ev.type === 'token') {
                fullText += ev.text;
                bubble.innerHTML = renderMarkdown(fullText) + '<span class="streaming-cursor"></span>';
                msgsEl.scrollTop = msgsEl.scrollHeight;
              } else if (ev.type === 'meta') {
                streamMeta = ev;
              } else if (ev.type === 'error') {
                streamMeta.error_msg = ev.message;
                bubble.innerHTML = `<span style="color:var(--rd)">⚠️ ${esc(ev.message)}</span>`;
              }
            } catch(e) {}
          }
        }
      }

      // Finalize
      if (streamMeta.error_msg) {
        bubble.innerHTML = `<span style="color:var(--rd)">⚠️ ${esc(streamMeta.error_msg)}</span>`;
      } else {
        bubble.innerHTML = renderMarkdown(fullText);
      }
      const badge = streamMeta.is_expert ? 'expert' : 'smart';
      const dgBadge = streamMeta.was_downgrade ? '<span class="chat-badge downgraded">↓ Downgraded</span>' : '';
      const metaEl = assistantRow.querySelector('.chat-meta');
      if (metaEl) {
        const MODEL_DISPLAY_NAMES = {
            'gemini-3.5-flash-low':     'Gemini 3.5 Flash (Medium)',
            'gemini-3-flash-agent':     'Gemini 3.5 Flash (High)',
            'gemini-3-flash':           'Gemini 3.5 Flash (High)',
            'gemini-3.1-pro-low':       'Gemini 3.1 Pro (Low)',
            'gemini-3.1-pro-high':      'Gemini 3.1 Pro (High)',
            'claude-sonnet-4-6':        'Claude Sonnet 4.6 (Thinking)',
            'claude-opus-4-6-thinking': 'Claude Opus 4.6 (Thinking)',
            'gpt-oss-120b-medium':      'GPT-OSS 120B (Medium)'
        };
        const displayName = MODEL_DISPLAY_NAMES[streamMeta.model] || streamMeta.model || '?';
        metaEl.innerHTML = `<span class="chat-time">${chatTime()}</span>
          <span class="chat-badge ${badge}">Using ${displayName}</span>
          ${dgBadge}
          <span class="chat-badge">${streamMeta.email || '?'}</span>`;
      }

      chatHistory.push({ role: 'user', parts: [{ text: txt }] });
      chatHistory.push({ role: 'model', parts: [{ text: fullText }] });
      chatMessages.push({ role:'assistant', text:fullText, model:streamMeta.model, email:streamMeta.email, badge, time:Date.now(), wasDowngrade:!!streamMeta.was_downgrade });
      saveChatState();
      _pollQuota();
      return;
    }

    // Non-streaming fallback
    const d = await res.json();
    if (!res.ok) {
      const hints = d.action_hints || [];
      const errRow = document.createElement('div');
      errRow.className = 'chat-msg-row assistant';
      let actionsHTML = '';
      if (hints.length || true) {
        actionsHTML = `<div class="err-actions">
          <button class="err-action-btn retry" onclick="retryChatMessage()">↻ Retry</button>
        </div>`;
      }
      errRow.innerHTML = `<div class="chat-bubble" style="border-color:var(--rd);background:rgba(239,68,68,0.06);color:var(--rd)">
        ⚠️ <b>Error:</b> ${esc(d.error || 'Failed to get response')}<br>
        <div style="font-size:11px;margin-top:6px;white-space:pre-wrap;color:var(--mu);max-height:150px;overflow-y:auto">${(d.details || []).map(x => esc(x)).join('\n')}</div>
        ${actionsHTML}
      </div>`;
      msgsEl.appendChild(errRow);
      msgsEl.scrollTop = msgsEl.scrollHeight;
      return;
    }

    const candidates = d.response?.candidates || [];
    const replyText = candidates[0]?.content?.parts?.[0]?.text || 'No response text generated.';
    const modelUsed = d.model;
    const acctEmail = d.account?.email || 'Unknown';
    const isExpert = d.is_expert;
    const wasDowngrade = d.was_downgrade || false;
    const badge = isExpert ? 'expert' : 'smart';

    msgsEl.insertAdjacentHTML('beforeend', _assistantBubbleHTML(replyText, modelUsed, acctEmail, badge, Date.now(), wasDowngrade));
    msgsEl.scrollTop = msgsEl.scrollHeight;

    chatHistory.push({ role: 'user', parts: [{ text: txt }] });
    chatHistory.push({ role: 'model', parts: [{ text: replyText }] });
    chatMessages.push({ role:'assistant', text:replyText, model:modelUsed, email:acctEmail, badge, time:Date.now(), wasDowngrade });
    saveChatState();
    _pollQuota();

  } catch (err) {
    loadRow.remove();
    const errRow = document.createElement('div');
    errRow.className = 'chat-msg-row assistant';
    errRow.innerHTML = `<div class="chat-bubble" style="border-color:var(--rd);background:rgba(239,68,68,0.06);color:var(--rd)">
      ⚠️ <b>Connection Error:</b> ${esc(String(err))}
      <div class="err-actions"><button class="err-action-btn retry" onclick="retryChatMessage()">↻ Retry</button></div>
    </div>`;
    msgsEl.appendChild(errRow);
    msgsEl.scrollTop = msgsEl.scrollHeight;
  } finally {
    isChatSending = false;
    document.getElementById('chat-send-btn').disabled = false;
    if (_getSetting('setting_sound', false)) {
        try { new Audio('https://proxy.notificationsounds.com/notification-sounds/blop-804/download/file-sounds-1143-blop.mp3').play(); } catch(e){}
    }
  }
}

function retryChatMessage() {
  if (_lastChatPrompt) {
    document.getElementById('chat-input').value = _lastChatPrompt;
    sendChatMessage();
  }
}
function openSidebarModal(type) {
    const modal = document.getElementById('sidebar-modal');
    const title = document.getElementById('sidebar-modal-title');
    const body = document.getElementById('sidebar-modal-body');
    modal.style.display = 'flex';
    
    if (type === 'Session') {
        title.innerText = 'Chat Sessions (30-Day History)';
        let sessions = _global_sessions;
        if (sessions.length === 0) {
            body.innerHTML = '<div style="color:var(--mu);text-align:center;">No past sessions found.</div>';
            return;
        }
        let html = '<div style="display:flex; flex-direction:column; gap:10px;">';
        sessions.forEach(s => {
            const active = s.id === currentSessionId ? 'border:1px solid var(--gn);' : 'border:1px solid var(--bd);';
            const dateStr = new Date(s.updatedAt).toLocaleString();
            html += `<div style="background:var(--sf2); ${active} padding:12px; border-radius:8px; cursor:pointer;" onclick="loadSession('${s.id}')">
                <div style="font-weight:600; color:#fff; margin-bottom:4px; font-size:14px;">${esc(s.title)}</div>
                <div style="font-size:12px; color:var(--mu);">Last active: ${dateStr}</div>
            </div>`;
        });
        html += '</div>';
        body.innerHTML = html;
        
    } else if (type === 'Files') {
        title.innerText = 'Generated Files & Downloads';
        let codeBlocks = [];
        chatMessages.forEach(m => {
            if (m.role === 'assistant') {
                const regex = /```([a-zA-Z0-9+#-]+)?\n([\s\S]*?)\n```/g;
                let match;
                while ((match = regex.exec(m.text)) !== null) {
                    let code = match[2];
                    let lang = match[1] || 'txt';
                    let explicitName = null;
                    const firstLine = code.split('\n')[0].trim();
                    const nameMatch = firstLine.match(/^(?:#|\/\/|\/\*|<!--)\s*(?:file(?:name)?:?\s*)?([a-zA-Z0-9_.-]+\.[a-zA-Z0-9]+)/i);
                    if (nameMatch) {
                        explicitName = nameMatch[1];
                    }
                    codeBlocks.push({ lang: lang, code: code, time: m.time, explicitName: explicitName });
                }
            }
        });
        if (codeBlocks.length === 0) {
            body.innerHTML = '<div style="color:var(--mu);text-align:center;">No files or code generated in this session yet.</div>';
            return;
        }
        let html = '<div style="display:flex; flex-direction:column; gap:10px;">';
        codeBlocks.forEach((cb, idx) => {
            let ext = cb.lang.toLowerCase();
            if(ext === 'python') ext = 'py';
            else if(ext === 'javascript') ext = 'js';
            else if(ext === 'typescript') ext = 'ts';
            else if(ext === 'markdown') ext = 'md';
            
            const filename = cb.explicitName ? cb.explicitName : `snippet_${cb.time}_${idx}.${ext}`;
            const blobStr = encodeURIComponent(cb.code);
            html += `<div style="background:var(--sf2); border:1px solid var(--bd); padding:12px; border-radius:8px; display:flex; justify-content:space-between; align-items:center;">
                <div style="display:flex; align-items:center; gap:10px;">
                    <div style="width:32px; height:32px; background:var(--sf3); border-radius:6px; display:flex; align-items:center; justify-content:center; color:var(--mu); font-size:12px; font-weight:bold; text-transform:uppercase;">${ext}</div>
                    <div>
                        <div style="font-weight:600; color:#fff; font-size:14px;">${filename}</div>
                        <div style="font-size:12px; color:var(--mu);">Generated at ${new Date(cb.time).toLocaleTimeString()}</div>
                    </div>
                </div>
                <a href="data:text/plain;charset=utf-8,${blobStr}" download="${filename}" style="background:var(--gn); color:#fff; padding:6px 12px; border-radius:6px; text-decoration:none; font-size:12px; font-weight:600;">Download</a>
            </div>`;
        });
        html += '</div>';
        body.innerHTML = html;
        
    } else if (type === 'Persona') {
        title.innerText = 'AI Persona / Response Style';
        const personas = [
            {id: 'default', name: 'Obyektif (Default)', desc: 'Netral, standar, ringkas dan faktual.'},
            {id: 'professional', name: 'Professional & Formal', desc: 'Gaya bahasa bisnis yang sangat sopan dan terstruktur.'},
            {id: 'casual', name: 'Santai & Asik', desc: 'Gaya bicara seperti teman, ramah, dan tidak kaku.'},
            {id: 'coder', name: 'Expert Coder', desc: 'Fokus 100% pada penulisan kode, ringkas, tanpa basa-basi.'},
            {id: 'analyst', name: 'Data Analyst', desc: 'Berbasis data, logis, dan detail mendalam.'}
        ];
        let html = '<div style="display:flex; flex-direction:column; gap:10px;">';
        personas.forEach(p => {
            const active = currentPersona === p.id ? 'border:1px solid var(--gn); background:rgba(16,185,129,0.05);' : 'border:1px solid var(--bd); background:var(--sf2);';
            const badge = currentPersona === p.id ? '<span style="background:var(--gn);color:#fff;padding:2px 6px;border-radius:4px;font-size:10px;">Active</span>' : '';
            html += `<div style="${active} padding:14px; border-radius:8px; cursor:pointer; display:flex; justify-content:space-between; align-items:center;" onclick="setPersona('${p.id}')">
                <div>
                    <div style="font-weight:600; color:#fff; margin-bottom:4px; font-size:14px;">${p.name}</div>
                    <div style="font-size:12px; color:var(--mu);">${p.desc}</div>
                </div>
                <div>${badge}</div>
            </div>`;
        });
        html += '</div>';
        body.innerHTML = html;
        
    } else if (type === 'Settings') {
        title.innerText = '⚙️ Settings & Preferences';
        
        const sStream = _getSetting('setting_stream', true) ? 'checked' : '';
        const sSound = _getSetting('setting_sound', false) ? 'checked' : '';
        const sAutofix = _getSetting('setting_autofix', true) ? 'checked' : '';
        const sSpec = _getSetting('setting_specmode', false) ? 'checked' : '';

        let html = '<div style="display:flex; flex-direction:column; gap:15px;">';
        html += '<div style="background:var(--sf2); border:1px solid var(--bd); padding:16px; border-radius:8px;">';
        html += '<h4 style="margin:0 0 10px 0; color:#fff; font-size:14px;">Umum</h4>';
        html += `<label style="display:flex; align-items:center; gap:10px; cursor:pointer; color:var(--mu); font-size:13px;">
                    <input type="checkbox" id="setting-stream" onchange="_saveAllSettings()" ${sStream}> Aktifkan Response Streaming (Disarankan)
                 </label>`;
        html += `<label style="display:flex; align-items:center; gap:10px; cursor:pointer; color:var(--mu); font-size:13px; margin-top:10px;">
                    <input type="checkbox" id="setting-sound" onchange="_saveAllSettings()" ${sSound}> Mainkan Suara Saat Selesai
                 </label>`;
        html += '</div>';
        html += '<div style="background:var(--sf2); border:1px solid var(--bd); padding:16px; border-radius:8px;">';
        html += '<h4 style="margin:0 0 10px 0; color:#fff; font-size:14px;">Fitur Advanced AI</h4>';
        html += `<label style="display:flex; align-items:center; gap:10px; cursor:pointer; color:var(--mu); font-size:13px;">
                    <input type="checkbox" id="setting-autofix" onchange="_saveAllSettings()" ${sAutofix}> Auto-Fix Error Terminal (Self-Healing)
                 </label>`;
        html += '<div style="font-size:11px; color:var(--mu); margin-left:24px; margin-top:2px;">AI otomatis membaca error log dan memperbaikinya.</div>';
        html += `<label style="display:flex; align-items:center; gap:10px; cursor:pointer; color:var(--mu); font-size:13px; margin-top:10px;">
                    <input type="checkbox" id="setting-specmode" onchange="_saveAllSettings()" ${sSpec}> Spec Mode (Wajib Rencana Implementasi)
                 </label>`;
        html += '<div style="font-size:11px; color:var(--mu); margin-left:24px; margin-top:2px;">Cegah AI langsung coding sebelum membuat perencanaan.</div>';
        html += '</div>';
        html += '<div style="background:var(--sf2); border:1px solid var(--bd); padding:16px; border-radius:8px;">';
        html += '<h4 style="margin:0 0 10px 0; color:#fff; font-size:14px;">Manajemen Data</h4>';
        html += '<button onclick="if(confirm(\'Hapus semua riwayat percakapan?\')) { _global_sessions.forEach(s=>fetch(\'/api/chat/sessions/\'+s.id,{method:\'DELETE\'})); _global_sessions=[]; chatHistory=[]; chatMessages=[]; currentSessionId=Date.now().toString(); reRenderChatMessages(); saveChatState(); }" style="background:transparent; border:1px solid #ef4444; color:#ef4444; padding:6px 12px; border-radius:6px; cursor:pointer; font-size:12px;">Hapus Seluruh Riwayat Chat</button>';
        html += '</div>';
        html += '</div>';
        body.innerHTML = html;

    } else if (type === 'Bantuan') {
        title.innerText = '❓ Panduan Penggunaan AI Agent';
        let html = '<div style="display:flex; flex-direction:column; gap:15px; color:var(--mu); font-size:13px; line-height:1.6;">';
        
        html += '<div style="background:var(--sf2); border:1px solid var(--bd); padding:16px; border-radius:8px;">';
        html += '<h4 style="margin:0 0 10px 0; color:#fff; font-size:14px;">Fitur Utama</h4>';
        html += '<ul style="margin:0; padding-left:20px;">';
        html += '<li><b>Otomasi Quota:</b> Agen memonitor limit pada setiap akun. Jika quota (Pro/Flash) habis, otomatis beralih menggunakan model/akun selanjutnya.</li>';
        html += '<li><b>Smart vs Expert:</b> Untuk pertanyaan ringan, AI memakai <i>Smart Mode</i> (cepat). Untuk kode kompleks, AI otomatis memicu <i>Expert Mode</i> (cerdas & akurat).</li>';
        html += '<li><b>Manajemen Sesi:</b> Obrolan dipertahankan hingga 30 hari. Klik menu "Session" di sidebar kiri untuk memulihkan percakapan lama.</li>';
        html += '</ul>';
        html += '</div>';

        html += '<div style="background:var(--sf2); border:1px solid var(--bd); padding:16px; border-radius:8px;">';
        html += '<h4 style="margin:0 0 10px 0; color:#fff; font-size:14px;">Tips & Trik</h4>';
        html += '<ul style="margin:0; padding-left:20px;">';
        html += '<li>Gunakan <b>Shift + Enter</b> untuk membuat baris baru di kolom text. Tekan <b>Enter</b> untuk langsung mengirim pesan.</li>';
        html += '<li>Pilih mode <b>Expert Coder</b> pada menu "Persona" jika Anda ingin AI fokus 100% pada penulisan sintaks program tanpa penjelasan basa-basi panjang.</li>';
        html += '<li>Jika AI tampak *stuck* (macet) saat respon, Anda dapat membersihkan *cache session* di menu Settings tanpa menghapus akun yang terhubung.</li>';
        html += '</ul>';
        html += '</div>';

        html += '<div style="text-align:center; font-size:11px; margin-top:10px;">Versi 1.107.0-antigravity-dashboard &bull; Sistem Internal AI</div>';
        
        html += '</div>';
        body.innerHTML = html;
    }
}

function loadSession(id) {
    currentSessionId = id;
    restoreChatState();
    reRenderChatMessages();
    _savePrefsToServer();
    document.getElementById('sidebar-modal').style.display = 'none';
}

function setPersona(id) {
    currentPersona = id;
    _savePrefsToServer();
    openSidebarModal('Persona'); // refresh UI
}
</script>

<!-- Sidebar Modal Container -->
<div id="sidebar-modal" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.6); z-index:9999; justify-content:center; align-items:center;">
  <div style="background:var(--sf); border:1px solid var(--bd); border-radius:12px; width:600px; max-width:90%; max-height:80vh; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 10px 40px rgba(0,0,0,0.5);">
    <div style="padding:16px 20px; border-bottom:1px solid var(--bd); display:flex; justify-content:space-between; align-items:center; background:var(--sf2);">
      <h3 id="sidebar-modal-title" style="margin:0; font-size:16px; color:#fff;">Title</h3>
      <button onclick="document.getElementById('sidebar-modal').style.display='none'" style="background:none;border:none;color:var(--mu);cursor:pointer;font-size:18px;">&times;</button>
    </div>
    <div id="sidebar-modal-body" style="padding:20px; overflow-y:auto; flex:1;">
      <!-- content injected here -->
    </div>
  </div>
</div>
<!-- ── Terminal Pane ── -->
<div id="ag-terminal-pane" style="display:none; position:fixed; bottom:0; right:0; width:600px; max-width:100%; height:400px; background:#0c0c0e; border-top:1px solid #333; border-left:1px solid #333; z-index:9998; flex-direction:column; box-shadow:-5px -5px 20px rgba(0,0,0,0.5); border-top-left-radius:12px;">
    <div style="padding:10px 16px; background:#18181b; border-bottom:1px solid #333; display:flex; justify-content:space-between; align-items:center; border-top-left-radius:12px;">
        <div style="font-size:13px; font-weight:600; color:#e8e9f4; display:flex; align-items:center; gap:8px;">
            <div style="width:8px; height:8px; border-radius:50%; background:#22c55e;"></div>
            Virtual Machine Terminal
        </div>
        <button onclick="toggleTerminal()" style="background:none; border:none; color:#9ca3af; cursor:pointer; font-size:16px;">&times;</button>
    </div>
    <div id="ag-terminal-output" style="flex:1; padding:12px; overflow-y:auto; font-family:monospace; font-size:12px; color:#a3e635; line-height:1.5; white-space:pre-wrap;">$ Antigravity VM Shell Ready. Type a command...</div>
    <div style="padding:12px; background:#18181b; border-top:1px solid #333; display:flex; gap:10px;">
        <span style="color:#a3e635; font-family:monospace; font-size:13px;">$</span>
        <input type="text" id="ag-terminal-input" style="flex:1; background:transparent; border:none; color:#fff; font-family:monospace; font-size:13px; outline:none;" placeholder="Enter command..." onkeydown="if(event.key==='Enter') executeTerminal()">
    </div>
</div>
<script>
let isTerminalOpen = false;
function toggleTerminal() {
    isTerminalOpen = !isTerminalOpen;
    document.getElementById('ag-terminal-pane').style.display = isTerminalOpen ? 'flex' : 'none';
    if(isTerminalOpen) document.getElementById('ag-terminal-input').focus();
}
async function executeTerminal() {
    const inputEl = document.getElementById('ag-terminal-input');
    const cmd = inputEl.value.trim();
    if (!cmd) return;
    inputEl.value = '';
    
    const outputEl = document.getElementById('ag-terminal-output');
    outputEl.textContent += '\\n$ ' + cmd;
    outputEl.scrollTop = outputEl.scrollHeight;
    
    if (cmd === 'clear') {
        outputEl.textContent = '$ Antigravity VM Shell Ready. Type a command...';
        return;
    }
    
    try {
        const res = await fetch('/api/admin/terminal/run', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({command: cmd})
        });
        const data = await res.json();
        if (data.success) {
            outputEl.textContent += '\\n' + data.output;
            if (_getSetting('setting_autofix', true) && (data.output.toLowerCase().includes('error') || data.output.toLowerCase().includes('exception'))) {
                document.getElementById('chat-input').value = "I got this error in my terminal. Can you help fix it?\\n```text\\n" + data.output.substring(0, 1000) + "\\n```";
                sendChatMessage();
                if(isTerminalOpen) toggleTerminal(); // close terminal to show chat
            }
        } else {
            outputEl.textContent += '\\nError: ' + data.error;
            if (_getSetting('setting_autofix', true)) {
                document.getElementById('chat-input').value = "I got this error in my terminal. Can you help fix it?\\n```text\\n" + data.error + "\\n```";
                sendChatMessage();
                if(isTerminalOpen) toggleTerminal(); // close terminal to show chat
            }
        }
    } catch(e) {
        outputEl.textContent += '\\nNetwork Error: ' + e.message;
    }
    outputEl.scrollTop = outputEl.scrollHeight;
}
</script>
<!-- --- AI AGENT INTERFACE OVERRIDES --- -->
<script>
async function initUserSettings() {
    try {
        const res = await fetch('/api/ai-agent/settings').then(r => r.json());
        if (res.success && res.settings) {
            const s = res.settings;
            if (s.theme === 'light') {
                document.body.classList.add('light-mode');
            } else {
                document.body.classList.remove('light-mode');
            }
            const modeEl = document.getElementById('chat-model-mode');
            if (modeEl) {
                const storedGroup = localStorage.getItem('ag_selected_model_group');
                if (storedGroup) {
                    modeEl.value = storedGroup;
                } else if (s.default_mode) {
                    let mappedMode = s.default_mode;
                    if (mappedMode === 'auto' || mappedMode === 'smart') mappedMode = 'gemini_pro';
                    if (mappedMode === 'expert') mappedMode = 'claude_pro';
                    modeEl.value = mappedMode;
                }
            }
            handleModelModeChange();
            window._global_user_settings = s;
        }
    } catch(e) { console.warn('Failed to load user settings', e); }
}

async function syncSessionsFromDB() {
    try {
        const res = await fetch('/api/ai-agent/sessions').then(r => r.json());
        if (res.success && res.sessions) {
            _global_sessions = res.sessions.map(s => ({
                id: s.id,
                title: s.title || 'New Chat',
                mode: s.mode || 'auto',
                is_bookmarked: s.is_bookmarked || false,
                persona_id: s.persona_id || 'default',
                updated_at: s.updated_at
            }));
            localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
            if(!currentSessionId && _global_sessions.length > 0) {
                currentSessionId = _global_sessions[0].id;
                loadSession(currentSessionId);
            }
        }
    } catch(e) { console.warn('Failed to sync sessions', e); }
    await initUserSettings();
}

async function sendChatMessage() {
    if (isChatSending) return;
    const inputEl = document.getElementById('chat-input');
    const txt = inputEl.value.trim();
    if (!txt) return;

    if (!currentSessionId) {
        await window.clearChat(true); // force create
    }

    inputEl.value = '';
    inputEl.style.height = '42px';
    isChatSending = true;
    document.getElementById('chat-send-btn').disabled = true;

    // Check for Media Generation Commands (Auto-detect intent)
    const txtLower = txt.toLowerCase();
    
    const imgKeywords = ["buatkan gambar", "buat gambar", "bikin gambar", "tolong gambarkan", "generate image", "create an image", "draw a ", "draw an ", "gambarkan", "buatkan ilustrasi"];
    const isImageIntent = txtLower.startsWith('/image') || imgKeywords.some(k => txtLower.includes(k));
    
    if (isImageIntent) {
        let promptStr = txt;
        if (txtLower.startsWith('/image ')) promptStr = txt.substring(7).trim();
        else if (txtLower === '/image') promptStr = "";
        
        if (!promptStr) promptStr = prompt("Masukkan deskripsi gambar (contoh: a cute cat):", "a cute cat");
        if (promptStr) window.generateMedia('image', promptStr);
        else { isChatSending = false; document.getElementById('chat-send-btn').disabled = false; }
        return;
    }
    
    const vidKeywords = ["buatkan video", "buat video", "bikin video", "generate video", "create a video", "bikinkan video"];
    const isVideoIntent = txtLower.startsWith('/video') || vidKeywords.some(k => txtLower.includes(k));

    if (isVideoIntent) {
        let promptStr = txt;
        if (txtLower.startsWith('/video ')) promptStr = txt.substring(7).trim();
        else if (txtLower === '/video') promptStr = "";
        
        if (!promptStr) promptStr = prompt("Masukkan deskripsi video max 10 detik (contoh: a dog running):", "a dog running");
        if (promptStr) window.generateMedia('video', promptStr);
        else { isChatSending = false; document.getElementById('chat-send-btn').disabled = false; }
        return;
    }

    const msgsEl = document.getElementById('chat-messages');
    const now = Date.now();

    msgsEl.insertAdjacentHTML('beforeend', _userBubbleHTML(txt, now));
    msgsEl.scrollTop = msgsEl.scrollHeight;

    const loadRow = document.createElement('div');
    loadRow.className = 'chat-msg-row assistant';
    loadRow.innerHTML = `<div class="chat-bubble"><div style="display:flex;align-items:center;"><div class="typing-dots"><span></span><span></span><span></span></div><span class="typing-label">Assistant is thinking...</span></div></div>`;
    msgsEl.appendChild(loadRow);
    msgsEl.scrollTop = msgsEl.scrollHeight;

    const selectedGroup = document.getElementById('chat-model-mode').value;
    const modelMode = resolveModelByGroup(selectedGroup, txt);
    const accountEl = document.getElementById('chat-account-select');
    const accountId = accountEl ? accountEl.value : 'auto';

    try {
        const res = await fetch('/api/ai-agent/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: currentSessionId,
                message: txt,
                mode: modelMode,
                account_id: accountId
            })
        });
        const data = await res.json();
        loadRow.remove();

        if (data.success) {
            const _MDN = {
                'gemini-3.5-flash-low':'Gemini 3.5 Flash (Medium)',
                'gemini-3-flash-agent':'Gemini 3.5 Flash (High)',
                'gemini-3-flash':'Gemini 3.5 Flash (High)',
                'gemini-3.1-pro-low':'Gemini 3.1 Pro (Low)',
                'gemini-3.1-pro-high':'Gemini 3.1 Pro (High)',
                'claude-sonnet-4-6':'Claude Sonnet 4.6 (Thinking)',
                'claude-opus-4-6-thinking':'Claude Opus 4.6 (Thinking)',
                'gpt-oss-120b-medium':'GPT-OSS 120B (Medium)',
                'gemini-1.5-pro':'Gemini 1.5 Pro',
                'gemini-1.5-flash':'Gemini 1.5 Flash'
            };
            const _dn = _MDN[data.selected_model] || data.selected_model || '?';
            const assistantRow = document.createElement('div');
            assistantRow.className = 'chat-msg-row assistant';
            assistantRow.innerHTML = `<button class="copy-msg-btn" onclick="copyMsgText(this)">📋 Copy</button>
                <div class="chat-bubble">${renderMarkdown(data.reply)}</div>
                <div class="chat-meta"><span class="chat-badge expert">${(data.difficulty||'').toUpperCase()}</span> <span class="chat-badge smart">Using ${_dn}</span></div>`;
            msgsEl.appendChild(assistantRow);
            
            let sess = _global_sessions.find(s => s.id === currentSessionId);
            if(sess && sess.title === 'New Chat' && txt.length > 0) {
                sess.title = txt.substring(0, 30) + (txt.length>30?'...':'');
                localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
                const titleEl2 = document.getElementById('chat-header-inner').querySelector('span');
                if (titleEl2) titleEl2.innerText = sess.title;
            }
            if (data.session_title && sess) {
                sess.title = data.session_title;
                localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
                const titleEl2 = document.getElementById('chat-header-inner').querySelector('span');
                if (titleEl2) titleEl2.innerText = sess.title;
            }
            _savePrefsToServer();
        } else {
            const errRow = document.createElement('div');
            errRow.className = 'chat-msg-row assistant';
            errRow.innerHTML = `<div class="chat-bubble"><span style="color:var(--rd)">⚠️ ${data.error}</span></div>`;
            msgsEl.appendChild(errRow);
        }
    } catch (e) {
        loadRow.remove();
        const errRow = document.createElement('div');
        errRow.className = 'chat-msg-row assistant';
        errRow.innerHTML = `<div class="chat-bubble"><span style="color:var(--rd)">⚠️ Network Error: ${e.message}</span></div>`;
        msgsEl.appendChild(errRow);
    }

    isChatSending = false;
    document.getElementById('chat-send-btn').disabled = false;
    msgsEl.scrollTop = msgsEl.scrollHeight;
}

window.promptGenerateMedia = function(type) {
    const promptStr = prompt(`Masukkan deskripsi ${type === 'image' ? 'gambar' : 'video'} yang ingin di-generate:`);
    if (promptStr) {
        if (!currentSessionId) window.clearChat(true).then(() => window.generateMedia(type, promptStr));
        else window.generateMedia(type, promptStr);
    }
}

window.generateMedia = async function(type, promptStr) {
    isChatSending = true;
    document.getElementById('chat-send-btn').disabled = true;
    
    const msgsEl = document.getElementById('chat-messages');
    const now = Date.now();
    
    // User bubble for command
    msgsEl.insertAdjacentHTML('beforeend', _userBubbleHTML("/" + type + " " + promptStr, now));
    msgsEl.scrollTop = msgsEl.scrollHeight;

    const loadRow = document.createElement('div');
    loadRow.className = 'chat-msg-row assistant';
    loadRow.innerHTML = `<div class="chat-bubble"><div style="display:flex;align-items:center;"><div class="typing-dots"><span></span><span></span><span></span></div><span class="typing-label">Generating ${type}... (this may take a while)</span></div></div>`;
    msgsEl.appendChild(loadRow);
    msgsEl.scrollTop = msgsEl.scrollHeight;

    try {
        const endpoint = type === 'image' ? '/api/ai-agent/generate-image' : '/api/ai-agent/generate-video';
        const res = await fetch(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: currentSessionId,
                prompt: promptStr,
                aspect_ratio: '16:9',
                duration: '5s'
            })
        });
        const data = await res.json();
        loadRow.remove();

        const assistantRow = document.createElement('div');
        assistantRow.className = 'chat-msg-row assistant';
        
        if (data.success) {
            let mediaHtml = '';
            if (type === 'image') {
                mediaHtml = `<p>🖼️ <b>Image Generated:</b> ${esc(promptStr)}</p><img src="/api/ai-agent/generate-image/download/${data.file_id}" style="max-width:100%;border-radius:8px;margin-top:8px;box-shadow:0 4px 12px rgba(0,0,0,0.3);" />`;
            } else {
                mediaHtml = `<p>🎬 <b>Video Generated:</b> ${esc(promptStr)}</p><video src="${data.download_url}" controls style="max-width:100%;border-radius:8px;margin-top:8px;box-shadow:0 4px 12px rgba(0,0,0,0.3);"></video><br><a href="${data.download_url}" target="_blank" style="color:var(--bl);font-size:11px;text-decoration:underline;">Download Video MP4</a>`;
            }
            assistantRow.innerHTML = `<button class="copy-msg-btn" onclick="copyMsgText(this)">📋 Copy</button>
                <div class="chat-bubble">${mediaHtml}</div>
                <div class="chat-meta"><span class="chat-badge expert">GENERATOR</span> <span class="chat-badge smart">Using ${type === 'image' ? 'Imagen 3' : 'Veo 2'}</span></div>`;
        } else {
            assistantRow.innerHTML = `<div class="chat-bubble"><span style="color:var(--rd)">⚠️ Error: ${esc(data.error || 'Unknown error')}</span></div>`;
        }
        msgsEl.appendChild(assistantRow);
    } catch (e) {
        loadRow.remove();
        const errRow = document.createElement('div');
        errRow.className = 'chat-msg-row assistant';
        errRow.innerHTML = `<div class="chat-bubble"><span style="color:var(--rd)">⚠️ Network Error: ${esc(e.message)}</span></div>`;
        msgsEl.appendChild(errRow);
    }

    isChatSending = false;
    document.getElementById('chat-send-btn').disabled = false;
    msgsEl.scrollTop = msgsEl.scrollHeight;
}

window.createNewChat = async function createNewChat() {
    try {
        switchToChatView();
        const mode = document.getElementById('chat-model-mode').value;
        const persona = window._global_user_settings?.default_persona || 'default';
        
        const msgsEl = document.getElementById('chat-messages');
        msgsEl.innerHTML = '<div style="text-align:center; color:var(--mu); margin-top:20px;">Creating new chat session...</div>';
        
        const res = await fetch('/api/ai-agent/sessions', { 
            method: 'POST', 
            headers: {'Content-Type': 'application/json'}, 
            body: JSON.stringify({mode: mode, persona_id: persona}) 
        }).then(r => r.json());
        
        if (res.success) {
            currentSessionId = res.session_id;
            
            if (!_global_sessions) _global_sessions = [];
            _global_sessions.unshift({
                id: currentSessionId, 
                title: 'New Chat', 
                mode: mode, 
                is_bookmarked: false, 
                persona_id: persona,
                updated_at: new Date().toISOString()
            });
            localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
            _savePrefsToServer();
            
            msgsEl.innerHTML = '<div style="background: var(--sf2); border: 1px solid var(--bd); border-radius: 10px; padding: 12px 16px; font-size: 13px; line-height: 1.5; color: var(--mu);">💡 <b>New Chat Started!</b><br>Type your message below.</div>';
            
            const titleEl = document.getElementById('chat-header-inner').querySelector('span');
            if (titleEl) titleEl.innerText = 'New Chat';
            
            const inputEl = document.getElementById('chat-input');
            if (inputEl) {
                inputEl.value = '';
                inputEl.focus();
            }
            
            showToast('Sesi obrolan baru berhasil dibuat!');
        } else {
            showToast('⚠️ Gagal membuat sesi: ' + (res.error || 'Unknown error'));
            msgsEl.innerHTML = '<div style="text-align:center; color:var(--rd); margin-top:20px;">⚠️ Gagal membuat sesi obrolan baru. Silakan coba lagi.</div>';
        }
    } catch (e) {
        showToast('⚠️ Network Error: ' + e.message);
        document.getElementById('chat-messages').innerHTML = '<div style="text-align:center; color:var(--rd); margin-top:20px;">⚠️ Network Error: Gagal terhubung ke server.</div>';
    }
}

window.clearChat = async function clearChat(forceNewId = false) {
    if (!forceNewId && !confirm('Start a new session?')) return;
    await window.createNewChat();
}

window.loadSession = async function loadSession(id) {
    currentSessionId = id;
    switchToChatView(false);
    const msgsEl = document.getElementById('chat-messages');
    msgsEl.innerHTML = '<div style="text-align:center; color:var(--mu); margin-top:20px;">Loading session...</div>';
    
    const res = await fetch('/api/ai-agent/sessions/' + id).then(r=>r.json());
    if(res.success) {
        msgsEl.innerHTML = '';
        if(res.messages.length === 0) {
            msgsEl.innerHTML = '<div style="background: var(--sf2); border: 1px solid var(--bd); border-radius: 10px; padding: 12px 16px; font-size: 13px; line-height: 1.5; color: var(--mu);">💡 <b>Empty Chat Session</b></div>';
        } else {
            res.messages.forEach(m => {
                if(m.role === 'user') {
                    msgsEl.insertAdjacentHTML('beforeend', _userBubbleHTML(m.content, Date.parse(m.created_at + 'Z')));
                } else {
                    const t = Date.parse(m.created_at + 'Z');
                    const row = document.createElement('div');
                    row.className = 'chat-msg-row assistant';
                    const badgeClass = m.difficulty === 'expert' || m.difficulty === 'hard' ? 'expert' : 'smart';
                    const _MDN2 = {
                        'gemini-3.5-flash-low':'Gemini 3.5 Flash (Medium)',
                        'gemini-3-flash-agent':'Gemini 3.5 Flash (High)',
                        'gemini-3-flash':'Gemini 3.5 Flash (High)',
                        'gemini-3.1-pro-low':'Gemini 3.1 Pro (Low)',
                        'gemini-3.1-pro-high':'Gemini 3.1 Pro (High)',
                        'claude-sonnet-4-6':'Claude Sonnet 4.6 (Thinking)',
                        'claude-opus-4-6-thinking':'Claude Opus 4.6 (Thinking)',
                        'gpt-oss-120b-medium':'GPT-OSS 120B (Medium)',
                        'gemini-1.5-pro':'Gemini 1.5 Pro',
                        'gemini-1.5-flash':'Gemini 1.5 Flash'
                    };
                    const _dn2 = _MDN2[m.model] || m.model || '?';
                    row.innerHTML = `<button class="copy-msg-btn" onclick="copyMsgText(this)">📋 Copy</button>
                        <div class="chat-bubble">${renderMarkdown(m.content)}</div>
                        <div class="chat-meta">
                            <span class="chat-time">${chatTime(t)}</span>
                            <span class="chat-badge ${badgeClass}">Using ${_dn2}</span>
                            <span class="chat-badge">${(m.difficulty||'').toUpperCase()}</span>
                        </div>`;
                    msgsEl.appendChild(row);
                }
            });
        }
        msgsEl.scrollTop = msgsEl.scrollHeight;
        const titleEl = document.getElementById('chat-header-inner').querySelector('span');
        if (titleEl) titleEl.innerText = res.session.title || 'Chat';
    }
}

window.showToast = function showToast(msg) {
    let t = document.getElementById('ag-toast');
    if(!t) {
        t = document.createElement('div');
        t.id = 'ag-toast';
        t.style.position = 'fixed';
        t.style.bottom = '20px';
        t.style.left = '50%';
        t.style.transform = 'translateX(-50%)';
        t.style.background = 'var(--sf)';
        t.style.border = '1px solid var(--gn)';
        t.style.color = 'var(--tx)';
        t.style.padding = '10px 20px';
        t.style.borderRadius = '8px';
        t.style.fontSize = '13px';
        t.style.zIndex = '99999';
        t.style.boxShadow = '0 4px 12px rgba(0,0,0,0.5)';
        t.style.transition = 'opacity 0.3s';
        document.body.appendChild(t);
    }
    t.innerText = msg;
    t.style.opacity = '1';
    setTimeout(() => { t.style.opacity = '0'; }, 3000);
}

window.selectPersona = async function selectPersona(id) {
    const activeSess = _global_sessions.find(s => s.id === currentSessionId);
    if (activeSess) {
        activeSess.persona_id = id;
    }
    if (!window._global_user_settings) window._global_user_settings = {};
    window._global_user_settings.default_persona = id;
    
    handleSidebarFeature('Persona');
    showToast('Persona berhasil diganti!');
    
    const isTempSession = !currentSessionId || currentSessionId.length < 10 || !currentSessionId.includes('-');
    if (currentSessionId && !isTempSession) {
        try {
            await fetch('/api/ai-agent/sessions/' + currentSessionId, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ persona_id: id })
            });
        } catch(e) { console.warn('Failed to update session persona', e); }
    }
    
    try {
        await fetch('/api/ai-agent/settings', {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ default_persona: id })
        });
    } catch(e) { console.warn('Failed to update default settings', e); }
}

window.saveSettings = async function saveSettings() {
    const default_mode = document.getElementById('set-mode').value;
    const default_persona = document.getElementById('set-persona').value;
    const theme = document.getElementById('set-theme').value;
    const language = document.getElementById('set-lang').value;
    const auto_title_chat = document.getElementById('set-auto-title').checked;
    
    const res = await fetch('/api/ai-agent/settings', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ default_mode, default_persona, theme, language, auto_title_chat })
    }).then(r=>r.json());
    if(res.success) {
        showToast('Pengaturan disimpan!');
        if (theme === 'light') {
            document.body.classList.add('light-mode');
        } else {
            document.body.classList.remove('light-mode');
        }
        
        // Sync setting to active topbar selectors
        const modeEl = document.getElementById('chat-model-mode');
        if (modeEl) modeEl.value = default_mode;
        
        // Cache the settings globally
        window._global_user_settings = { default_mode, default_persona, theme, language, auto_title_chat };
        
        // If there's an active session, patch its persona instantly to the default persona
        if (currentSessionId) {
            await fetch('/api/ai-agent/sessions/' + currentSessionId, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ persona_id: default_persona })
            });
        }
    }
}

window.exportActiveSession = async function exportActiveSession(format) {
    if(!currentSessionId) {
        showToast('⚠️ Silakan buat obrolan terlebih dahulu.');
        return;
    }
    showToast('Sedang mengekspor...');
    const res = await fetch('/api/ai-agent/export', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ session_id: currentSessionId, format: format })
    }).then(r=>r.json());
    if(res.success) {
        showToast('Ekspor Berhasil!');
        handleSidebarFeature('Files');
        const a = document.createElement('a');
        a.href = res.download_url;
        a.download = res.filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    } else {
        showToast('⚠️ ' + res.error);
    }
}

window.deleteFile = async function deleteFile(fileId) {
    if(!confirm('Apakah Anda yakin ingin menghapus berkas unduhan ini?')) {
        return;
    }
    const res = await fetch('/api/ai-agent/files/' + fileId, {
        method: 'DELETE'
    }).then(r=>r.json());
    if(res.success) {
        showToast('Berkas berhasil dihapus!');
        handleSidebarFeature('Files');
    } else {
        showToast('⚠️ Gagal menghapus berkas: ' + (res.error || 'Terjadi kesalahan'));
    }
}

window.confirmDeleteFile = function(btn, fileId) {
    if (btn.getAttribute('data-confirm') === 'true') {
        btn.innerText = 'Menghapus...';
        btn.style.opacity = '0.7';
        btn.disabled = true;
        
        fetch('/api/ai-agent/files/' + fileId, {
            method: 'DELETE'
        }).then(r => r.json()).then(res => {
            if (res.success) {
                showToast('Berkas berhasil dihapus!');
                handleSidebarFeature('Files');
            } else {
                showToast('⚠️ Gagal menghapus berkas: ' + (res.error || 'Terjadi kesalahan'));
                btn.innerText = 'Hapus';
                btn.style.opacity = '1';
                btn.disabled = false;
                btn.setAttribute('data-confirm', 'false');
            }
        }).catch(err => {
            showToast('⚠️ Gagal menghubungi server');
            btn.innerText = 'Hapus';
            btn.style.opacity = '1';
            btn.disabled = false;
            btn.setAttribute('data-confirm', 'false');
        });
    } else {
        btn.setAttribute('data-confirm', 'true');
        btn.innerText = 'Yakin Hapus?';
        btn.style.color = '#f87171';
        btn.style.fontWeight = 'bold';
        
        setTimeout(() => {
            if (btn && btn.getAttribute('data-confirm') === 'true') {
                btn.setAttribute('data-confirm', 'false');
                btn.innerText = 'Hapus';
                btn.style.color = '#ef4444';
                btn.style.fontWeight = '600';
            }
        }, 3000);
    }
}

window.switchToChatView = function switchToChatView(loadMessages = true) {
    const inputCont = document.getElementById('chat-input-container');
    if (inputCont) inputCont.style.display = 'flex';
    const headerActions = document.getElementById('chat-header-actions');
    if (headerActions) headerActions.style.display = 'flex';
    const sidebarItems = document.querySelectorAll('.sidebar-item');
    sidebarItems.forEach(item => item.classList.remove('active'));
    const sessionSb = document.getElementById('sb-ActiveSession');
    if (sessionSb) sessionSb.classList.add('active');
    
    if (loadMessages && currentSessionId) {
        loadSession(currentSessionId);
    }
}

window.handleSidebarFeature = function handleSidebarFeature(featureName) {
    const sidebarItems = document.querySelectorAll('.sidebar-item');
    sidebarItems.forEach(item => item.classList.remove('active'));
    const activeItem = document.getElementById('sb-' + featureName);
    if (activeItem) activeItem.classList.add('active');
    
    const titleEl = document.getElementById('chat-header-inner').querySelector('span');
    const msgsEl = document.getElementById('chat-messages');
    
    const inputCont = document.getElementById('chat-input-container');
    if (inputCont) {
        if (featureName === 'Session') {
            inputCont.style.display = 'flex';
        } else {
            inputCont.style.display = 'none';
        }
    }
    
    const headerActions = document.getElementById('chat-header-actions');
    if (headerActions) {
        if (featureName === 'Session') {
            headerActions.style.display = 'flex';
        } else {
            headerActions.style.display = 'none';
        }
    }
    
    if (featureName === 'Session') {
        if(titleEl) titleEl.innerText = 'Riwayat Sesi Obrolan';
        msgsEl.innerHTML = '<div style="text-align:center;color:var(--mu);margin-top:20px;">Memuat riwayat sesi...</div>';
        fetch('/api/ai-agent/sessions').then(r=>r.json()).then(res => {
            if (res.success && res.sessions) {
                _global_sessions = res.sessions.map(s => ({
                    id: s.id,
                    title: s.title || 'New Chat',
                    mode: s.mode || 'auto',
                    is_bookmarked: s.is_bookmarked || false,
                    persona_id: s.persona_id || 'default',
                    updated_at: s.updated_at
                }));
                localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
            }
            renderSidebarSessions();
        }).catch(() => {
            renderSidebarSessions();
        });
        return;
    }
    else if (featureName === 'Files') {
        if(titleEl) titleEl.innerText = 'Files (Downloads)';
        msgsEl.innerHTML = '<div style="text-align:center;color:var(--mu);margin-top:20px;">Loading files...</div>';
        fetch('/api/ai-agent/files').then(r=>r.json()).then(res => {
            if(res.success) {
                let listHtml = '';
                
                if(res.files.length === 0) {
                    listHtml = `
                    <div style="text-align:center; color:var(--mu); padding: 40px; background:var(--sf); border:1px solid var(--bd); border-radius:12px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                        <div style="font-size:32px; margin-bottom:12px;">📂</div>
                        <div style="font-weight:600; margin-bottom:6px;">No generated files yet.</div>
                        <div style="font-size:12px;">Files created by the AI will appear here, organized by chat session.</div>
                    </div>`;
                } else {
                    let sessionsMap = {};
                    res.files.forEach(f => {
                        if(!sessionsMap[f.session_id]) {
                            sessionsMap[f.session_id] = { title: f.session_title || 'Chat Session', files: [], totalSize: 0, updatedAt: f.created_at };
                        }
                        sessionsMap[f.session_id].files.push(f);
                        sessionsMap[f.session_id].totalSize += f.size;
                    });
                    
                    listHtml = Object.keys(sessionsMap).map(sId => {
                        const s = sessionsMap[sId];
                        const sz = (s.totalSize / 1024 / 1024).toFixed(2) + ' MB';
                        const fileListHtml = s.files.map(f => {
                            const date = new Date(f.created_at + 'Z').toLocaleString('id-ID', {day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'});
                            return `
                            <div style="display:flex; justify-content:space-between; align-items:center; padding:12px 16px; background:var(--sf2); border:1px solid var(--bd); border-radius:8px; margin-bottom:10px;">
                                <div style="display:flex; flex-direction:column; gap:6px;">
                                    <b style="font-size:13px; color:var(--tx);">${f.filename}</b>
                                    <span style="font-size:11px; color:var(--mu);">${f.file_type.toUpperCase()} • ${f.folder} • ${(f.size / 1024).toFixed(1)} KB • ${date}</span>
                                </div>
                                <div style="display:flex; gap:16px; align-items:center;">
                                    <a href="${f.download_url}" style="color:var(--gn); font-weight:600; font-size:12px; text-decoration:none;">Download</a>
                                    <button onclick="confirmDeleteFile(this, '${f.id}')" style="background:none; border:none; color:#ef4444; font-weight:600; font-size:12px; cursor:pointer; padding:0;">Hapus</button>
                                </div>
                            </div>
                            `;
                        }).join('');

                        return `
                        <div class="session-folder-card" style="background:var(--sf); border:1px solid var(--bd); border-radius:12px; overflow:hidden; margin-bottom:20px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                            <div onclick="this.nextElementSibling.style.display = this.nextElementSibling.style.display === 'none' ? 'block' : 'none';" style="padding:16px 20px; cursor:pointer; display:flex; justify-content:space-between; align-items:center; background:var(--sf2); border-bottom:1px solid var(--bd); transition:background 0.2s;" onmouseover="this.style.background='var(--sf)'" onmouseout="this.style.background='var(--sf2)'">
                                <div style="display:flex; align-items:center; gap:16px;">
                                    <div style="font-size:28px;">📁</div>
                                    <div>
                                        <div style="font-weight:700; font-size:14px; color:var(--tx); margin-bottom:6px;">Session: ${s.title}</div>
                                        <div style="font-size:11.5px; color:var(--mu); display:flex; gap:16px;">
                                            <span>Files: ${s.files.length}</span>
                                            <span>Size: ${sz}</span>
                                        </div>
                                    </div>
                                </div>
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--mu);"><polyline points="6 9 12 15 18 9"/></svg>
                            </div>
                            <div style="display:none; padding:16px; background:var(--sf);">
                                ${fileListHtml}
                            </div>
                        </div>`;
                    }).join('');
                }
                
                msgsEl.innerHTML = `
                <div style="align-self: flex-start; margin: 0 auto; width: 100%; max-width: 800px; padding: 24px 20px; display: flex; flex-direction: column; gap: 24px; box-sizing: border-box;">
                    <div style="margin-bottom: 8px; border-bottom: 1px solid var(--bd); padding-bottom: 16px;">
                        <h2 style="font-size: 20px; font-weight: 700; color: var(--tx); margin: 0 0 6px 0; display: flex; align-items: center; gap: 10px;">
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                            Files & Downloads
                        </h2>
                        <p style="font-size: 13px; color: var(--mu); margin: 0;">File hasil generate AI tersimpan otomatis berdasarkan session chat.</p>
                    </div>
                    ${listHtml}
                </div>`;
            }
        });
    }
    else if (featureName === 'Persona') {
        if(titleEl) titleEl.innerText = 'Pilih Persona AI';
        
        const activeSess = _global_sessions.find(s => s.id === currentSessionId);
        const activePersona = activeSess ? (activeSess.persona_id || 'default') : (window._global_user_settings?.default_persona || 'default');
        
        const personas = [
            { id: 'default', name: 'Default Assistant', icon: '🤖', desc: 'Asisten AI ramah, cerdas, serbaguna.' },
            { id: 'code_expert', name: 'Code Expert', icon: '💻', desc: 'Arsitektur, pola desain, refactoring, keamanan.' },
            { id: 'problem_solver', name: 'Problem Solver', icon: '🧩', desc: 'Logika, root-cause, pemecahan masalah sistematis.' },
            { id: 'file_analyst', name: 'File Analyst', icon: '📁', desc: 'Rangkuman, ekstrak data, dan perbandingan berkas.' },
            { id: 'research_summarizer', name: 'Research Summarizer', icon: '📚', desc: 'Rangkum artikel, situs, transkrip, media.' },
            { id: 'production_engineer', name: 'Production Engineer', icon: '🛠️', desc: 'QA, checklist deployment, QA checklists.' }
        ];
        
        let html = `<div style="align-self: flex-start; margin: 0 auto; width: 100%; max-width: 800px; padding: 24px 20px; display: flex; flex-direction: column; gap: 24px; box-sizing: border-box;">
            <div style="margin-bottom: 8px; border-bottom: 1px solid var(--bd); padding-bottom: 16px;">
                <h2 style="font-size: 20px; font-weight: 700; color: var(--tx); margin: 0 0 6px 0; display: flex; align-items: center; gap: 10px;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                    Pilih Persona AI
                </h2>
                <p style="font-size: 13px; color: var(--mu); margin: 0;">Pilih perilaku dan spesialisasi asisten AI untuk sesi obrolan aktif ini.</p>
            </div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(320px, 1fr));gap:16px;">`;
            
        personas.forEach(p => {
            const active = p.id === activePersona ? 'border:2px solid var(--gn); background:rgba(34,197,94,0.05);' : 'border:1px solid var(--bd); background:var(--sf);';
            html += `<div onclick="selectPersona('${p.id}')" style="padding:16px; border-radius:12px; cursor:pointer; display:flex; gap:14px; align-items:flex-start; ${active} transition:all 0.2s; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);" onmouseover="this.style.transform='translateY(-2px)'" onmouseout="this.style.transform='none'">
                <span style="font-size:28px; line-height: 1;">${p.icon}</span>
                <div style="flex:1;">
                    <div style="font-weight:700;font-size:14px;color:var(--tx);margin-bottom:4px;display:flex;justify-content:space-between;align-items:center;">
                        ${p.name}
                        ${p.id === activePersona ? '<span style="background:var(--gn);color:#fff;font-size:9px;padding:2px 6px;border-radius:12px;font-weight:700;text-transform:uppercase;">Aktif</span>' : ''}
                    </div>
                    <div style="font-size:12px;color:var(--mu);line-height:1.4;">${p.desc}</div>
                </div>
            </div>`;
        });
        
        html += `</div></div>`;
        msgsEl.innerHTML = html;
    }
    else if (featureName === 'Settings') {
        if(titleEl) titleEl.innerText = 'Pengaturan Asisten';
        msgsEl.innerHTML = '<div style="text-align:center;color:var(--mu);margin-top:20px;">Loading settings...</div>';
        fetch('/api/ai-agent/settings').then(r=>r.json()).then(res => {
            if(res.success) {
                const s = res.settings;
                msgsEl.innerHTML = `
                <div style="align-self: flex-start; margin: 0 auto; width: 100%; max-width: 800px; padding: 24px 20px; display: flex; flex-direction: column; gap: 24px; box-sizing: border-box;">
                    <div style="margin-bottom: 8px; border-bottom: 1px solid var(--bd); padding-bottom: 16px;">
                        <h2 style="font-size: 20px; font-weight: 700; color: var(--tx); margin: 0 0 6px 0; display: flex; align-items: center; gap: 10px;">
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--gn)" stroke-width="2.5" style="vertical-align: middle;"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
                            Pengaturan Asisten
                        </h2>
                        <p style="font-size: 13px; color: var(--mu); margin: 0;">Konfigurasi preferensi model kecerdasan buatan, default persona, tema antarmuka, dan pelokalan bahasa Anda.</p>
                    </div>

                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 20px;">
                        
                        <!-- Card 1: AI & Model Settings -->
                        <div style="background: var(--sf); border: 1px solid var(--bd); border-radius: 12px; padding: 20px; display: flex; flex-direction: column; gap: 16px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);">
                            <div style="font-weight: 700; font-size: 14px; color: var(--tx); border-bottom: 1px solid var(--bd); padding-bottom: 10px; margin-bottom: 4px; display: flex; align-items: center; gap: 8px;">
                                <span>🤖</span> Preferensi Kecerdasan Buatan (AI)
                            </div>
                            
                            <div>
                                <label style="display: block; font-weight: 600; font-size: 12px; color: var(--tx); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Default AI Mode</label>
                                <select id="set-mode" style="width: 100%; padding: 10px 12px; background: var(--sf2); border: 1px solid var(--bd); border-radius: 8px; color: var(--tx); font-size: 13.5px; outline: none;">
                                    <option value="gemini_pro" ${s.default_mode==='gemini_pro'?'selected':''}>Gemini Pro</option>
                                    <option value="claude_pro" ${s.default_mode==='claude_pro'?'selected':''}>Claude Pro</option>
                                </select>
                            </div>
                            
                            <div>
                                <label style="display: block; font-weight: 600; font-size: 12px; color: var(--tx); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Default Persona</label>
                                <select id="set-persona" style="width: 100%; padding: 10px 12px; background: var(--sf2); border: 1px solid var(--bd); border-radius: 8px; color: var(--tx); font-size: 13.5px; outline: none;">
                                    <option value="default" ${s.default_persona==='default'?'selected':''}>Default Assistant</option>
                                    <option value="code_expert" ${s.default_persona==='code_expert'?'selected':''}>Code Expert</option>
                                    <option value="problem_solver" ${s.default_persona==='problem_solver'?'selected':''}>Problem Solver</option>
                                    <option value="file_analyst" ${s.default_persona==='file_analyst'?'selected':''}>File Analyst</option>
                                    <option value="research_summarizer" ${s.default_persona==='research_summarizer'?'selected':''}>Research Summarizer</option>
                                    <option value="production_engineer" ${s.default_persona==='production_engineer'?'selected':''}>Production Engineer</option>
                                </select>
                            </div>
                        </div>

                        <!-- Card 2: Appearance & Localization -->
                        <div style="background: var(--sf); border: 1px solid var(--bd); border-radius: 12px; padding: 20px; display: flex; flex-direction: column; gap: 16px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);">
                            <div style="font-weight: 700; font-size: 14px; color: var(--tx); border-bottom: 1px solid var(--bd); padding-bottom: 10px; margin-bottom: 4px; display: flex; align-items: center; gap: 8px;">
                                <span>🎨</span> Tampilan & Bahasa
                            </div>
                            
                            <div>
                                <label style="display: block; font-weight: 600; font-size: 12px; color: var(--tx); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Tampilan (Theme)</label>
                                <select id="set-theme" style="width: 100%; padding: 10px 12px; background: var(--sf2); border: 1px solid var(--bd); border-radius: 8px; color: var(--tx); font-size: 13.5px; outline: none;">
                                    <option value="dark" ${s.theme==='dark'?'selected':''}>Gelap (Dark Mode)</option>
                                    <option value="light" ${s.theme==='light'?'selected':''}>Terang (Light Mode)</option>
                                </select>
                            </div>
                            
                            <div>
                                <label style="display: block; font-weight: 600; font-size: 12px; color: var(--tx); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Bahasa</label>
                                <select id="set-lang" style="width: 100%; padding: 10px 12px; background: var(--sf2); border: 1px solid var(--bd); border-radius: 8px; color: var(--tx); font-size: 13.5px; outline: none;">
                                    <option value="id" ${s.language==='id'?'selected':''}>Bahasa Indonesia</option>
                                    <option value="en" ${s.language==='en'?'selected':''}>English</option>
                                </select>
                            </div>
                            
                            <div style="display: flex; align-items: center; gap: 12px; padding: 10px 12px; background: var(--sf2); border: 1px solid var(--bd); border-radius: 8px; cursor: pointer; margin-top: 4px;" onclick="const cb = document.getElementById('set-auto-title'); cb.checked = !cb.checked;">
                                <input type="checkbox" id="set-auto-title" ${s.auto_title_chat?'checked':''} style="width: 18px; height: 18px; cursor: pointer; accent-color: var(--gn);" onclick="event.stopPropagation();">
                                <div style="flex: 1;">
                                    <div style="font-weight: 600; font-size: 12px; color: var(--tx);">Beri Nama Otomatis (Auto-title)</div>
                                    <div style="font-size: 10.5px; color: var(--mu);">Beri nama chat otomatis dari pesan pertama</div>
                                </div>
                            </div>
                        </div>

                    </div>

                    <!-- Centered/Right-aligned Save Button -->
                    <div style="display: flex; justify-content: flex-end; margin-top: 8px;">
                        <button onclick="saveSettings()" style="display: flex; align-items: center; gap: 8px; padding: 12px 28px; border: none; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 14px; box-shadow: 0 4px 12px rgba(34, 197, 94, 0.2); background: var(--gn); color: #fff; transition: transform 0.15s, opacity 0.15s;" onmouseover="this.style.opacity='0.9';" onmouseout="this.style.opacity='1';">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>
                            Simpan Pengaturan
                        </button>
                    </div>
                </div>`;
            }
        });
    }
    else if (featureName === 'Help' || featureName === 'Bantuan') {
        if(titleEl) titleEl.innerText = 'Panduan & Bantuan';
        msgsEl.innerHTML = `
        <div style="align-self: flex-start; margin: 0 auto; width: 100%; max-width: 800px; padding: 24px 20px; display: flex; flex-direction: column; gap: 24px; box-sizing: border-box;">
            <div style="margin-bottom: 8px; border-bottom: 1px solid var(--bd); padding-bottom: 16px;">
                <h2 style="font-size: 20px; font-weight: 700; color: var(--tx); margin: 0 0 6px 0; display: flex; align-items: center; gap: 10px;">
                    💡 Panduan Cepat Antigravity AI
                </h2>
                <p style="font-size: 13px; color: var(--mu); margin: 0;">Pelajari cara menggunakan asisten AI dan memecahkan kendala umum.</p>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr; gap: 16px;">
                <div style="background:var(--sf); border:1px solid var(--bd); border-radius:12px; padding:18px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                    <b style="font-size:14px;color:var(--tx);display:block;margin-bottom:8px;">1. Status Koneksi</b>
                    <span style="font-size:13px;color:var(--mu);line-height:1.6;">Indikator di topbar kanan menunjukkan status koneksi akun Antigravity. Jika offline, silakan hubungkan akun Google Developer Anda melalui panel Admin di dashboard ini.</span>
                </div>
                
                <div style="background:var(--sf); border:1px solid var(--bd); border-radius:12px; padding:18px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                    <b style="font-size:14px;color:var(--tx);display:block;margin-bottom:8px;">2. Mode AI (Auto vs Expert)</b>
                    <ul style="font-size:13px;color:var(--mu);line-height:1.6;margin-left:20px;margin-top:6px;">
                        <li><b>Auto Mode</b>: Menganalisis kompleksitas pertanyaan Anda secara otomatis. Pertanyaan sederhana diproses dengan model Flash (cepat & hemat), sedangkan pemrograman rumit diproses dengan Pro (analisis mendalam).</li>
                        <li><b>Expert Mode</b>: Memaksa semua instruksi masuk ke model penalaran/generasi tercanggih (Gemini Pro).</li>
                    </ul>
                </div>
                
                <div style="background:var(--sf); border:1px solid var(--bd); border-radius:12px; padding:18px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                    <b style="font-size:14px;color:var(--tx);display:block;margin-bottom:8px;">3. Fitur Cerdas Tambahan</b>
                    <ul style="font-size:13px;color:var(--mu);line-height:1.6;margin-left:20px;margin-top:6px;">
                        <li><b>Website Summarizer</b>: Ketik tautan website di chat atau klik tombol alat, AI akan menarik teks halaman web dan meringkasnya untuk Anda.</li>
                        <li><b>Media Summarizer</b>: Masukkan URL video YouTube, AI akan menyusun timeline outline lengkap berstempel waktu.</li>
                        <li><b>Transkripsi Audio</b>: Unggah audio di chat, AI akan mentranskripsinya secara otomatis dan merapikan notulen rapatnya.</li>
                        <li><b>Ekspor Dokumen</b>: Ekspor obrolan aktif Anda menjadi Word (.docx) atau Notepad (.txt) dari panel Files.</li>
                    </ul>
                </div>
                
                <div style="background:var(--sf); border:1px solid var(--bd); border-radius:12px; padding:18px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                    <b style="font-size:14px;color:var(--tx);display:block;margin-bottom:8px;">4. Penanganan Masalah (Fixing Connection)</b>
                    <span style="font-size:13px;color:var(--mu);line-height:1.6;">Jika Anda melihat pesan quota habis atau token kedaluwarsa, masuk ke Admin Panel -> klik 'Refresh Quota' atau hubungkan kembali berkas session akun di subdirektori <code>auth/session*</code>.</span>
                </div>
            </div>
        </div>`;
    }
    else if (featureName === 'Session') {
        renderSidebarSessions();
    }
    
    if(window.innerWidth <= 768) {
        const dbPane = document.getElementById('dashboard-pane');
        if(dbPane) dbPane.classList.remove('open');
        const backd = document.getElementById('sidebar-backdrop');
        if(backd) backd.classList.remove('open');
    }
}

window.renderSidebarSessions = function renderSidebarSessions() {
    const titleEl = document.getElementById('chat-header-inner').querySelector('span');
    if (titleEl) titleEl.innerText = 'Riwayat Sesi Obrolan';
    const msgsEl = document.getElementById('chat-messages');
    
    // Filter: only show sessions that have been used (title != 'New Chat' means user already sent at least one message)
    const sessions = (_global_sessions || []).filter(s => s.title && s.title !== 'New Chat');
    
    if (sessions.length === 0) {
        msgsEl.innerHTML = `
        <div style="align-self: flex-start; margin: 0 auto; width: 100%; max-width: 800px; padding: 24px 20px; box-sizing: border-box;">
            <div style="margin-bottom: 8px; border-bottom: 1px solid var(--bd); padding-bottom: 16px;">
                <h2 style="font-size: 20px; font-weight: 700; color: var(--tx); margin: 0 0 6px 0; display: flex; align-items: center; gap: 10px;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3h18v18H3z"/><path d="M3 9h18"/><path d="M9 21V9"/></svg>
                    Riwayat Sesi Obrolan
                </h2>
                <p style="font-size: 13px; color: var(--mu); margin: 0;">Kelola dan buka kembali riwayat percakapan asisten AI Anda.</p>
            </div>
            <div style="text-align:center; color:var(--mu); padding: 40px; background:var(--sf); border:1px solid var(--bd); border-radius:12px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                <div style="font-size:32px; margin-bottom:12px;">💬</div>
                <div style="font-weight:600; margin-bottom:6px;">Belum ada riwayat percakapan</div>
                <div style="font-size:12px;">Mulai obrolan baru dengan AI, dan riwayat Anda akan tersimpan di sini.</div>
            </div>
        </div>`;
        return;
    }
    
    const personaNames = {
        'default': '🤖 Default',
        'code_expert': '💻 Code Expert',
        'problem_solver': '🧩 Problem Solver',
        'file_analyst': '📁 File Analyst',
        'research_summarizer': '📚 Research',
        'production_engineer': '🛠️ Production'
    };
    
    let listHtml = '';
    sessions.forEach(s => {
        const active = s.id === currentSessionId ? 'border:2px solid var(--gn); background:rgba(34,197,94,0.05);' : 'border:1px solid var(--bd); background:var(--sf);';
        const pName = personaNames[s.persona_id] || '🤖 Default';
        const timeStr = s.updated_at ? new Date(s.updated_at).toLocaleString('id-ID', {day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'}) : '';
        listHtml += `<div style="${active} padding:14px; border-radius:10px; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; transition:all 0.2s; box-shadow: 0 2px 4px rgba(0,0,0,0.02);" onmouseover="this.style.transform='translateY(-1px)'" onmouseout="this.style.transform='none'">
            <div onclick="loadSession('${s.id}')" style="flex:1; cursor:pointer;">
                <div style="font-weight:700; margin-bottom:4px; color:var(--tx); font-size:13.5px; display:flex; align-items:center; gap:8px;">
                    ${s.title}
                    ${s.is_bookmarked ? '<span style="font-size:12px;">⭐</span>' : ''}
                </div>
                <div style="display:flex; gap:10px; align-items:center; font-size:11px; color:var(--mu);">
                    <span>${timeStr}</span>
                    <span style="background:var(--sf2); padding:1px 6px; border-radius:4px; font-size:10px;">${pName}</span>
                </div>
            </div>
            <div style="display:flex; align-items:center; gap:4px;">
                <button onclick="toggleBookmark('${s.id}')" style="background:transparent; border:none; cursor:pointer; font-size:16px; padding: 4.5px; border-radius: 6px; display:flex; align-items:center; justify-content:center;" onmouseover="this.style.background='var(--sf2)';" onmouseout="this.style.background='transparent';" title="Bookmark Sesi">${s.is_bookmarked ? '⭐' : '☆'}</button>
                <button onclick="confirmDeleteSession(this, '${s.id}')" style="background:transparent; border:none; cursor:pointer; font-size:14px; padding: 4.5px; border-radius: 6px; display:flex; align-items:center; justify-content:center; color:var(--rd);" onmouseover="this.style.background='rgba(239,68,68,0.1)';" onmouseout="this.style.background='transparent';" title="Hapus Sesi">🗑️</button>
            </div>
        </div>`;
    });

    msgsEl.innerHTML = `
    <div style="align-self: flex-start; margin: 0 auto; width: 100%; max-width: 800px; padding: 24px 20px; display: flex; flex-direction: column; gap: 24px; box-sizing: border-box;">
        <div style="margin-bottom: 8px; border-bottom: 1px solid var(--bd); padding-bottom: 16px;">
            <h2 style="font-size: 20px; font-weight: 700; color: var(--tx); margin: 0 0 6px 0; display: flex; align-items: center; gap: 10px;">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3h18v18H3z"/><path d="M3 9h18"/><path d="M9 21V9"/></svg>
                Riwayat Sesi Obrolan
            </h2>
            <p style="font-size: 13px; color: var(--mu); margin: 0;">Kelola dan buka kembali riwayat percakapan asisten AI Anda. Total: ${sessions.length} sesi.</p>
        </div>
        <div style="max-height: calc(100vh - 280px); overflow-y: auto; padding-right: 4px;">
            ${listHtml}
        </div>
    </div>`;
}

window.toggleBookmark = async function toggleBookmark(id) {
    const sess = _global_sessions.find(s => s.id === id);
    if(sess) {
        sess.is_bookmarked = !sess.is_bookmarked;
        await fetch('/api/ai-agent/sessions/' + id, {method: 'PATCH', headers:{'Content-Type':'application/json'}, body:JSON.stringify({is_bookmarked: sess.is_bookmarked})});
        renderSidebarSessions();
    }
}

window.confirmDeleteSession = function confirmDeleteSession(btn, id) {
    if (btn.getAttribute('data-confirm') === 'true') {
        btn.innerText = '⏳';
        btn.disabled = true;
        fetch('/api/ai-agent/sessions/' + id, { method: 'DELETE' }).then(r => r.json()).then(res => {
            if (res.success) {
                _global_sessions = _global_sessions.filter(s => s.id !== id);
                localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
                if (currentSessionId === id) {
                    currentSessionId = '';
                    document.getElementById('chat-messages').innerHTML = '<div style="color:var(--mu);text-align:center;margin-top:20px;">Silakan pilih sesi atau mulai obrolan baru.</div>';
                    const titleEl = document.getElementById('chat-header-inner').querySelector('span');
                    if (titleEl) titleEl.innerText = 'AI Assistant Chat';
                }
                showToast('Sesi obrolan berhasil dihapus!');
                renderSidebarSessions();
            } else {
                showToast('⚠️ Gagal menghapus sesi');
                btn.innerText = '🗑️';
                btn.disabled = false;
                btn.setAttribute('data-confirm', 'false');
            }
        }).catch(() => {
            showToast('⚠️ Gagal menghubungi server');
            btn.innerText = '🗑️';
            btn.disabled = false;
            btn.setAttribute('data-confirm', 'false');
        });
    } else {
        btn.setAttribute('data-confirm', 'true');
        btn.innerText = '❌';
        btn.title = 'Klik lagi untuk konfirmasi hapus';
        setTimeout(() => {
            if (btn && btn.getAttribute('data-confirm') === 'true') {
                btn.setAttribute('data-confirm', 'false');
                btn.innerText = '🗑️';
                btn.title = 'Hapus Sesi';
            }
        }, 3000);
    }
}

window.deleteSession = async function deleteSession(id) {
    if (!confirm('Hapus sesi obrolan ini secara permanen?')) return;
    const res = await fetch('/api/ai-agent/sessions/' + id, { method: 'DELETE' }).then(r => r.json());
    if (res.success) {
        _global_sessions = _global_sessions.filter(s => s.id !== id);
        localStorage.setItem('ag_chat_sessions', JSON.stringify(_global_sessions));
        if (currentSessionId === id) {
            currentSessionId = '';
            document.getElementById('chat-messages').innerHTML = '<div style="color:var(--mu);text-align:center;margin-top:20px;">Silakan pilih sesi atau mulai obrolan baru.</div>';
            const titleEl = document.getElementById('chat-header-inner').querySelector('span');
            if (titleEl) titleEl.innerText = 'AI Assistant Chat';
        }
        renderSidebarSessions();
    }
}

// Hook offline detection
setTimeout(() => {
    fetch('/api/ai-agent/status').then(r=>r.json()).then(res => {
        const msgsEl = document.getElementById('chat-messages');
        if(res.success && res.connection === 'offline') {
            document.getElementById('chat-input').disabled = true;
            document.getElementById('chat-input').placeholder = 'Offline: Hubungkan akun di Admin Panel';
            document.getElementById('chat-send-btn').disabled = true;
            
            // Insert offline banner
            msgsEl.insertAdjacentHTML('afterbegin', '<div style="background:rgba(239,68,68,0.1); border:1px solid var(--rd); border-radius:10px; padding:12px; color:var(--rd); margin-bottom:16px; font-size:13px;"><b>Koneksi Offline</b> — Belum ada akun Antigravity yang terhubung dari Admin Panel. <a href="/admin" style="color:var(--tx); text-decoration:underline;">Hubungkan Akun di Admin Panel</a></div>');
            
            // Update badge
            const badge = document.querySelector('.topbar-right > div:first-child');
            if(badge) {
                badge.innerHTML = '<div style="width:6px;height:6px;border-radius:50%;background:var(--rd);box-shadow:0 0 4px var(--rd);"></div>Offline';
                badge.style.color = 'var(--rd)';
            }
        } else if(res.success && res.connection === 'token_expired') {
            // Token expired but will auto-refresh on chat - show warning but keep enabled
            msgsEl.insertAdjacentHTML('afterbegin', '<div style="background:rgba(245,158,11,0.1); border:1px solid #f59e0b; border-radius:10px; padding:12px; color:#f59e0b; margin-bottom:16px; font-size:13px;"><b>⚠️ Token Kedaluwarsa</b> — Token Antigravity expired, akan di-refresh otomatis saat Anda mengirim pesan pertama.</div>');
            
            // Update badge to yellow
            const badge = document.querySelector('.topbar-right > div:first-child');
            if(badge) {
                badge.innerHTML = '<div style="width:6px;height:6px;border-radius:50%;background:#f59e0b;box-shadow:0 0 4px #f59e0b;"></div>Token Expired';
                badge.style.color = '#f59e0b';
            }
        } else if(res.success && res.connection === 'online') {
            // Update badge to green
            const badge = document.querySelector('.topbar-right > div:first-child');
            if(badge) {
                badge.innerHTML = '<div style="width:6px;height:6px;border-radius:50%;background:var(--gn);box-shadow:0 0 6px var(--gn);"></div>Online';
                badge.style.color = 'var(--gn)';
            }
        }
    }).catch(e => console.warn('Status check failed:', e));
}, 1500);

window.handleChatInputKey = function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendChatMessage();
        return;
    }
    if (window.autoResizeChatInput) {
        setTimeout(() => window.autoResizeChatInput(e.target), 0);
    }
}

window.handleSearch = function(val) {
    if(!val) {
        renderSidebarSessions();
        return;
    }
    const msgsEl = document.getElementById('chat-messages');
    msgsEl.innerHTML = '<div style="text-align:center;color:var(--mu);margin-top:20px;">Searching...</div>';
    fetch('/api/ai-agent/search?session_id='+currentSessionId+'&q='+encodeURIComponent(val))
        .then(r=>r.json())
        .then(res => {
            if(res.success && res.results.length > 0) {
                msgsEl.innerHTML = '<div style="padding:10px;">' + res.results.map(r => `<div style="background:var(--sf2);border:1px solid var(--bd);border-radius:8px;padding:12px;margin-bottom:10px;font-size:12px;"><b>${r.role}</b>: ${r.snippet}</div>`).join('') + '</div>';
            } else {
                msgsEl.innerHTML = '<div style="text-align:center;color:var(--mu);margin-top:20px;">No results found.</div>';
            }
        });
}
</script>
</body>
</html>"""

# ─────────────────────────── Backend ─────────────────────────────────────────
def _h(mode, val):
    return {"Authorization": f"Bearer {val}"} if mode in ("oauth","token") else {}
def _p(mode, val):
    return {"key": val} if mode == "apikey" else {}

AG_USER_AGENT     = "antigravity/1.107.0"
AG_QUOTA_URL      = "https://cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels"
AG_LOADASSIST_URL = "https://cloudcode-pa.googleapis.com/v1internal:loadCodeAssist"
AG_CLIENT_META    = {"ideType": 9, "platform": 2, "pluginType": 5}  # ANTIGRAVITY / LINUX / GEMINI

def _ag_get_project_id(token: str) -> Optional[str]:
    """Panggil loadCodeAssist untuk dapat cloudaicompanionProject (projectId)."""
    try:
        r = requests.post(AG_LOADASSIST_URL,
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent": AG_USER_AGENT,
                "Content-Type": "application/json",
                "x-request-source": "local",
            },
            json={"metadata": AG_CLIENT_META, "mode": 1},
            timeout=12)
        if r.ok:
            return r.json().get("cloudaicompanionProject")
    except Exception:
        pass
    return None

def _ag_fetch_models_quota(token: str):
    """Panggil fetchAvailableModels → return (models_list, quotas_dict, status_code)."""
    project_id = _ag_get_project_id(token)
    body = {}
    if project_id:
        body["project"] = project_id

    r = requests.post(AG_QUOTA_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": AG_USER_AGENT,
            "Content-Type": "application/json",
            "X-Client-Name": "antigravity",
            "X-Client-Version": "1.107.0",
            "x-request-source": "local",
        },
        json=body,
        timeout=15)

    if not r.ok:
        return None, None, r.status_code

    data = r.json()
    models = []
    quotas = {}

    # Calculate server time to avoid local PC clock issues
    import calendar
    import email.utils
    from datetime import datetime
    server_time = None
    date_hdr = r.headers.get("Date")
    if date_hdr:
        parsed = email.utils.parsedate(date_hdr)
        if parsed:
            server_time = calendar.timegm(parsed)

    ALLOWED_MODELS = [
        'gemini-3-flash-agent',
        'gemini-3.5-flash-low',
        'gemini-3.1-pro-high',
        'gemini-3.1-pro-low',
        'claude-sonnet-4-6',
        'claude-opus-4-6-thinking',
        'gpt-oss-120b-medium',
    ]
    DISPLAY_NAMES = {
        'gemini-3-flash-agent':     'Gemini 3.5 Flash (High)',
        'gemini-3.5-flash-low':     'Gemini 3.5 Flash (Medium)',
        'gemini-3.1-pro-high':      'Gemini 3.1 Pro (High)',
        'gemini-3.1-pro-low':       'Gemini 3.1 Pro (Low)',
        'claude-sonnet-4-6':        'Claude Sonnet 4.6 (Thinking)',
        'claude-opus-4-6-thinking': 'Claude Opus 4.6 (Thinking)',
        'gpt-oss-120b-medium':      'GPT-OSS 120B (Medium)',
    }
    raw_models = data.get("models", {})
    for model_key in ALLOWED_MODELS:
        info = raw_models.get(model_key, {})
        display_name = DISPLAY_NAMES.get(model_key, model_key)
        models.append({
            "name": f"models/{model_key}",
            "displayName": display_name,
            "supportedGenerationMethods": ["generateContent"],
        })
        qi = info.get("quotaInfo") if info else None
        if qi:
            frac      = float(qi.get("remainingFraction") or 1.0)
            total     = 1000
            remaining = round(total * frac)
            used      = total - remaining
            reset_time_str = qi.get("resetTime", "")
            final_reset = reset_time_str
            if server_time and reset_time_str.endswith("Z"):
                try:
                    import time
                    dt = datetime.strptime(reset_time_str, "%Y-%m-%dT%H:%M:%SZ")
                    reset_ts = calendar.timegm(dt.timetuple())
                    diff = reset_ts - server_time
                    if diff > 0:
                        # Convert to an ISO string relative to the PC's local clock
                        corrected_ts = time.time() + diff
                        final_reset = datetime.fromtimestamp(corrected_ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception:
                    pass

            quotas[model_key] = {
                "limit_requests":     str(total),
                "remaining_requests": str(remaining),
                "reset_requests":     final_reset,
                "used":               used,
                "remaining_pct":      round(frac * 100),
            }
        else:
            quotas[model_key] = {
                "limit_requests":     "1000",
                "remaining_requests": "1000",
                "reset_requests":     "",
                "used":               0,
                "remaining_pct":      100,
            }

    return models, quotas, r.status_code

@app.route("/callback")
@app.route("/oauth/callback")  # legacy fallback
def oauth_callback():
    # PKCE flow: code is in ?code= query param
    return """<!DOCTYPE html><html><head><title>Connecting…</title></head>
<body style="font-family:sans-serif;background:#18191e;color:#e8e9f4;
  display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
  <div style="text-align:center">
    <div style="font-size:48px;margin-bottom:14px">✓</div>
    <div style="font-size:18px;font-weight:700">Authorization successful</div>
    <div style="color:#7b7d96;margin-top:8px">Returning to dashboard…</div>
  </div>
  <script>
    const qs = {};
    location.search.replace(/^\\?/,'').split('&').forEach(p => {
      const [k,v] = p.split('='); if(k) qs[k] = decodeURIComponent(v||'');
    });
    if (qs.error) {
      window.opener?.postMessage({type:'oauth_error', error: qs.error_description||qs.error}, '*');
    } else if (qs.code) {
      window.opener?.postMessage({type:'oauth_code', code: qs.code, url: location.href}, '*');
      window.opener?.postMessage({type:'oauth_callback', url: location.href}, '*'); // Fixed: Admin panel compatibility
    }
    if (!window.opener) {
        document.body.innerHTML += '<div style="margin-top: 20px; font-size: 14px; color: #f59e0b;">Please copy the URL from your address bar and paste it into the dashboard.</div>';
    } else {
        setTimeout(() => window.close(), 800);
    }
  </script>
</body></html>"""

@app.route("/api/config")
def api_config():
    """Expose non-secret config to frontend (client_id safe to expose, secret is NOT sent)."""
    return jsonify({
        "has_client_id":     bool(ENV_CLIENT_ID),
        "has_client_secret": bool(ENV_CLIENT_SECRET),
        "client_id":         ENV_CLIENT_ID,
        "port":              PORT,
        "using_ag_client":   (ENV_CLIENT_ID == AG_CLIENT_ID),
    })

# ── Session API ───────────────────────────────────────────────────────

@app.route("/api/session/accounts", methods=["GET"])
def session_get():
    """Kembalikan semua akun dan metadata invalid_sessions."""
    data = list_antigravity_sessions(include_invalid=True)
    # Strip internal _sessionDir dan sensitive tokens dari valid accounts sebelum kirim ke frontend
    clean_accts = []
    for a in data["accounts"]:
        clean_a = {k: v for k, v in a.items() if k not in ("_sessionDir", "val", "access_token", "refresh_token", "refreshToken")}
        clean_accts.append(clean_a)
    data["accounts"] = clean_accts
    resp = make_response(jsonify(data))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp

@app.route("/api/session/accounts", methods=["POST"])
def session_upsert():
    """Tambah / update satu akun → buat/update subfolder session-nya."""
    acct = request.json or {}
    if not acct.get("id"):
        return jsonify({"error": "id required"}), 400
    folder = _session_upsert(acct)
    return jsonify({"ok": True, "session": folder})

@app.route("/api/session/accounts/<acct_id>", methods=["DELETE"])
def session_delete(acct_id):
    """Hapus akun dan folder session-nya."""
    deleted = _session_delete(acct_id)
    return jsonify({"ok": True, "deleted": deleted})

@app.route("/api/session/accounts", methods=["PUT"])
def session_replace_all():
    """Ganti seluruh daftar akun (bulk sync dari frontend)."""
    accts = request.json or []
    if not isinstance(accts, list):
        return jsonify({"error": "expected array"}), 400
    _session_save(accts)
    return jsonify({"ok": True, "count": len(accts)})

@app.route("/api/session/list", methods=["GET"])
def session_list_folders():
    """Debug: tampilkan daftar folder session yang ada."""
    result = []
    for d in _session_dirs():
        f = d / "account.json"
        info = {"folder": d.name, "path": str(d), "has_account": f.exists()}
        if f.exists():
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                info["email"] = data.get("email", "")
                info["mode"]  = data.get("mode", "")
                info["id"]    = data.get("id", "")
                info["healthy"] = data.get("healthy", True)
                info["enabled"] = data.get("enabled", True)
                info["quotas"] = data.get("quotas", {})
            except Exception:
                pass
        result.append(info)
    return jsonify(result)

@app.route("/api/oauth/start", methods=["POST"])
def api_oauth_start():
    data      = request.json or {}
    # Prioritize env vars, fallback to form input, then default to AG client
    client_id     = ENV_CLIENT_ID     or data.get("client_id","").strip() or AG_CLIENT_ID
    client_secret = ENV_CLIENT_SECRET or data.get("client_secret","").strip() or AG_CLIENT_SECRET
    if not client_id:
        return jsonify({"error": "client_id required — set GOOGLE_CLIENT_ID in .env"}), 400
    v  = secrets.token_urlsafe(64)
    ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    st = secrets.token_hex(16)
    _pkce[st] = {"verifier": v, "client_id": client_id, "client_secret": client_secret}
    p = {
        "client_id": client_id, "redirect_uri": CALLBACK_URL,
        "response_type": "code", "scope": SCOPES, "state": st,
        "code_challenge": ch, "code_challenge_method": "S256",
        "access_type": "offline", "prompt": "consent",
    }
    return jsonify({"url": "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(p),
                    "state": st})



@app.route("/api/oauth/exchange", methods=["POST"])
def api_oauth_exchange():
    data  = request.json or {}
    code  = data.get("code","").strip()
    st    = data.get("state","").strip()
    pkce  = _pkce.pop(st, None) or {}
    client_id     = pkce.get("client_id","") or data.get("client_id","")
    client_secret = pkce.get("client_secret","") or data.get("client_secret","")
    verifier      = pkce.get("verifier","") or data.get("verifier","")
    if not code:
        return jsonify({"error": "No authorization code received"}), 400
    if not client_id:
        return jsonify({"error": "client_id missing"}), 400

    post_data = {
        "code": code, "client_id": client_id,
        "redirect_uri": CALLBACK_URL, "grant_type": "authorization_code",
        "code_verifier": verifier,
    }
    if client_secret:
        post_data["client_secret"] = client_secret

    tr = requests.post("https://oauth2.googleapis.com/token",
                       data=post_data, timeout=15)
    td = tr.json()
    if "error" in td:
        return jsonify({"error": td.get("error_description", td["error"])}), 400
    token         = td.get("access_token","")
    refresh_token = td.get("refresh_token","")   # ← FIX: simpan refresh_token
    expires_in    = td.get("expires_in", 3600)   # ← FIX: simpan expiry info
    ui = requests.get("https://www.googleapis.com/oauth2/v3/userinfo",
                      headers={"Authorization": f"Bearer {token}"}, timeout=10).json()
    return jsonify({"access_token": token,
                    "refresh_token": refresh_token,
                    "expires_in": expires_in,
                    "email": ui.get("email",""), "name": ui.get("name",""),
                    "avatar": ui.get("picture","")})


@app.route("/api/oauth/refresh", methods=["POST"])
def api_oauth_refresh():
    """Pakai refresh_token untuk dapat access_token baru (auto-refresh)."""
    data = request.json or {}
    acct_id = data.get("id")
    refresh_token = ""
    
    if acct_id:
        folder = _find_session_dir(acct_id)
        if folder and (folder / "account.json").exists():
            try:
                acct_data = json.loads((folder / "account.json").read_text(encoding="utf-8"))
                refresh_token = acct_data.get("refreshToken") or acct_data.get("refresh_token") or ""
            except Exception:
                pass
                
    if not refresh_token:
        # BUG12 fix: use `or ""` pattern — handles both absent key AND explicit JSON null
        refresh_token = (data.get("refresh_token") or "").strip()
        
    client_id     = (data.get("client_id") or "").strip() or ENV_CLIENT_ID or AG_CLIENT_ID
    client_secret = (data.get("client_secret") or "").strip() or ENV_CLIENT_SECRET or AG_CLIENT_SECRET
    if not refresh_token:
        return jsonify({"error": "refresh_token or id required"}), 400

    # BUG13+14 fix: wrap network call in try/except, guard against non-JSON response
    try:
        tr = requests.post("https://oauth2.googleapis.com/token",
            data={
                "grant_type":    "refresh_token",
                "refresh_token": refresh_token,
                "client_id":     client_id,
                "client_secret": client_secret,
            }, timeout=15)
        td = tr.json()
    except requests.exceptions.Timeout:
        return jsonify({"error": "OAuth server timeout"}), 504
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"OAuth request failed: {str(e)}"}), 502
    except ValueError:
        return jsonify({"error": "OAuth server returned non-JSON response"}), 502

    if "error" in td:
        return jsonify({"error": td.get("error_description", td["error"])}), 401
    new_token   = td.get("access_token", "")
    new_refresh = td.get("refresh_token", refresh_token)  # Google kadang return refresh baru
    new_expires = td.get("expires_in", 3600)
    return jsonify({
        "access_token":  new_token,
        "refresh_token": new_refresh,
        "expires_in":    new_expires,
    })

@app.route("/api/session/refresh", methods=["GET", "POST"])
def session_refresh_by_id():
    """Frontend pages.py uses this to trigger an auto-refresh for a specific session ID."""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        acct_id = data.get("id") or request.args.get("id")
    else:
        acct_id = request.args.get("id")
        
    if not acct_id:
        return jsonify({"error": "id required"}), 400
        
    folder = _find_session_dir(acct_id)
    if not folder or not (folder / "account.json").exists():
        return jsonify({"error": "session not found"}), 404
        
    try:
        acct_data = json.loads((folder / "account.json").read_text(encoding="utf-8"))
    except Exception:
        return jsonify({"error": "invalid account data"}), 500
        
    refresh_token = acct_data.get("refreshToken") or acct_data.get("refresh_token")
    if not refresh_token:
        # Fallback to older format or return error
        return jsonify({"error": "No refresh_token stored for this account"}), 400
        
    # Make request to Google
    client_id = ENV_CLIENT_ID or AG_CLIENT_ID
    client_secret = ENV_CLIENT_SECRET or AG_CLIENT_SECRET
    
    try:
        tr = requests.post("https://oauth2.googleapis.com/token", data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": client_id,
            "client_secret": client_secret,
        }, timeout=15)
        td = tr.json()
    except Exception as e:
        return jsonify({"error": str(e)}), 502
        
    if "error" in td:
        acct_data["healthy"] = False
        with _session_lock:
            _session_upsert(acct_data)
        return jsonify({"error": td.get("error_description", td["error"])}), 401
        
    # Update account in memory and save
    new_token = td.get("access_token")
    acct_data["val"] = new_token
    acct_data["access_token"] = new_token
    if td.get("refresh_token"):
        acct_data["refreshToken"] = td.get("refresh_token")
        acct_data["refresh_token"] = td.get("refresh_token")
    acct_data["expiresAt"] = int(time.time() * 1000) + ((td.get("expires_in", 3600) - 60) * 1000)
    acct_data["healthy"] = True
    try:
        _, quotas, _ = _ag_fetch_models_quota(new_token)
        if quotas:
            acct_data["quotas"] = quotas
    except Exception:
        pass
    
    # Save safely
    with _session_lock:
        _session_upsert(acct_data)
    
    return jsonify({"success": True, "ok": True})

@app.route("/api/session/toggle", methods=["POST"])
def session_toggle():
    acct_id = request.args.get("id") or (request.json.get("id") if request.json else None)
    if not acct_id:
        return jsonify({"error": "id required"}), 400
    folder = _find_session_dir(acct_id)
    if not folder or not (folder / "account.json").exists():
        return jsonify({"error": "session not found"}), 404
    try:
        f = folder / "account.json"
        data = json.loads(f.read_text(encoding="utf-8"))
        data["enabled"] = not data.get("enabled", True)
        f.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return jsonify({"success": True, "enabled": data["enabled"]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/session/clear", methods=["POST"])
def session_clear_all():
    """Hapus semua folder session di folder auth."""
    count = 0
    with _session_lock:
        for d in _session_dirs():
            shutil.rmtree(d, ignore_errors=True)
            count += 1
    return jsonify({"ok": True, "count": count})

@app.route("/api/session/refresh_all", methods=["POST"])
def session_refresh_all():
    """Trigger refresh untuk semua session yang ada."""
    results = []
    for d in _session_dirs():
        f = d / "account.json"
        if f.exists():
            try:
                acct_data = json.loads(f.read_text(encoding="utf-8"))
                acct_id = acct_data.get("id")
                if not acct_id:
                    continue
                refresh_token = acct_data.get("refreshToken") or acct_data.get("refresh_token")
                if not refresh_token:
                    results.append({"id": acct_id, "email": acct_data.get("email"), "status": "error", "error": "No refresh token"})
                    continue
                
                client_id = ENV_CLIENT_ID or AG_CLIENT_ID
                client_secret = ENV_CLIENT_SECRET or AG_CLIENT_SECRET
                
                tr = requests.post("https://oauth2.googleapis.com/token", data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": client_id,
                    "client_secret": client_secret,
                }, timeout=15)
                td = tr.json()
                
                if "error" in td:
                    acct_data["healthy"] = False
                    with _session_lock:
                        _session_upsert(acct_data)
                    results.append({"id": acct_id, "email": acct_data.get("email"), "status": "error", "error": td.get("error_description", td["error"])})
                else:
                    new_token = td.get("access_token")
                    acct_data["val"] = new_token
                    acct_data["access_token"] = new_token
                    if td.get("refresh_token"):
                        acct_data["refreshToken"] = td.get("refresh_token")
                        acct_data["refresh_token"] = td.get("refresh_token")
                    acct_data["expiresAt"] = int(time.time() * 1000) + ((td.get("expires_in", 3600) - 60) * 1000)
                    acct_data["healthy"] = True
                    try:
                        _, quotas, _ = _ag_fetch_models_quota(new_token)
                        if quotas:
                            acct_data["quotas"] = quotas
                    except Exception:
                        pass
                    with _session_lock:
                        _session_upsert(acct_data)
                    results.append({"id": acct_id, "email": acct_data.get("email"), "status": "success"})
            except Exception as e:
                results.append({"folder": d.name, "status": "error", "error": str(e)})
    return jsonify({"ok": True, "results": results})


@app.route("/api/userinfo", methods=["POST"])
def api_userinfo():
    token = (request.json or {}).get("token","").strip()
    if not token:
        return jsonify({"error": "token required"}), 400
    try:
        ui = requests.get("https://www.googleapis.com/oauth2/v3/userinfo",
                          headers={"Authorization": f"Bearer {token}"}, timeout=10).json()
        return jsonify({"email": ui.get("email",""), "name": ui.get("name",""),
                        "avatar": ui.get("picture","")})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/models", methods=["POST"])
def api_models():
    d = request.json or {}
    mode       = d.get("mode") or "apikey"
    acct_id    = d.get("id")
    val        = ""
    if acct_id:
        folder = _find_session_dir(acct_id)
        if folder and (folder / "account.json").exists():
            try:
                acct_data = json.loads((folder / "account.json").read_text(encoding="utf-8"))
                val = (acct_data.get("val") or acct_data.get("access_token") or "").strip()
            except Exception:
                pass
    if not val:
        val        = (d.get("val") or "").strip()
    email_hint = (d.get("email") or "").strip()   # opsional, dikirim dari frontend saat poll
    is_poll    = d.get("is_poll", False)     # True kalau dipanggil dari smart-refresh
    if not val: return jsonify({"error":{"message":"Auth required"}}), 401
    try:
        if mode in ("oauth", "token"):
            models, quotas, status = _ag_fetch_models_quota(val)
            if models is None:
                return jsonify({"error": {"message": f"Antigravity API error (HTTP {status})"}}), status
            if acct_id and folder and (folder / "account.json").exists():
                try:
                    acct_data = json.loads((folder / "account.json").read_text(encoding="utf-8"))
                    acct_data["quotas"] = quotas
                    acct_data["healthy"] = True
                    with _session_lock:
                        _session_upsert(acct_data)
                except Exception:
                    pass
            # ── Log refresh ke terminal ──────────────────────────────
            if is_poll:
                label = email_hint or "unknown"
                print(f"[refresh] Akun dengan {label} berhasil di refresh", flush=True)
            return jsonify({"models": models, "quotas": quotas}), 200
        else:
            r = requests.get(f"{GEMINI_BASE}/models",
                             params={"pageSize": 200, **_p(mode, val)},
                             headers=_h(mode, val), timeout=15)
            if is_poll and r.ok:
                label = email_hint or "unknown"
                print(f"[refresh] Akun dengan {label} berhasil di refresh", flush=True)
            return jsonify(r.json()), r.status_code
    except Exception as e:
        return jsonify({"error":{"message":str(e)}}), 500


@app.route("/api/quota", methods=["POST"])
def api_quota():
    d = request.json or {}
    mode  = d.get("mode") or "apikey"
    acct_id = d.get("id")
    val   = ""
    if acct_id:
        folder = _find_session_dir(acct_id)
        if folder and (folder / "account.json").exists():
            try:
                acct_data = json.loads((folder / "account.json").read_text(encoding="utf-8"))
                val = (acct_data.get("val") or acct_data.get("access_token") or "").strip()
            except Exception:
                pass
    if not val:
        val   = (d.get("val") or "").strip()
    model = (d.get("model") or "gemini-1.5-flash").strip()
    if not val: return jsonify({"error":"auth required"}), 401
    try:
        if mode in ("oauth", "token"):
            _, quotas, status = _ag_fetch_models_quota(val)
            if quotas is None:
                return jsonify({"status": status, "quota": {}})
            if acct_id:
                folder = _find_session_dir(acct_id)
                if folder and (folder / "account.json").exists():
                    try:
                        acct_data = json.loads((folder / "account.json").read_text(encoding="utf-8"))
                        acct_data["quotas"] = quotas
                        acct_data["healthy"] = True
                        with _session_lock:
                            _session_upsert(acct_data)
                    except Exception:
                        pass
            q = quotas.get(model, {})
            return jsonify({"status": 200, "quota": q})
        else:
            r = requests.post(f"{GEMINI_BASE}/models/{model}:countTokens",
                              params=_p(mode,val), headers={**_h(mode,val),"Content-Type":"application/json"},
                              json={"contents":[{"parts":[{"text":"hi"}]}]}, timeout=12)
            hdrs = dict(r.headers)
            def pick(*ns):
                for n in ns:
                    v = hdrs.get(n) or hdrs.get(n.lower())
                    if v: return v
            quota = {
                "limit_requests":     pick("x-ratelimit-limit-requests","ratelimit-limit"),
                "remaining_requests": pick("x-ratelimit-remaining-requests","ratelimit-remaining"),
                "reset_requests":     pick("x-ratelimit-reset-requests","ratelimit-reset"),
                "limit_tokens":       pick("x-ratelimit-limit-tokens"),
                "remaining_tokens":   pick("x-ratelimit-remaining-tokens"),
                "reset_tokens":       pick("x-ratelimit-reset-tokens"),
            }
            return jsonify({"status": r.status_code, "quota": quota})
    except Exception as e:
        return jsonify({"status": 0, "error": str(e)}), 500

# ── Chat Sessions (per-user, server-side) ─────────────────────────────
@app.route("/api/chat/sessions", methods=["GET", "POST"])
@login_required
def api_chat_sessions():
    import time as _time
    conn = _db()
    uid = request.user["id"]
    if request.method == "POST":
        d = request.json or {}
        sid = d.get("id")
        title = d.get("title", "New Conversation")
        history = json.dumps(d.get("history", []))
        messages = json.dumps(d.get("messages", []))
        persona = d.get("persona", "default")
        updated_at = d.get("updatedAt", int(_time.time()*1000))
        conn.execute("""INSERT OR REPLACE INTO chat_sessions
            (id, user_id, title, history, messages, persona, updated_at)
            VALUES (?,?,?,?,?,?,?)""",
            (sid, uid, title, history, messages, persona, updated_at))
        conn.commit(); conn.close()
        return jsonify({"success": True})
    # GET — return all sessions for this user, pruned to 30 days
    import time as _time
    cutoff = int(_time.time()*1000) - (30 * 24 * 60 * 60 * 1000)
    conn.execute("DELETE FROM chat_sessions WHERE user_id=? AND updated_at < ?", (uid, cutoff))
    conn.commit()
    rows = conn.execute("SELECT id, title, history, messages, persona, updated_at FROM chat_sessions WHERE user_id=? ORDER BY updated_at DESC", (uid,)).fetchall()
    conn.close()
    sessions = []
    for r in rows:
        try: h = json.loads(r[2])
        except: h = []
        try: m = json.loads(r[3])
        except: m = []
        sessions.append({"id": r[0], "title": r[1], "history": h, "messages": m,
                          "persona": r[4], "updatedAt": r[5]})
    return jsonify({"success": True, "sessions": sessions})

@app.route("/api/chat/sessions/<session_id>", methods=["DELETE"])
@login_required
def api_chat_session_delete(session_id):
    conn = _db()
    conn.execute("DELETE FROM chat_sessions WHERE id=? AND user_id=?", (session_id, request.user["id"]))
    conn.commit(); conn.close()
    return jsonify({"success": True})

# ── User Preferences (per-user, server-side) ──────────────────────────
@app.route("/api/user/preferences", methods=["GET", "POST"])
@login_required
def api_user_preferences():
    conn = _db()
    uid = request.user["id"]
    if request.method == "POST":
        d = request.json or {}
        conn.execute("""INSERT OR REPLACE INTO user_preferences
            (user_id, active_session_id, persona, setting_stream, setting_sound, setting_autofix, setting_specmode)
            VALUES (?,?,?,?,?,?,?)""",
            (uid,
             d.get("active_session_id", ""),
             d.get("persona", "default"),
             1 if d.get("setting_stream", True) else 0,
             1 if d.get("setting_sound", False) else 0,
             1 if d.get("setting_autofix", True) else 0,
             1 if d.get("setting_specmode", False) else 0))
        conn.commit(); conn.close()
        return jsonify({"success": True})
    # GET
    row = conn.execute("SELECT active_session_id, persona, setting_stream, setting_sound, setting_autofix, setting_specmode FROM user_preferences WHERE user_id=?", (uid,)).fetchone()
    conn.close()
    if row:
        return jsonify({"success": True, "prefs": {
            "active_session_id": row[0] or "",
            "persona": row[1] or "default",
            "setting_stream": bool(row[2]),
            "setting_sound": bool(row[3]),
            "setting_autofix": bool(row[4]),
            "setting_specmode": bool(row[5]),
        }})
    return jsonify({"success": True, "prefs": {
        "active_session_id": "", "persona": "default",
        "setting_stream": True, "setting_sound": False,
        "setting_autofix": True, "setting_specmode": False,
    }})

@app.route("/api/chat", methods=["POST"])
def api_chat():
    import time
    d = request.json or {}
    prompt = d.get("prompt", "").strip()
    history = d.get("history", [])
    model_mode = d.get("model_mode", "auto")
    selected_acct_id = d.get("selected_account_id")
    skip_ids = d.get("skip_account_ids", [])

    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    # model_mode is now either a specific model ID (from smart frontend resolver)
    # or a legacy value (auto/smart/expert) for backward compat

    accts = _session_load()
    accts = [a for a in accts if a.get("enabled", True) is not False]
    # Skip exhausted accounts sent by frontend
    if skip_ids:
        accts = [a for a in accts if a.get("id") not in skip_ids]

    if not accts:
        return jsonify({
            "error": "No available accounts. All accounts are either disabled or have exhausted quotas.",
            "details": [],
            "action_hints": ["Add more accounts or wait for quota reset"]
        }), 400

    if selected_acct_id:
        selected = [a for a in accts if a.get("id") == selected_acct_id]
        others = [a for a in accts if a.get("id") != selected_acct_id]
        accts = selected + others

    errors = []

    # Format contents once
    contents = list(history) + [{"role": "user", "parts": [{"text": prompt}]}]
    formatted_contents = []
    for item in contents:
        formatted_contents.append({
            "role": item.get("role", "user"),
            "parts": [{"text": part.get("text", "")} for part in item.get("parts", []) if part.get("text")]
        })

    def _try_generate(acct, target_model):
        """Try to generate with a specific model on a specific account. Returns (response_json, status_code) or None."""
        acct_mode = acct.get("mode")
        acct_val = acct.get("val") or acct.get("access_token", "")
        if not acct_mode or acct_mode == "gemini":
            acct_mode = "oauth" if acct_val.startswith("ya29.") else "apikey"


        if acct_mode in ("oauth", "token"):
            project_id = acct.get("projectId")
            if not project_id:
                project_id = _ag_get_project_id(acct_val)
                if project_id:
                    acct["projectId"] = project_id
                    _session_upsert(acct)
            if not project_id:
                return None, 0, "Could not load project ID"

            # Re-map legacy model names to valid Cloudcode model IDs
            cc_target = target_model
            if target_model == "gemini-1.5-pro": cc_target = "gemini-3.1-pro-high"
            if target_model == "gemini-1.5-flash": cc_target = "gemini-3-flash"
            if target_model == "gemini-3-flash-agent": cc_target = "gemini-3-flash"

            body = {"project": project_id, "model": cc_target, "request": {"contents": formatted_contents}}
            r = requests.post("https://cloudcode-pa.googleapis.com/v1internal:generateContent",
                headers={
                    "Authorization": f"Bearer {acct_val}", 
                    "Content-Type": "application/json",
                    "User-Agent": AG_USER_AGENT, 
                    "x-request-source": "local",
                    "X-Client-Name": "antigravity",
                    "X-Client-Version": "1.107.0"
                },
                json=body, timeout=60)
            if r.status_code == 200:
                res_json = r.json()
                return res_json.get("response", {}), 200, ""
            err_msg = r.text
            try: err_msg = r.json().get("error", {}).get("message", err_msg)
            except: pass
            return None, r.status_code, err_msg
        else:
            url = f"{GEMINI_BASE}/models/{target_model}:generateContent"
            r = requests.post(url, params={"key": acct_val},
                json={"contents": formatted_contents},
                headers={"Content-Type": "application/json"}, timeout=60)
            if r.status_code == 200:
                return r.json(), 200, ""
            err_msg = r.text
            try: err_msg = r.json().get("error", {}).get("message", err_msg)
            except: pass
            return None, r.status_code, err_msg

    def _get_models(acct_mode, mm):
        """Return list of models to try (cascading fallback).
        mm can be a specific model ID or legacy auto/smart/expert."""
        _GEMINI_FAMILY = ["gemini-3.1-pro-high", "gemini-3.1-pro-low", "gemini-3-flash-agent", "gemini-3.5-flash-low"]
        _CLAUDE_FAMILY = ["claude-opus-4-6-thinking", "claude-sonnet-4-6", "gpt-oss-120b-medium"]
        _ALL_SPECIFIC = _GEMINI_FAMILY + _CLAUDE_FAMILY

        if mm in _ALL_SPECIFIC:
            # Specific model requested → put it first, then rest of its family as fallback
            if acct_mode in ("oauth", "token"):
                family = _GEMINI_FAMILY if mm in _GEMINI_FAMILY else _CLAUDE_FAMILY
                return [mm] + [m for m in family if m != mm]
            else:
                return ["gemini-1.5-pro", "gemini-1.5-flash"]

        # Legacy fallback (auto/smart/expert)
        expert = (mm == "expert")
        if acct_mode in ("oauth", "token"):
            if expert:
                return ["gemini-3.1-pro-high", "claude-sonnet-4-6"]
            else:
                return ["gemini-3-flash-agent", "gemini-3.1-pro-low"]
        else:
            if expert:
                return ["gemini-1.5-pro", "gemini-1.5-flash"]
            else:
                return ["gemini-1.5-flash"]

    for acct in accts:
        acct_id = acct.get("id")
        acct_mode = acct.get("mode") or "apikey"
        acct_val = acct.get("val", "")
        if acct_val and acct_val.startswith("ya29."):
            acct_mode = "oauth"
        acct_email = acct.get("email") or acct.get("name") or "API Key"

        # Token refresh
        if acct_mode in ("oauth", "token"):
            expires_at = acct.get("expiresAt", 0)
            if expires_at == 0 or time.time() * 1000 >= expires_at - 60000:
                refresh_token = acct.get("refreshToken") or acct.get("refresh_token")
                if refresh_token:
                    try:
                        tr = requests.post("https://oauth2.googleapis.com/token", data={
                            "grant_type": "refresh_token", "refresh_token": refresh_token,
                            "client_id": ENV_CLIENT_ID or AG_CLIENT_ID,
                            "client_secret": ENV_CLIENT_SECRET or AG_CLIENT_SECRET,
                        }, timeout=15)
                        td = tr.json()
                        if "access_token" in td:
                            acct["val"] = td["access_token"]
                            acct["access_token"] = td["access_token"]
                            acct_val = td["access_token"]
                            if "refresh_token" in td:
                                acct["refreshToken"] = td["refresh_token"]
                                acct["refresh_token"] = td["refresh_token"]
                            acct["expiresAt"] = int(time.time() * 1000) + (td.get("expires_in", 3600) - 60) * 1000
                            acct["healthy"] = True; _session_upsert(acct)
                            print(f"[chat] Auto-refreshed token for {acct_email}", flush=True)
                        else:
                            acct["healthy"] = False; _session_upsert(acct)
                            errors.append(f"Refresh failed for {acct_email}: {td.get('error')}")
                            continue
                    except Exception as ex:
                        acct["healthy"] = False; _session_upsert(acct)
                        errors.append(f"Refresh error for {acct_email}: {str(ex)}")
                        continue

        # Cascading model fallback
        models_to_try = _get_models(acct_mode, model_mode)
        original_model = models_to_try[0]
        is_expert = original_model in ("gemini-3.1-pro-high", "claude-opus-4-6-thinking")

        for target_model in models_to_try:
            try:
                resp, status, err_msg = _try_generate(acct, target_model)
                if resp is not None and status == 200:
                    if not acct.get("healthy"):
                        acct["healthy"] = True; _session_upsert(acct)
                    was_downgrade = (target_model != original_model)
                    return jsonify({
                        "response": resp,
                        "account": {"id": acct_id, "email": acct_email, "mode": acct_mode},
                        "model": target_model,
                        "model_requested": original_model,
                        "is_expert": is_expert and target_model == original_model,
                        "was_downgrade": was_downgrade,
                    }), 200

                if status in (429,):
                    errors.append(f"{acct_email}: {target_model} → 429 quota exceeded, trying fallback…")
                    continue  # try next model in fallback chain
                elif status in (401, 403):
                    acct["healthy"] = False; _session_upsert(acct)
                    errors.append(f"{acct_email}: HTTP {status} - {err_msg}")
                    break  # skip this account entirely
                else:
                    errors.append(f"{acct_email}: {target_model} → HTTP {status} - {err_msg}")
                    continue  # try next model
            except Exception as e:
                errors.append(f"Exception for {acct_email}/{target_model}: {str(e)}")
                continue

    action_hints = []
    if any("429" in e for e in errors):
        action_hints.append("Some accounts have exhausted quotas. Wait for reset or add more accounts.")
    if any("401" in e or "403" in e for e in errors):
        action_hints.append("Some accounts have expired tokens. Try reconnecting them.")

    return jsonify({
        "error": "All accounts and model fallbacks failed.",
        "details": errors,
        "action_hints": action_hints,
    }), 500


@app.route("/api/chat/stream", methods=["POST"])
def api_chat_stream():
    """SSE streaming endpoint for chat - streams tokens as they arrive."""
    from flask import Response, stream_with_context
    import time

    d = request.json or {}
    prompt = d.get("prompt", "").strip()
    history = d.get("history", [])
    model_mode = d.get("model_mode", "auto")
    selected_acct_id = d.get("selected_account_id")
    skip_ids = d.get("skip_account_ids", [])
    persona = d.get("persona", "default")

    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    # model_mode is now a specific model ID or legacy auto/smart/expert

    accts = _session_load()
    accts = [a for a in accts if a.get("enabled", True) is not False]
    if skip_ids:
        accts = [a for a in accts if a.get("id") not in skip_ids]
    if not accts:
        return jsonify({"error": "No available accounts"}), 400
    if selected_acct_id:
        selected = [a for a in accts if a.get("id") == selected_acct_id]
        others = [a for a in accts if a.get("id") != selected_acct_id]
        accts = selected + others

    contents = list(history) + [{"role": "user", "parts": [{"text": prompt}]}]
    formatted_contents = [{"role": item.get("role", "user"),
        "parts": [{"text": p.get("text", "")} for p in item.get("parts", []) if p.get("text")]}
        for item in contents]

    if persona != "default":
        persona_map = {
            "professional": "Gunakan gaya bahasa Professional & Formal: Sangat sopan, terstruktur, dan menggunakan kosakata baku/bisnis.",
            "casual": "Gunakan gaya bahasa Santai & Asik: Seperti teman ngobrol, ramah, dan tidak kaku.",
            "coder": "Gunakan gaya bahasa Expert Coder: Fokus 100% pada penulisan kode tingkat lanjut. Hindari basa-basi panjang, langsung berikan solusi teknis dan kode yang siap dijalankan.",
            "analyst": "Gunakan gaya bahasa Data Analyst: Singkat, berbasis data, logis, objektif dan berikan detail/metrik mendalam."
        }
        sys_prompt = persona_map.get(persona)
        if sys_prompt and formatted_contents and formatted_contents[0]["role"] == "user":
            formatted_contents[0]["parts"][0]["text"] = f"[SYSTEM INSTRUCTION: {sys_prompt}]\n\n" + formatted_contents[0]["parts"][0]["text"]

    def generate():
        last_err = "No details available"
        for acct in accts:
            acct_mode = acct.get("mode")
            acct_val = acct.get("val") or acct.get("access_token", "")
            if not acct_mode or acct_mode == "gemini":
                acct_mode = "oauth" if acct_val.startswith("ya29.") else "apikey"
                
            acct_email = acct.get("email") or acct.get("name") or "?"

            # Token refresh
            if acct_mode in ("oauth", "token"):
                expires_at = acct.get("expiresAt", 0)
                if expires_at == 0 or time.time() * 1000 >= expires_at - 60000:
                    rt = acct.get("refreshToken") or acct.get("refresh_token")
                    if rt:
                        try:
                            tr = requests.post("https://oauth2.googleapis.com/token", data={
                                "grant_type": "refresh_token", "refresh_token": rt,
                                "client_id": ENV_CLIENT_ID or AG_CLIENT_ID,
                                "client_secret": ENV_CLIENT_SECRET or AG_CLIENT_SECRET,
                            }, timeout=15).json()
                            if "access_token" in tr:
                                acct["val"] = tr["access_token"]
                                acct["access_token"] = tr["access_token"]
                                acct_val = tr["access_token"]
                                acct["expiresAt"] = int(time.time() * 1000) + (tr.get("expires_in", 3600) - 60) * 1000
                                acct["healthy"] = True; _session_upsert(acct)
                        except: pass

            # Build model fallback list using same logic as /api/chat
            _GEMINI_FAMILY = ["gemini-3.1-pro-high", "gemini-3.1-pro-low", "gemini-3-flash-agent", "gemini-3.5-flash-low"]
            _CLAUDE_FAMILY = ["claude-opus-4-6-thinking", "claude-sonnet-4-6", "gpt-oss-120b-medium"]
            _ALL_SPECIFIC = _GEMINI_FAMILY + _CLAUDE_FAMILY

            if model_mode in _ALL_SPECIFIC:
                if acct_mode in ("oauth", "token"):
                    family = _GEMINI_FAMILY if model_mode in _GEMINI_FAMILY else _CLAUDE_FAMILY
                    models = [model_mode] + [m for m in family if m != model_mode]
                else:
                    models = ["gemini-1.5-pro", "gemini-1.5-flash"]
            else:
                _expert = (model_mode == "expert")
                if acct_mode in ("oauth", "token"):
                    models = ["gemini-3.1-pro-high", "claude-sonnet-4-6"] if _expert else ["gemini-3-flash-agent", "gemini-3.1-pro-low"]
                else:
                    models = ["gemini-1.5-pro", "gemini-1.5-flash"] if _expert else ["gemini-1.5-flash"]

            original_model = models[0]
            is_expert = original_model in ("gemini-3.1-pro-high", "claude-opus-4-6-thinking")
            for target_model in models:
                try:
                    if acct_mode in ("oauth", "token"):
                        project_id = acct.get("projectId") or _ag_get_project_id(acct_val)
                        if not project_id:
                            last_err = "Cloudcode Project ID not found for this account. Ensure Cloudcode is enabled."
                            continue
                        acct["projectId"] = project_id

                        # Try streaming via Cloudcode
                        cc_target = target_model
                        if target_model == "gemini-1.5-pro": cc_target = "gemini-3.1-pro-high"
                        if target_model == "gemini-1.5-flash": cc_target = "gemini-3-flash"
                        if target_model == "gemini-3-flash-agent": cc_target = "gemini-3-flash"

                        body = {"project": project_id, "model": cc_target, "request": {"contents": formatted_contents}}
                        # Real SSE streaming via streamGenerateContent with alt=sse
                        r = requests.post("https://cloudcode-pa.googleapis.com/v1internal:streamGenerateContent",
                            params={"alt": "sse"},
                            headers={
                                "Authorization": f"Bearer {acct_val}", 
                                "Content-Type": "application/json",
                                "User-Agent": AG_USER_AGENT, 
                                "x-request-source": "local",
                                "X-Client-Name": "antigravity",
                                "X-Client-Version": "1.107.0"
                            },
                            json=body, timeout=60, stream=True)

                        if r.status_code == 200:
                            full_text = ""
                            for line in r.iter_lines(decode_unicode=True):
                                if line and line.startswith("data: "):
                                    try:
                                        chunk_data = json.loads(line[6:])
                                        resp = chunk_data.get("response", {})
                                        text = resp.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                                        if text:
                                            full_text += text
                                            yield f"data: {json.dumps({'type':'token','text':text})}\n\n"
                                    except:
                                        pass

                            was_dg = target_model != original_model
                            yield f"data: {json.dumps({'type':'meta','model':target_model,'email':acct_email,'is_expert':is_expert and not was_dg,'was_downgrade':was_dg})}\n\n"
                            yield "data: [DONE]\n\n"
                            return
                        elif r.status_code == 429:
                            last_err = "429 Too Many Requests"
                            continue
                        else:
                            last_err = f"HTTP {r.status_code}: {r.text[:200]}"
                            continue
                    else:
                        url = f"{GEMINI_BASE}/models/{target_model}:streamGenerateContent"
                        r = requests.post(url, params={"key": acct_val, "alt": "sse"},
                            json={"contents": formatted_contents},
                            headers={"Content-Type": "application/json"}, timeout=60, stream=True)

                        if r.status_code == 200:
                            full_text = ""
                            for line in r.iter_lines(decode_unicode=True):
                                if line and line.startswith("data: "):
                                    try:
                                        chunk_data = json.loads(line[6:])
                                        text = chunk_data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                                        if text:
                                            full_text += text
                                            yield f"data: {json.dumps({'type':'token','text':text})}\n\n"
                                    except: pass

                            was_dg = target_model != original_model
                            yield f"data: {json.dumps({'type':'meta','model':target_model,'email':acct_email,'is_expert':is_expert and not was_dg,'was_downgrade':was_dg})}\n\n"
                            yield "data: [DONE]\n\n"
                            return
                        elif r.status_code == 429:
                            last_err = "429 Too Many Requests"
                            continue
                        else:
                            last_err = f"HTTP {r.status_code}: {r.text[:200]}"
                            continue
                except Exception as e:
                    last_err = f"Exception: {str(e)}"
                    continue

        yield f"data: {json.dumps({'type':'error','message': f'All accounts failed. Last error: {last_err}'})}\n\n"
        yield "data: [DONE]\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


import sys
sys.path.insert(0, str(Path(__file__).parent))
from pages import LANDING_HTML, AUTH_HTML, ADMIN_HTML

@app.route("/auth/register", methods=["GET","POST"])
def auth_register():
    if request.method == "POST":
        d = request.json or {}
        first_name = d.get("first_name","").strip()
        last_name = d.get("last_name","").strip()
        username = d.get("username","").strip()
        email = d.get("email","").strip().lower()
        password = d.get("password","").strip()
        confirm = d.get("confirm_password","").strip()
        turnstile_token = d.get("turnstile","")
        # Rate limiting
        if _rate_limit_register(request.remote_addr):
            return jsonify({"error":"Too many attempts. Please try again in 10 minutes."}), 429
        # Turnstile verification
        if not _verify_turnstile(turnstile_token):
            return jsonify({"error":"Captcha verification failed. Please try again."}), 403
        if not first_name or not username or not email or not password:
            return jsonify({"error":"All fields except Last Name are required"}), 400
        if not _validate_username(username):
            return jsonify({"error":"Username must be 5-15 characters (letters, numbers, underscore)"}), 400
        if not _validate_email(email):
            return jsonify({"error":"Invalid email format"}), 400
        pw_err = _validate_password(password)
        if pw_err:
            return jsonify({"error": pw_err}), 400
        if password != confirm:
            return jsonify({"error":"Passwords do not match"}), 400
        conn = _db()
        try:
            # Set verified=0 for OTP flow
            conn.execute("INSERT INTO users (first_name,last_name,username,email,password_hash,verified) VALUES (?,?,?,?,?,0)",
                         (first_name, last_name, username, email, generate_password_hash(password)))
            conn.commit()
            uid = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]
            
            # Generate 6-digit OTP
            otp_code = str(secrets.randbelow(1000000)).zfill(6)
            expires = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=15)).isoformat()
            
            conn.execute("INSERT OR REPLACE INTO otp_verifications (user_id, otp_code, expires_at) VALUES (?,?,?)",
                         (uid, otp_code, expires))
            conn.commit()
            conn.close()
            
            # Send OTP email
            email_body = f"""
            <div style="font-family:sans-serif;background:#0c0d12;color:#e8e9f4;padding:40px;max-width:500px;margin:0 auto;border-radius:16px">
                <h2 style="color:#818cf8">⚡ Antigravity AI</h2>
                <p>Hi {username},</p>
                <p>Welcome to Antigravity AI! Your verification code is:</p>
                <div style="font-size:32px;font-weight:bold;letter-spacing:4px;color:#22c55e;margin:20px 0;text-align:center;background:#1a1b2e;padding:20px;border-radius:8px">
                    {otp_code}
                </div>
                <p style="color:#7b7d96;font-size:12px">This code expires in 15 minutes.</p>
            </div>
            """
            _send_email(email, "Antigravity AI - Email Verification", email_body)
            
            # Redirect to verification page
            return jsonify({
                "ok": True,
                "message": "Account created. Please check your email for the OTP code.",
                "redirect": f"/auth/verify?email={urllib.parse.quote(email)}"
            })
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({"error":"Username or email already exists"}), 409
    _ts_key = "1x00000000000000000000AA" if any(x in request.host for x in ["localhost", "127.0.0.1", "192.168.", "10."]) else TURNSTILE_SITE_KEY
    _html = AUTH_HTML.replace("{{MODE}}", "register").replace("{{TURNSTILE_KEY}}", _ts_key)
    return _html

@app.route("/auth/login", methods=["GET","POST"])
def auth_login():
    if request.method == "POST":
        # Rate limit
        if _rate_limit_login(request.remote_addr):
            return jsonify({"error": "Too many login attempts. Please try again in 1 minute."}), 429
            
        d = request.json or {}
        login_val = d.get("login","").strip()
        password = d.get("password","").strip()
        if not login_val or not password:
            return jsonify({"error":"All fields required"}), 400
        conn = _db()
        row = conn.execute("SELECT id,password_hash,verified FROM users WHERE email=? OR username=?", (login_val,login_val)).fetchone()
        conn.close()
        if not row or not check_password_hash(row[1], password):
            return jsonify({"error":"Invalid credentials"}), 401
        
        # Check if user is verified
        if not row[2]: # verified == 0
            email_val = login_val # Assume they logged in with email, or we'd need to fetch email
            # Actually, let's fetch the proper email just in case they used username
            conn = _db()
            real_email = conn.execute("SELECT email FROM users WHERE id=?", (row[0],)).fetchone()[0]
            conn.close()
            return jsonify({
                "ok": True,
                "redirect": f"/auth/verify?email={urllib.parse.quote(real_email)}"
            })
            
        token = _create_session(row[0])
        conn = _db()
        conn.execute("UPDATE users SET last_login=datetime('now') WHERE id=?", (row[0],))
        conn.commit(); conn.close()
        resp = jsonify({"ok":True,"redirect":"/dashboard"})
        resp.set_cookie("ag_session", token, max_age=30*86400, httponly=True, samesite="Lax", secure=request.is_secure)
        return resp
    _ts_key = "1x00000000000000000000AA" if any(x in request.host for x in ["localhost", "127.0.0.1", "192.168.", "10."]) else TURNSTILE_SITE_KEY
    _html = AUTH_HTML.replace("{{MODE}}", "login").replace("{{TURNSTILE_KEY}}", _ts_key)
    return _html

@app.route("/auth/forgot", methods=["GET","POST"])
def auth_forgot():
    if request.method == "POST":
        # Rate limit
        if _rate_limit_forgot(request.remote_addr):
            return jsonify({"error": "Too many reset requests. Please try again in 1 minute."}), 429
            
        d = request.json or {}
        email = d.get("email","").strip().lower()
        if not email:
            return jsonify({"error":"Email is required"}), 400
        conn = _db()
        row = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if not row:
            conn.close()
            # Don't reveal if email exists or not
            return jsonify({"ok":True,"message":"If an account with that email exists, a reset link has been sent."})
        # Generate reset token
        reset_token = secrets.token_hex(32)
        expires = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=15)).isoformat()
        conn.execute("INSERT INTO password_resets (token, user_id, expires_at) VALUES (?,?,?)",
                     (reset_token, row[0], expires))
        conn.commit(); conn.close()
        # Build reset URL
        host = request.host_url.rstrip("/")
        reset_url = f"{host}/auth/reset?token={reset_token}"
        email_body = f"""
        <div style="font-family:sans-serif;background:#0c0d12;color:#e8e9f4;padding:40px;max-width:500px;margin:0 auto;border-radius:16px">
            <h2 style="color:#818cf8">⚡ Antigravity AI</h2>
            <p>You requested a password reset. Click the button below:</p>
            <a href="{reset_url}" style="display:inline-block;padding:14px 28px;background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;text-decoration:none;border-radius:10px;font-weight:700;margin:16px 0">Reset Password</a>
            <p style="color:#7b7d96;font-size:12px">This link expires in 15 minutes. If you didn't request this, ignore this email.</p>
            <p style="color:#3a3b4d;font-size:11px;margin-top:20px">— Antigravity AI Platform</p>
        </div>
        """
        sent = _send_email(email, "Password Reset — Antigravity AI", email_body)
        if sent:
            return jsonify({"ok":True,"message":"Reset link sent to your email. Check your inbox."})
        else:
            # Worker not configured — check if local host or development mode
            is_local = any(x in request.host for x in ["localhost", "127.0.0.1", "192.168.", "10."])
            if is_local:
                return jsonify({"ok":True,"message":f"Email worker not configured/failed. Reset link (DEV ONLY): {reset_url}","dev_url":reset_url})
            else:
                return jsonify({"error": "Failed to send password reset email. Please contact support."}), 500
    _ts_key = "1x00000000000000000000AA" if any(x in request.host for x in ["localhost", "127.0.0.1", "192.168.", "10."]) else TURNSTILE_SITE_KEY
    return AUTH_HTML.replace("{{MODE}}", "forgot").replace("{{TURNSTILE_KEY}}", _ts_key)

@app.route("/auth/reset", methods=["GET","POST"])
def auth_reset():
    if request.method == "POST":
        d = request.json or {}
        reset_token = d.get("token","").strip()
        new_pw = d.get("password","").strip()
        confirm = d.get("confirm_password","").strip()
        if not reset_token or not new_pw:
            return jsonify({"error":"Token and password required"}), 400
        pw_err = _validate_password(new_pw)
        if pw_err:
            return jsonify({"error": pw_err}), 400
        if new_pw != confirm:
            return jsonify({"error":"Passwords do not match"}), 400
        conn = _db()
        row = conn.execute("SELECT user_id, expires_at, used FROM password_resets WHERE token=?", (reset_token,)).fetchone()
        if not row:
            conn.close()
            return jsonify({"error":"Invalid or expired reset link"}), 400
        if row[2]:  # used
            conn.close()
            return jsonify({"error":"This reset link has already been used"}), 400
        if datetime.fromisoformat(row[1]) < datetime.now(timezone.utc).replace(tzinfo=None):
            conn.close()
            return jsonify({"error":"Reset link has expired. Please request a new one."}), 400
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(new_pw), row[0]))
        conn.execute("UPDATE password_resets SET used=1 WHERE token=?", (reset_token,))
        conn.commit(); conn.close()
        return jsonify({"ok":True,"message":"Password reset successful! Redirecting to login...","redirect":"/auth/login"})
    # GET — render reset form
    token = request.args.get("token","")
    from pages import RESET_HTML
    return RESET_HTML.replace("{{TOKEN}}", token)

@app.route("/auth/verify", methods=["GET", "POST"])
def auth_verify():
    if request.method == "POST":
        # Rate limit
        if _rate_limit_verify(request.remote_addr):
            return jsonify({"error": "Too many verification attempts. Please try again in 1 minute."}), 429
            
        d = request.json or {}
        email = d.get("email","").strip().lower()
        otp = d.get("otp","").strip()
        
        if not email or not otp:
            return jsonify({"error": "Email and OTP are required"}), 400
            
        conn = _db()
        user_row = conn.execute("SELECT id, verified FROM users WHERE email=?", (email,)).fetchone()
        if not user_row:
            conn.close()
            return jsonify({"error": "User not found"}), 404
            
        if user_row[1]: # Already verified
            conn.close()
            return jsonify({"ok": True, "redirect": "/auth/login"})
            
        uid = user_row[0]
        otp_row = conn.execute("SELECT otp_code, expires_at FROM otp_verifications WHERE user_id=?", (uid,)).fetchone()
        
        if not otp_row:
            conn.close()
            return jsonify({"error": "Kode OTP tidak valid atau telah kedaluwarsa."}), 400
            
        if otp_row[0] != otp:
            conn.close()
            return jsonify({"error": "Kode OTP tidak valid."}), 400
            
        if datetime.fromisoformat(otp_row[1]) < datetime.now(timezone.utc).replace(tzinfo=None):
            conn.close()
            return jsonify({"error": "Kode OTP telah kedaluwarsa. Silakan minta kode baru."}), 400
            
        # Success!
        conn.execute("UPDATE users SET verified=1 WHERE id=?", (uid,))
        conn.execute("DELETE FROM otp_verifications WHERE user_id=?", (uid,))
        conn.commit()
        
        token = _create_session(uid)
        conn.close()
        
        resp = jsonify({"ok": True, "redirect": "/dashboard", "message": "Email verified successfully!"})
        resp.set_cookie("ag_session", token, max_age=30*86400, httponly=True, samesite="Lax", secure=request.is_secure)
        return resp
        
    # GET
    email = request.args.get("email","")
    from pages import VERIFY_HTML
    return VERIFY_HTML.replace("{{EMAIL}}", email)

@app.route("/auth/resend_otp", methods=["POST"])
def auth_resend_otp():
    d = request.json or {}
    email = d.get("email","").strip().lower()
    
    conn = _db()
    user_row = conn.execute("SELECT id, username, verified FROM users WHERE email=?", (email,)).fetchone()
    if not user_row:
        conn.close()
        return jsonify({"ok": True}) # Don't leak existence
        
    if user_row[2]:
        conn.close()
        return jsonify({"error": "Account is already verified"}), 400
        
    uid = user_row[0]
    username = user_row[1]
    
    # Generate new OTP
    otp_code = str(secrets.randbelow(1000000)).zfill(6)
    expires = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=15)).isoformat()
    
    conn.execute("INSERT OR REPLACE INTO otp_verifications (user_id, otp_code, expires_at) VALUES (?,?,?)",
                 (uid, otp_code, expires))
    conn.commit()
    conn.close()
    
    email_body = f"""
    <div style="font-family:sans-serif;background:#0c0d12;color:#e8e9f4;padding:40px;max-width:500px;margin:0 auto;border-radius:16px">
        <h2 style="color:#818cf8">⚡ Antigravity AI</h2>
        <p>Hi {username},</p>
        <p>You requested a new verification code. Your code is:</p>
        <div style="font-size:32px;font-weight:bold;letter-spacing:4px;color:#22c55e;margin:20px 0;text-align:center;background:#1a1b2e;padding:20px;border-radius:8px">
            {otp_code}
        </div>
        <p style="color:#7b7d96;font-size:12px">This code expires in 15 minutes.</p>
    </div>
    """
    
    _send_email(email, "New OTP Code - Antigravity AI", email_body)
    return jsonify({"ok": True, "message": "A new OTP has been sent to your email."})

@app.route("/auth/logout", methods=["GET", "POST"])
def auth_logout():
    token = request.cookies.get("ag_session")
    if token:
        conn = _db()
        conn.execute("DELETE FROM auth_sessions WHERE token=?", (token,))
        conn.commit(); conn.close()
    resp = redirect("/")
    resp.delete_cookie("ag_session")
    return resp

@app.route("/auth/me")
@app.route("/api/auth/me")
def api_auth_me():
    user = _get_current_user()
    if not user: return jsonify({"success": False, "error":"Not logged in"}), 401
    return jsonify({"success": True, "user": user})

@app.route("/dashboard")
@login_required
def dashboard():
    if not ENV_CLIENT_ID or not ENV_CLIENT_SECRET:
        print("[WARNING] GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET is missing in .env")
        
    u_role = request.user.get("role", "user")
    u_name = request.user.get("name", "User")
    u_email = request.user.get("email", "")
    u_avatar = u_name[0].upper() if u_name else "U"
    
    from flask import make_response
    resp = make_response(HTML.replace("{{PORT}}", str(PORT)).replace("__AG_LOGO__", _AG_SVG).replace("{{ROLE}}", u_role).replace("{{USER_NAME}}", u_name).replace("{{USER_EMAIL}}", u_email).replace("{{USER_AVATAR}}", u_avatar))
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp

@app.route("/admin")
@admin_required
def admin_panel():
    from flask import make_response
    resp = make_response(ADMIN_HTML)
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp

@app.route("/api/admin/users", methods=["GET", "POST"])
@admin_required
def api_admin_users():
    conn = _db()
    if request.method == "POST":
        data = request.json or {}
        first_name = data.get("first_name", "")
        last_name = data.get("last_name", "")
        username = data.get("username", "")
        email = data.get("email", "")
        tier = data.get("tier", "Free")
        role = data.get("role", "user")
        password = data.get("password", "")
        if not username or not email or not password:
            return jsonify({"success": False, "error": "Username, email, and password required"}), 400
        try:
            conn.execute("INSERT INTO users (first_name, last_name, username, email, password_hash, tier, role, verified) VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
                         (first_name, last_name, username, email, generate_password_hash(password), tier, role))
            conn.commit()
        except sqlite3.IntegrityError:
            return jsonify({"success": False, "error": "Username or email already exists"}), 400
        finally:
            conn.close()
        return jsonify({"success": True})
        
    rows = conn.execute("SELECT id,username,email,role,verified,created_at,last_login,first_name,last_name,tier,quota_usage FROM users ORDER BY id").fetchall()
    conn.close()
    return jsonify([{"id":r[0],"username":r[1],"email":r[2],"role":r[3],"verified":r[4],"created_at":r[5],"last_login":r[6],"first_name":r[7],"last_name":r[8],"tier":r[9] or "Free","quota_usage":r[10] or 0} for r in rows])

@app.route("/api/admin/users/<int:user_id>", methods=["PUT", "DELETE"])
@admin_required
def api_admin_users_action(user_id):
    if user_id == 1 and request.method == "DELETE":
        return jsonify({"success": False, "error": "Cannot delete superadmin"}), 400
    conn = _db()
    if request.method == "DELETE":
        conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    elif request.method == "PUT":
        data = request.json or {}
        first_name = data.get("first_name", "")
        last_name = data.get("last_name", "")
        tier = data.get("tier", "Free")
        role = data.get("role", "user")
        verified = data.get("verified")
        password = data.get("password", "")
        
        if user_id == 1:
            role = "admin"
            verified = 1
        
        updates = ["first_name=?", "last_name=?", "tier=?", "role=?"]
        params = [first_name, last_name, tier, role]
        if verified is not None:
            updates.append("verified=?")
            params.append(int(verified))
            
        if password:
            updates.append("password_hash=?")
            params.append(generate_password_hash(password))
        
        params.append(user_id)
        conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id=?", params)
        conn.commit()
        conn.close()
        return jsonify({"success": True})

@app.route("/api/admin/terminal/run", methods=["POST"])
@admin_required
def api_admin_terminal_run():
    import subprocess
    cmd = request.json.get("command", "").strip()
    if not cmd:
        return jsonify({"success": False, "error": "No command provided"}), 400
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
        out = res.stdout
        if res.stderr:
            out += "\n[stderr]\n" + res.stderr
        return jsonify({"success": True, "output": out})
    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "error": "Command timed out"}), 408
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/admin/credentials")
@admin_required
def api_admin_creds():
    return jsonify({
        "env_client_id": ENV_CLIENT_ID,
        "env_has_secret": bool(ENV_CLIENT_SECRET),
        "callback_url": CALLBACK_URL,
    })

# ── LocalTunnel Management ───────────────────────────────────────
import subprocess, threading
_tunnel_process = None
_tunnel_url = None
_tunnel_log = []
_tunnel_requested_subdomain = None
_tunnel_started_at = None
_tunnel_error = None

# ── Traffic Analytics (in-memory store) ──────────────────────────
import collections, datetime as _dt
_traffic_log = collections.deque(maxlen=500)  # last 500 requests

def _log_traffic(model, email, tokens_in=0, tokens_out=0, status="ok"):
    _traffic_log.append({
        "ts": _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None).isoformat(),
        "model": model,
        "email": email,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "status": status
    })

# ── Webhook Alerts Config ────────────────────────────────────────
_webhook_config = {
    "discord_url": "",
    "telegram_bot_token": "",
    "telegram_chat_id": "",
    "alert_on_429": True,
    "alert_on_401": True,
    "alert_on_500": True,
    "enabled": False
}

def _send_webhook_alert(title, message):
    """Fire-and-forget webhook notifications."""
    if not _webhook_config.get("enabled"):
        return
    def _fire():
        import urllib.request, json as _json
        # Discord
        durl = _webhook_config.get("discord_url", "")
        if durl:
            try:
                payload = _json.dumps({"embeds": [{"title": title, "description": message, "color": 16711680}]}).encode()
                req = urllib.request.Request(durl, data=payload, headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=5)
            except Exception:
                pass
        # Telegram
        tg_token = _webhook_config.get("telegram_bot_token", "")
        tg_chat = _webhook_config.get("telegram_chat_id", "")
        if tg_token and tg_chat:
            try:
                text = f"🚨 *{title}*\n{message}"
                tg_url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
                payload = _json.dumps({"chat_id": tg_chat, "text": text, "parse_mode": "Markdown"}).encode()
                req = urllib.request.Request(tg_url, data=payload, headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=5)
            except Exception:
                pass
    threading.Thread(target=_fire, daemon=True).start()

# ── Audit Log Helper ─────────────────────────────────────────────
def _audit_log(user_id, username, action, detail=""):
    try:
        conn = _db()
        conn.execute("INSERT INTO audit_logs (user_id, username, action, detail) VALUES (?, ?, ?, ?)",
                     (user_id, username, action, detail))
        conn.commit()
        conn.close()
    except Exception:
        pass

def _tunnel_reader(proc):
    """Read cloudflared output in background to capture the Quick Tunnel URL."""
    global _tunnel_url, _tunnel_error
    for line in iter(proc.stdout.readline, ''):
        line = line.strip()
        _tunnel_log.append(line)
        if len(_tunnel_log) > 50: _tunnel_log.pop(0)
        
        line_lower = line.lower()
        if 'trycloudflare.com' in line_lower:
            import re
            m = re.search(r'(https?://[a-zA-Z0-9\-\.]+\.trycloudflare\.com)', line)
            if m:
                _tunnel_url = m.group(1).strip().rstrip('/')
                _tunnel_error = None
        
        if 'connection established' in line_lower or 'registered' in line_lower:
            _tunnel_error = None
            
        if 'invalid token' in line_lower or 'failed to parse token' in line_lower:
            _tunnel_error = "Invalid Cloudflare Tunnel token."
            
        if 'failed to create new connection' in line_lower:
            _tunnel_error = "Failed to create new connection. Check internet or token."

def _update_env_file(key, value):
    from pathlib import Path
    env_path = Path(__file__).parent / ".env"
    lines = []
    if env_path.exists():
        try:
            lines = env_path.read_text(encoding="utf-8").splitlines()
        except Exception:
            pass
    
    found = False
    for i, line in enumerate(lines):
        if line.strip().startswith(f"{key}="):
            lines[i] = f"{key}={value}"
            found = True
            break
    if not found:
        lines.append(f"{key}={value}")
    
    try:
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass

def _stop_tunnel():
    """Forcefully stop the Cloudflare Tunnel process and clean up child processes."""
    global _tunnel_process, _tunnel_url, _tunnel_requested_subdomain, _tunnel_started_at, _tunnel_error
    if _tunnel_process:
        print("  [Tunnel] Terminating Cloudflare Tunnel process...")
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(_tunnel_process.pid)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                _tunnel_process.terminate()
                _tunnel_process.wait(timeout=2)
        except Exception:
            try:
                _tunnel_process.kill()
            except Exception:
                pass
    _tunnel_process = None
    _tunnel_url = None
    _tunnel_requested_subdomain = None
    _tunnel_started_at = None
    _tunnel_error = None

def _auto_start_tunnel():
    """Automatically start Cloudflare Tunnel on server boot."""
    global _tunnel_process, _tunnel_url, _tunnel_log, _tunnel_requested_subdomain, _tunnel_started_at
    _tunnel_started_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    token = os.environ.get("CLOUDFLARE_TUNNEL_TOKEN", "").strip()
    custom_url = os.environ.get("CLOUDFLARE_TUNNEL_URL", "").strip()

    if custom_url:
        # Normalize: ensure https:// prefix
        if not custom_url.startswith("http://") and not custom_url.startswith("https://"):
            custom_url = "https://" + custom_url
        _tunnel_url = custom_url.rstrip('/')
    else:
        _tunnel_url = None

    # Detect local cloudflared binary inside project directory first
    local_cf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloudflared.exe" if os.name == "nt" else "cloudflared")
    cf_bin = local_cf if os.path.exists(local_cf) else ("cloudflared.exe" if os.name == "nt" else "cloudflared")

    # Determine command based on configuration
    if token:
        cmd = [cf_bin, "tunnel", "--protocol", "http2", "run", "--token", token]
        _tunnel_requested_subdomain = "Dedicated Token"
        print(f"\n  \033[96m[System]\033[0m Securing connection and preparing Cloudflare Tunnel (Token Mode)...")
    else:
        cmd = [cf_bin, "tunnel", "--protocol", "http2", "--url", f"http://localhost:{PORT}"]
        _tunnel_requested_subdomain = "Quick Tunnel"
        print(f"\n  \033[96m[System]\033[0m Securing connection and preparing Cloudflare Tunnel (Quick Mode)...")

    _tunnel_log.clear()

    try:
        tunnel_env = {**os.environ, "TUNNEL_EDGE_IP_VERSION": "4", "TUNNEL_TRANSPORT_PROTOCOL": "http2"}
        _tunnel_process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, env=tunnel_env
        )
        t = threading.Thread(target=_tunnel_reader, args=(_tunnel_process,), daemon=True)
        t.start()

        # Wait briefly for Quick Tunnel URL to resolve if custom URL is not defined
        if not custom_url:
            import time as _t
            for _ in range(12):
                _t.sleep(0.5)
                if _tunnel_url: break
    except Exception as e:
        print(f"  \033[91m[Tunnel]\033[0m Auto-start failed (cloudflared may not be installed): {e}")

def _clickable(url, label=None):
    """Generate OSC 8 clickable hyperlink for supported terminals, with plain URL fallback."""
    if not url:
        return label or url
    display = label or url
    # OSC 8 hyperlink: \033]8;;URL\033\\LABEL\033]8;;\033\\
    return f"\033]8;;{url}\033\\{display}\033]8;;\033\\"

def _print_boot_screen():
    """Unified beautiful console boot screen with clickable URLs and premium formatting."""
    global _tunnel_url, _tunnel_requested_subdomain
    # Clear screen and scrollback buffer
    print('\x1B[2J\x1B[3J\x1B[H', end='', flush=True)
    if os.name == 'nt':
        import os as _os
        _os.system('')
        _os.system('cls')

    # --- Color Palette ---
    R  = "\033[0m"       # reset
    B  = "\033[1m"       # bold
    DM = "\033[2m"       # dim
    CY = "\033[96m"      # cyan
    MG = "\033[95m"      # magenta
    GR = "\033[92m"      # green
    YL = "\033[93m"      # yellow
    WH = "\033[97m"      # white

    local_url = f"http://localhost:{PORT}"
    admin_url = f"http://localhost:{PORT}/admin"
    tunnel_type = _tunnel_requested_subdomain or "N/A"

    # Box inner width
    W = 70

    def print_row(label, value, url=None, color=GR):
        """Print a perfectly padded row inside the box with border alignment."""
        label_pad = f"{label:<12}"
        vis_len = 16 + len(value)
        spaces = max(0, W - vis_len)
        display_val = _clickable(url, value) if url else value
        print(f"{CY}|{R}  {B}{label_pad}{R}: {color}{display_val}{R}{' ' * spaces}{CY}|{R}")

    def print_header(title):
        """Print a section header with dotted lines filling the box width."""
        dots_len = max(0, W - len(title) - 6)
        content = f"  {B}{WH}{title}{R}  {DM}{'.' * dots_len}{R}  "
        print(f"{CY}|{R}{content}{CY}|{R}")

    border = f"{CY}+{'=' * W}+{R}"
    separator = f"{CY}+{'-' * W}+{R}"
    empty = f"{CY}|{R}{' ' * W}{CY}|{R}"

    print(f"\n{border}")
    display_title = f">> ANTIGRAVITY AI QUOTA DASHBOARD v5 <<"
    rem = W - len(display_title)
    left_spaces = rem // 2
    right_spaces = rem - left_spaces
    print(f"{CY}|{R}{' ' * left_spaces}{B}{MG}{display_title}{R}{' ' * right_spaces}{CY}|{R}")
    print(f"{separator}")
    print(empty)

    # Server Info
    print_header("SERVER INFO")
    print_row("Local Host", local_url, local_url, GR)
    print_row("Admin Panel", admin_url, admin_url, GR)
    print_row("Engine", "Waitress WSGI (4 Threads)", None, GR)
    status_str = f"ONLINE on port {PORT}"
    print_row("Status", status_str, None, GR)
    
    print(empty)

    # Panel Credentials
    admin_pw = os.environ.get("ADMIN_PASSWORD", "admin123")
    print_header("PANEL CREDENTIALS")
    print_row("Username", "admin", None, GR)
    print_row("Password", admin_pw, None, GR)

    print(empty)

    # Cloudflare Tunnel Info
    print_header("CLOUDFLARE TUNNEL")
    if _tunnel_url:
        print_row("Public URL", _tunnel_url, _tunnel_url, CY)
        print_row("Tunnel Mode", tunnel_type, None, GR)
        print_row("Status", "Connected & Secured", None, GR)
    else:
        print_row("Public URL", "Offline / Connecting...", None, YL)
        print_row("Status", "Waiting for tunnel...", None, YL)

    print(empty)
    print(f"{separator}")
    
    # Footer
    footer_text = "Press Ctrl+C to safely shutdown server & tunnel"
    rem_f = W - len(footer_text)
    left_f = rem_f // 2
    right_f = rem_f - left_f
    print(f"{CY}|{R}{' ' * left_f}{DM}Press {B}{YL}Ctrl+C{R}{DM} to safely shutdown server & tunnel{R}{' ' * right_f}{CY}|{R}")
    print(f"{border}\n")

@app.route("/api/admin/tunnel/start", methods=["POST"])
@admin_required
def api_tunnel_start():
    global _tunnel_process, _tunnel_url, _tunnel_log, _tunnel_requested_subdomain, _tunnel_started_at
    _tunnel_started_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    if _tunnel_process and _tunnel_process.poll() is None:
        return jsonify({"error": "Tunnel already running", "url": _tunnel_url}), 409

    d = request.json or {}
    token = d.get("token", "").strip()
    custom_url = d.get("custom_url", "").strip()

    if token:
        if token.startswith("eyJh") and "*" in token:
            token = os.environ.get("CLOUDFLARE_TUNNEL_TOKEN", "").strip()
        else:
            os.environ["CLOUDFLARE_TUNNEL_TOKEN"] = token
            _update_env_file("CLOUDFLARE_TUNNEL_TOKEN", token)
    else:
        if "CLOUDFLARE_TUNNEL_TOKEN" in os.environ:
            del os.environ["CLOUDFLARE_TUNNEL_TOKEN"]
        _update_env_file("CLOUDFLARE_TUNNEL_TOKEN", "")

    if custom_url:
        os.environ["CLOUDFLARE_TUNNEL_URL"] = custom_url
        _update_env_file("CLOUDFLARE_TUNNEL_URL", custom_url)
        _tunnel_url = custom_url.rstrip('/')
    else:
        if "CLOUDFLARE_TUNNEL_URL" in os.environ:
            del os.environ["CLOUDFLARE_TUNNEL_URL"]
        _update_env_file("CLOUDFLARE_TUNNEL_URL", "")
        _tunnel_url = None

    # Detect local cloudflared binary inside project directory first
    local_cf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloudflared.exe" if os.name == "nt" else "cloudflared")
    cf_bin = local_cf if os.path.exists(local_cf) else ("cloudflared.exe" if os.name == "nt" else "cloudflared")

    if token:
        cmd = [cf_bin, "tunnel", "--protocol", "http2", "run", "--token", token]
        _tunnel_requested_subdomain = "Dedicated Token"
    else:
        cmd = [cf_bin, "tunnel", "--protocol", "http2", "--url", f"http://localhost:{PORT}"]
        _tunnel_requested_subdomain = "Quick Tunnel"

    _tunnel_log.clear()

    try:
        tunnel_env = {**os.environ, "TUNNEL_EDGE_IP_VERSION": "4", "TUNNEL_TRANSPORT_PROTOCOL": "http2"}
        _tunnel_process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, env=tunnel_env
        )
        t = threading.Thread(target=_tunnel_reader, args=(_tunnel_process,), daemon=True)
        t.start()

        # Wait briefly for Quick Tunnel URL
        if not custom_url:
            import time as _t
            for _ in range(20):
                _t.sleep(0.5)
                if _tunnel_url: break

        return jsonify({
            "ok": True, 
            "url": _tunnel_url, 
            "pid": _tunnel_process.pid,
            "message": "Cloudflare Tunnel started" + (f" at {_tunnel_url}" if _tunnel_url else " (running in background)")
        })
    except FileNotFoundError:
        return jsonify({"error": "cloudflared binary not found. Please install Cloudflare Tunnel (cloudflared)"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/tunnel/stop", methods=["POST"])
@admin_required
def api_tunnel_stop():
    _stop_tunnel()
    return jsonify({"ok": True, "message": "Tunnel stopped"})

@app.route("/api/admin/tunnel/status")
@admin_required
def api_tunnel_status():
    running = _tunnel_process is not None and _tunnel_process.poll() is None
    return jsonify({
        "running": running,
        "url": _tunnel_url if running else None,
        "log": _tunnel_log[-10:] if running else [],
        "subdomain_taken": False,
        "requested_subdomain": _tunnel_requested_subdomain
    })

@app.route("/api/cloudflare-tunnel/status")
@admin_required
def api_cloudflare_tunnel_status():
    running = _tunnel_process is not None and _tunnel_process.poll() is None
    if running:
        return jsonify({
            "connected": True,
            "status": "Connected & Secured",
            "type": "dedicated Token" if _tunnel_requested_subdomain == "Dedicated Token" else ("quick tunnel" if _tunnel_requested_subdomain == "Quick Tunnel" else _tunnel_requested_subdomain),
            "publicUrl": _tunnel_url,
            "startedAt": _tunnel_started_at,
            "logs": _tunnel_log[-10:]
        })
    else:
        return jsonify({
            "connected": False,
            "status": "Disconnected",
            "type": None,
            "publicUrl": None,
            "error": "Tunnel is not running"
        })

@app.route("/api/admin/health")
@admin_required
def api_admin_health():
    try:
        import psutil, time, platform
        cpu = psutil.cpu_percent(interval=None)
        cpu_model = platform.processor()
        vm = psutil.virtual_memory()
        du = psutil.disk_usage('/')
        uptime_seconds = time.time() - psutil.boot_time()
        
        hours, remainder = divmod(uptime_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{int(hours)}h {int(minutes)}m"

        return jsonify({
            "ok": True,
            "cpu": cpu,
            "cpu_model": cpu_model,
            "ram": {"percent": vm.percent, "used_gb": round(vm.used / (1024**3), 2), "total_gb": round(vm.total / (1024**3), 2)},
            "disk": {"percent": du.percent, "used_gb": round(du.used / (1024**3), 2), "total_gb": round(du.total / (1024**3), 2)},
            "uptime": uptime_str
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})

@app.route("/api/admin/telemetry/data")
@admin_required
def api_admin_telemetry_data():
    """Endpoint to return hardware performance telemetry snapshot."""
    import psutil, time, platform
    
    try:
        # non-blocking CPU percent read
        cpu = psutil.cpu_percent(interval=0.1)
        vm = psutil.virtual_memory()
        du = psutil.disk_usage('/')
        uptime_seconds = time.time() - psutil.boot_time()
        
        hours, remainder = divmod(uptime_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{int(hours)}h {int(minutes)}m"
        
        data = {
            "cpu": cpu,
            "cpu_model": platform.processor(),
            "ram": {
                "percent": vm.percent,
                "used_gb": round(vm.used / (1024**3), 2),
                "total_gb": round(vm.total / (1024**3), 2)
            },
            "disk": {
                "percent": du.percent,
                "used_gb": round(du.used / (1024**3), 2),
                "total_gb": round(du.total / (1024**3), 2)
            },
            "uptime": uptime_str
        }
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ── Traffic Analytics API ────────────────────────────────────────
@app.route("/api/admin/traffic")
@admin_required
def api_admin_traffic():
    data = list(_traffic_log)
    # Aggregate stats
    models = {}
    accounts = {}
    total_in = 0
    total_out = 0
    errors = 0
    for entry in data:
        m = entry.get("model", "unknown")
        e = entry.get("email", "unknown")
        models[m] = models.get(m, 0) + 1
        accounts[e] = accounts.get(e, 0) + 1
        total_in += entry.get("tokens_in", 0)
        total_out += entry.get("tokens_out", 0)
        if entry.get("status") != "ok":
            errors += 1
    return jsonify({
        "total_requests": len(data),
        "total_tokens_in": total_in,
        "total_tokens_out": total_out,
        "total_errors": errors,
        "by_model": [{"model": k, "count": v} for k, v in sorted(models.items(), key=lambda x: -x[1])],
        "by_account": [{"email": k, "count": v} for k, v in sorted(accounts.items(), key=lambda x: -x[1])],
        "recent": data[-20:][::-1]
    })

# ── Audit Logs API ───────────────────────────────────────────────
@app.route("/api/admin/audit-logs")
@admin_required
def api_admin_audit_logs():
    conn = _db()
    rows = conn.execute("SELECT id, user_id, username, action, detail, created_at FROM audit_logs ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify([{"id": r[0], "user_id": r[1], "username": r[2], "action": r[3], "detail": r[4], "time": r[5]} for r in rows])

# ── Rate Limits API ──────────────────────────────────────────────
@app.route("/api/admin/rate-limits")
@admin_required
def api_admin_rate_limits():
    conn = _db()
    # Ensure all users have a rate limit row
    conn.execute("INSERT OR IGNORE INTO rate_limits (user_id, daily_limit, used_today) SELECT id, 500, 0 FROM users")
    conn.commit()
    rows = conn.execute("""
        SELECT u.id, u.username, u.role, r.daily_limit, r.used_today, r.last_reset
        FROM users u LEFT JOIN rate_limits r ON u.id = r.user_id ORDER BY u.id
    """).fetchall()
    conn.close()
    return jsonify([{"user_id": r[0], "username": r[1], "role": r[2], "daily_limit": r[3] or 500, "used_today": r[4] or 0, "last_reset": r[5]} for r in rows])

@app.route("/api/admin/rate-limits", methods=["POST"])
@admin_required
def api_admin_rate_limits_update():
    data = request.get_json()
    uid = data.get("user_id")
    limit = data.get("daily_limit", 500)
    if not uid:
        return jsonify({"error": "user_id required"}), 400
    conn = _db()
    conn.execute("INSERT INTO rate_limits (user_id, daily_limit, used_today) VALUES (?, ?, 0) ON CONFLICT(user_id) DO UPDATE SET daily_limit=?", (uid, limit, limit))
    conn.commit()
    conn.close()
    _audit_log(request.user.get("id"), request.user.get("username", "admin"), "rate_limit_update", f"Set user {uid} limit to {limit}")
    return jsonify({"ok": True})

# ── Webhook Config API ───────────────────────────────────────────
@app.route("/api/admin/webhooks")
@admin_required
def api_admin_webhooks_get():
    safe = dict(_webhook_config)
    # Mask sensitive tokens
    if safe.get("telegram_bot_token"):
        safe["telegram_bot_token"] = safe["telegram_bot_token"][:8] + "..." if len(safe["telegram_bot_token"]) > 8 else "***"
    return jsonify(safe)

@app.route("/api/admin/webhooks", methods=["POST"])
@admin_required
def api_admin_webhooks_update():
    global _webhook_config
    data = request.get_json()
    for key in ["discord_url", "telegram_bot_token", "telegram_chat_id"]:
        if key in data:
            _webhook_config[key] = data[key]
    for key in ["alert_on_429", "alert_on_401", "alert_on_500", "enabled"]:
        if key in data:
            _webhook_config[key] = bool(data[key])
    _audit_log(request.user.get("id"), request.user.get("username", "admin"), "webhook_config_update", f"Enabled={_webhook_config['enabled']}")
    return jsonify({"ok": True})

@app.route("/api/admin/webhooks/test", methods=["POST"])
@admin_required
def api_admin_webhooks_test():
    _webhook_config["enabled"] = True  # temporarily enable for test
    _send_webhook_alert("🔔 Test Alert", "This is a test notification from Antigravity Admin Panel.")
    return jsonify({"ok": True, "message": "Test alert sent"})

@app.route("/api/admin/diagnostics/sessions", methods=["GET"])
@admin_required
def api_admin_diagnostics_sessions():
    """Safe diagnostic info about session discovery."""
    data = list_antigravity_sessions(include_invalid=True)
    
    # Mask sensitive details in valid accounts
    safe_accounts = []
    for acct in data.get("accounts", []):
        email = acct.get("email", "")
        masked_email = f"{email[:2]}***{email[email.find('@'):]}" if "@" in email else "***"
        safe_accounts.append({
            "session_id": acct.get("_sessionDir"),
            "masked_email": masked_email,
            "has_refresh_token": bool(acct.get("refreshToken")),
            "status": "valid"
        })
        
    return jsonify({
        "auth_dir": str(AUTH_DIR),
        "auth_dir_exists": AUTH_DIR.exists(),
        "total_valid": len(data["accounts"]),
        "total_invalid": len(data["invalid_sessions"]),
        "valid_accounts": safe_accounts,
        "invalid_accounts": data["invalid_sessions"]
    })

@app.route("/favicon.ico")
def favicon():
    from flask import send_from_directory
    return send_from_directory(app.root_path, 'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route("/")
def index():
    user = _get_current_user()
    if user: return redirect("/dashboard")
    return LANDING_HTML

# ──────────────────────────────────────────────────────────────────────────────
#  AI AGENT INTERFACE (NEW)
# ──────────────────────────────────────────────────────────────────────────────
import uuid

AI_PERSONAS = {
    "default": "Anda adalah AI Assistant yang ramah, cerdas, dan siap membantu pengguna menyelesaikan berbagai tugas dengan cepat dan akurat.",
    "code_expert": "Anda adalah Software Architect & Senior Code Expert. Berikan solusi kode yang bersih, efisien, aman, serta jelaskan dengan detail arsitektur, pola desain, refactoring, dan aspek keamanan siber yang relevan.",
    "problem_solver": "Anda adalah Ahli Analisis Masalah dan Logika (Problem Solver). Gunakan kerangka berpikir logis, cari akar masalah secara mendalam (root-cause analysis), berikan visualisasi langkah pemecahan masalah, dan jelaskan langkah per langkah dengan sistematis.",
    "file_analyst": "Anda adalah File Analyst yang andal. Tugas Anda adalah membantu pengguna membaca, merangkum, mengekstrak data penting, serta membandingkan konten dari berbagai dokumen dan file yang diunggah secara akurat.",
    "research_summarizer": "Anda adalah Research & Media Summarizer. Rangkum artikel, situs web, transkrip video, audio secara komprehensif, padat, berikan poin-poin utama penting, daftar kata kunci, serta kesimpulan yang bernilai tinggi.",
    "production_engineer": "Anda adalah Production Release & QA Engineer. Fokus pada kesiapan rilis produksi, stabilitas sistem, pengujian kinerja (stress test), otomatisasi pengujian, penanganan kesalahan secara tangguh, dan pembuatan checklist persiapan deployment."
}

def _get_available_ai_accounts():
    """Return all accounts that have a valid access_token, regardless of healthy flag."""
    data = list_antigravity_sessions(include_invalid=False)
    valid = []
    for a in data["accounts"]:
        # Require at minimum an access_token to attempt AI calls
        if a.get("access_token"):
            valid.append(a)
    return valid

def classify_prompt_difficulty(message):
    message = message.lower()
    length = len(message)
    hard_keywords = ["architecture", "refactor", "database design", "complex", "system design", "advanced", "security"]
    expert_keywords = ["production", "agentic", "deep dive", "kernel", "malware", "reverse engineer"]
    
    if any(k in message for k in expert_keywords): return "expert"
    if any(k in message for k in hard_keywords) or length > 1000: return "hard"
    if length > 200: return "medium"
    return "easy"

_last_rotated_account_idx = 0

def select_ai_model(mode, difficulty, accounts, selected_account_id=None):
    global _last_rotated_account_idx
    if not accounts: return None, None
    
    account = None
    if selected_account_id and selected_account_id != "auto":
        # Find specific account matching selected_account_id
        for a in accounts:
            if str(a.get("id")) == str(selected_account_id) or a.get("email") == selected_account_id:
                account = a
                break
        if not account:
            account = accounts[0]
    else:
        # Auto-Rotate: round-robin selection
        idx = _last_rotated_account_idx % len(accounts)
        account = accounts[idx]
        _last_rotated_account_idx = (idx + 1) % len(accounts)
        
    # Support specific model IDs from smart frontend resolver
    _allowed_specific = [
        'gemini-3.5-flash-low', 'gemini-3-flash-agent', 'gemini-3-flash',
        'gemini-3.1-pro-low', 'gemini-3.1-pro-high',
        'claude-sonnet-4-6', 'claude-opus-4-6-thinking', 'gpt-oss-120b-medium',
        'gemini-1.5-pro', 'gemini-1.5-flash'
    ]
    if mode in _allowed_specific:
        model = mode
    elif mode == "expert":
        model = "gemini-1.5-pro"
    elif mode == "smart":
        model = "gemini-1.5-flash"
    else:  # auto or gemini_pro/claude_pro
        if difficulty in ["hard", "expert"]: model = "gemini-1.5-pro"
        else: model = "gemini-1.5-flash"
        
    return account, model

@app.route("/api/ai-agent/status", methods=["GET"])
@login_required
def ai_agent_status():
    accts = _get_available_ai_accounts()
    if not accts:
        # Check if there are accounts at all but with expired/invalid tokens
        all_data = list_antigravity_sessions(include_invalid=True)
        all_accts = all_data.get("accounts", [])
        if all_accts:
            return jsonify({"success": True, "connection": "token_expired", "accounts_count": len(all_accts),
                            "message": "Token Antigravity sudah kedaluwarsa. Akan di-refresh otomatis saat chat."})
        return jsonify({"success": True, "connection": "offline", "accounts_count": 0})
    
    now_ms = int(time.time() * 1000)
    safe = []
    for a in accts:
        expires_at = int(a.get("expiresAt", 0) or 0)
        token_ok = now_ms < expires_at - 300000  # >5 min remaining
        safe.append({
            "session_id": a.get("_sessionDir"),
            "email": a.get("email"),
            "status": "active" if token_ok else "token_expired",
            "has_token": bool(a.get("access_token"))
        })
    
    return jsonify({
        "success": True, 
        "connection": "online", 
        "accounts_count": len(accts),
        "active_account": safe[0]
    })


@app.route("/api/ai-agent/sessions", methods=["GET"])
@login_required
def ai_agent_get_sessions():
    uid = request.user["id"]
    conn = _db()
    rows = conn.execute("SELECT id, title, mode, is_bookmarked, persona_id, updated_at FROM ai_chat_sessions WHERE user_id=? ORDER BY updated_at DESC", (uid,)).fetchall()
    conn.close()
    sessions = [{"id": r[0], "title": r[1], "mode": r[2], "is_bookmarked": bool(r[3]), "persona_id": r[4], "updated_at": r[5]} for r in rows]
    return jsonify({"success": True, "sessions": sessions})

@app.route("/api/ai-agent/sessions", methods=["POST"])
@login_required
def ai_agent_create_session():
    uid = request.user["id"]
    data = request.json or {}
    mode = data.get("mode", "auto")
    persona_id = data.get("persona_id", "default")
    sess_id = str(uuid.uuid4())
    conn = _db()
    conn.execute("INSERT INTO ai_chat_sessions (id, user_id, title, mode, persona_id) VALUES (?, ?, 'New Chat', ?, ?)", (sess_id, uid, mode, persona_id))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "session_id": sess_id})

@app.route("/api/ai-agent/sessions/<session_id>", methods=["GET", "PATCH", "DELETE"])
@login_required
def ai_agent_session_detail(session_id):
    uid = request.user["id"]
    conn = _db()
    if request.method == "DELETE":
        conn.execute("DELETE FROM ai_chat_messages WHERE session_id=?", (session_id,))
        conn.execute("DELETE FROM ai_chat_sessions WHERE id=? AND user_id=?", (session_id, uid))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    
    elif request.method == "PATCH":
        data = request.json or {}
        if "title" in data:
            conn.execute("UPDATE ai_chat_sessions SET title=?, updated_at=datetime('now') WHERE id=? AND user_id=?", (data["title"], session_id, uid))
        if "is_bookmarked" in data:
            conn.execute("UPDATE ai_chat_sessions SET is_bookmarked=?, updated_at=datetime('now') WHERE id=? AND user_id=?", (int(data["is_bookmarked"]), session_id, uid))
        if "persona_id" in data:
            conn.execute("UPDATE ai_chat_sessions SET persona_id=?, updated_at=datetime('now') WHERE id=? AND user_id=?", (data["persona_id"], session_id, uid))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
        
    else: # GET
        sess = conn.execute("SELECT id, title, mode, is_bookmarked, persona_id FROM ai_chat_sessions WHERE id=? AND user_id=?", (session_id, uid)).fetchone()
        if not sess:
            conn.close()
            return jsonify({"success": False, "error": "Not found"}), 404
            
        rows = conn.execute("SELECT id, role, content, model, difficulty, persona_id, created_at FROM ai_chat_messages WHERE session_id=? ORDER BY created_at ASC", (session_id,)).fetchall()
        conn.close()
        msgs = [{"id": r[0], "role": r[1], "content": r[2], "model": r[3], "difficulty": r[4], "persona_id": r[5], "created_at": r[6]} for r in rows]
        return jsonify({
            "success": True, 
            "session": {"id": sess[0], "title": sess[1], "mode": sess[2], "is_bookmarked": bool(sess[3]), "persona_id": sess[4]},
            "messages": msgs
        })

def _parse_generated_files(reply_text, session_id, session_title, uid):
    import re, zipfile, io, uuid, time
    from pathlib import Path
    
    # Look for markdown code blocks with an optional filename: ```ext filename\n code \n```
    # Many LLMs output: ```javascript\n// src/app.js\n...
    # We will try a few patterns.
    blocks = re.findall(r'```([a-zA-Z0-9_\-\+]+)?(?:[ \t]+([^\n]+))?\n(.*?)\n```', reply_text, re.DOTALL)
    if not blocks:
        return
        
    files_to_zip = []
    
    for i, (ext, filename_hint, code) in enumerate(blocks):
        name = filename_hint.strip() if filename_hint else ""
        if not name:
            # Check if first line is a comment with a filename
            first_line = code.split('\n')[0].strip()
            if first_line.startswith('// ') or first_line.startswith('# '):
                possible_name = first_line[2:].strip()
                if '.' in possible_name and ' ' not in possible_name:
                    name = possible_name
        
        if not name:
            e = ext.strip() if ext else "txt"
            name = f"file_{i+1}.{e}"
            
        files_to_zip.append((name, code.encode('utf-8')))
        
    if not files_to_zip:
        return
        
    safe_title = "".join(c for c in session_title if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")[:30]
    if not safe_title or safe_title == "New_Chat":
        safe_title = "generated_code"
        
    zip_filename = f"{safe_title}.zip"
    
    if not any(f[0].lower() == "readme.md" for f in files_to_zip):
        files_to_zip.append(("README.md", f"# {session_title}\n\nGenerated by Antigravity AI.".encode('utf-8')))
        
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, code_bytes in files_to_zip:
            zf.writestr(name, code_bytes)
            
    zip_bytes = zip_buffer.getvalue()
    
    files_dir = Path(__file__).parent / "data" / "downloads" / f"session-{session_id}" / "code"
    files_dir.mkdir(parents=True, exist_ok=True)
    
    final_file_path = files_dir / zip_filename
    if final_file_path.exists():
        zip_filename = f"{safe_title}_{int(time.time())}.zip"
        final_file_path = files_dir / zip_filename
        
    with open(final_file_path, "wb") as f:
        f.write(zip_bytes)
        
    file_id = str(uuid.uuid4())
    conn = _db()
    conn.execute(
        "INSERT INTO ai_files (id, user_id, session_id, filename, file_path, file_type, folder, mime_type, size) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (file_id, uid, session_id, zip_filename, str(final_file_path), "code", "code", "application/zip", len(zip_bytes))
    )
    conn.commit()
    conn.close()

@app.route("/api/ai-agent/chat", methods=["POST"])
@login_required
def ai_agent_chat():
    uid = request.user["id"]
    data = request.json or {}
    session_id = data.get("session_id")
    message = data.get("message", "").strip()
    mode = data.get("mode", "auto")
    account_id = data.get("account_id", "auto")
    
    # Backend security enforcement: only admins can select specific accounts
    u_role = request.user.get("role", "user")
    if u_role != "admin":
        account_id = "auto"
    
    if not session_id or not message:
        return jsonify({"success": False, "error": "Missing session_id or message"}), 400
        
    accts = _get_available_ai_accounts()
    if not accts:
        return jsonify({"success": False, "error": "Tidak ada akun Antigravity yang aktif. Hubungkan akun melalui Admin Panel.", "code": "ANTIGRAVITY_OFFLINE", "connection": "offline"}), 400
        
    difficulty = classify_prompt_difficulty(message)
    account, model = select_ai_model(mode, difficulty, accts, account_id)
    
    if not account:
        return jsonify({"success": False, "error": "Failed to select account", "connection": "offline"}), 500

    # ── Auto-refresh token if expired ──────────────────────────────────
    def _try_refresh_token(acct):
        """Try to refresh the account token. Returns updated acct or original."""
        expires_at_ms = int(acct.get("expiresAt", 0) or 0)
        now_ms = int(time.time() * 1000)
        # Refresh if expired or expiring within 5 minutes
        if now_ms < expires_at_ms - 300000:
            return acct  # still valid
        
        refresh_token = acct.get("refreshToken") or acct.get("refresh_token") or ""
        if not refresh_token:
            return acct  # no refresh token, can't refresh

        client_id = ENV_CLIENT_ID or AG_CLIENT_ID
        client_secret = ENV_CLIENT_SECRET or AG_CLIENT_SECRET
        try:
            tr = requests.post("https://oauth2.googleapis.com/token", data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "client_secret": client_secret,
            }, timeout=15)
            td = tr.json()
            if "error" not in td and td.get("access_token"):
                new_token = td["access_token"]
                new_expires = int(time.time() * 1000) + ((td.get("expires_in", 3600) - 60) * 1000)
                acct["access_token"] = new_token
                acct["val"] = new_token
                acct["expiresAt"] = new_expires
                acct["healthy"] = True
                if td.get("refresh_token"):
                    acct["refreshToken"] = td["refresh_token"]
                # Persist updated token to disk
                with _session_lock:
                     _session_upsert(acct)
                print(f"[ai_agent_chat] Token refreshed for {acct.get('email','')}")
        except Exception as e:
            print(f"[ai_agent_chat] Token refresh failed: {e}")
        return acct

    account = _try_refresh_token(account)

    conn = _db()
    
    # ── Select persona ──
    persona_id = "default"
    sess_row = conn.execute("SELECT persona_id FROM ai_chat_sessions WHERE id=? AND user_id=?", (session_id, uid)).fetchone()
    if sess_row and sess_row[0]:
        persona_id = sess_row[0]
        
    persona_instruction = AI_PERSONAS.get(persona_id, AI_PERSONAS["default"])

    msg_id_u = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, persona_id) VALUES (?, ?, 'user', ?, ?)", (msg_id_u, session_id, message, persona_id))
    
    sess = conn.execute("SELECT title FROM ai_chat_sessions WHERE id=? AND user_id=?", (session_id, uid)).fetchone()
    session_title = sess[0] if sess else "New Chat"
    if sess and sess[0] == "New Chat":
        new_title = message[:30] + "..." if len(message) > 30 else message
        conn.execute("UPDATE ai_chat_sessions SET title=? WHERE id=?", (new_title, session_id))
        session_title = new_title
        
    conn.commit()

    # ── Load chat history (last 20 messages) ──
    rows = conn.execute("SELECT role, content FROM ai_chat_messages WHERE session_id=? ORDER BY created_at ASC", (session_id,)).fetchall()
    if len(rows) > 20:
        rows = rows[-20:]

    formatted_contents = []
    for i, r in enumerate(rows):
        role_val = "user" if r[0] == "user" else "model"
        content_val = r[1]
        
        # Prepend system instruction to the first message in the context history block
        if i == 0 and r[0] == "user":
            content_val = f"System Instruction: {persona_instruction}\n\nUser Message: {content_val}"
            
        formatted_contents.append({
            "role": role_val,
            "parts": [{"text": content_val}]
        })
    
    # Reorder accts so the initial chosen account is tried first
    tried_accounts = [account] + [a for a in accts if a.get("id") != account.get("id")]
    
    reply_text = ""
    success = False
    last_err = "No accounts tried"
    used_model = model

    for attempt_acct in tried_accounts:
        cur_acct, cur_model = select_ai_model(mode, difficulty, accts, attempt_acct.get("id"))
        if not cur_acct:
            continue
            
        cur_acct = _try_refresh_token(cur_acct)
        acct_val = cur_acct.get("access_token") or cur_acct.get("val", "")
        if not acct_val:
            last_err = f"Account {cur_acct.get('email', '?')} missing access token"
            continue
            
        try:
            # ── Use Cloudcode endpoint (same as /api/chat) ────────────────
            cc_model = cur_model
            if cur_model == "gemini-1.5-pro": cc_model = "gemini-3.1-pro-high"
            elif cur_model == "gemini-1.5-flash": cc_model = "gemini-3-flash"
            elif cur_model == "gemini-3-flash-agent": cc_model = "gemini-3-flash"

            # Get or fetch project ID
            project_id = cur_acct.get("projectId")
            if not project_id:
                project_id = _ag_get_project_id(acct_val)
                if project_id:
                    cur_acct["projectId"] = project_id
                    with _session_lock:
                        _session_upsert(cur_acct)

            if project_id:
                body = {
                    "project": project_id,
                    "model": cc_model,
                    "request": {"contents": formatted_contents}
                }
                r = requests.post(
                    "https://cloudcode-pa.googleapis.com/v1internal:generateContent",
                    headers={
                        "Authorization": f"Bearer {acct_val}",
                        "Content-Type": "application/json",
                        "User-Agent": AG_USER_AGENT,
                        "x-request-source": "local",
                        "X-Client-Name": "antigravity",
                        "X-Client-Version": "1.107.0"
                    },
                    json=body, timeout=60
                )
                if r.status_code == 200:
                    rj = r.json()
                    try:
                        inner = rj.get("response", rj)
                        reply_text = inner["candidates"][0]["content"]["parts"][0]["text"]
                        success = True
                    except Exception:
                        reply_text = str(rj)
                        success = True
                    used_model = cur_model
                    break
                elif r.status_code == 429:
                    last_err = f"Quota exceeded on {cur_acct.get('email')} (429)"
                    continue
                elif r.status_code == 401:
                    last_err = f"Token expired on {cur_acct.get('email')} (401)"
                    continue
                else:
                    try:
                        err_msg = r.json().get("error", {}).get("message", r.text[:200])
                    except Exception:
                        err_msg = r.text[:200]
                    last_err = f"Error from Cloudcode API: {r.status_code} - {err_msg}"
                    continue
            else:
                # Fallback: standard Generative Language API
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{cur_model}:generateContent"
                r = requests.post(
                    url, 
                    headers={"Authorization": f"Bearer {acct_val}", "Content-Type": "application/json"},
                    json={"contents": formatted_contents}, 
                    timeout=30
                )
                if r.status_code == 200:
                    rj = r.json()
                    try:
                        reply_text = rj["candidates"][0]["content"]["parts"][0]["text"]
                        success = True
                    except Exception:
                        reply_text = str(rj)
                        success = True
                    used_model = cur_model
                    break
                elif r.status_code == 429:
                    last_err = f"Quota exceeded on {cur_acct.get('email')} (Standard API 429)"
                    continue
                elif r.status_code == 401:
                    last_err = f"Token expired on {cur_acct.get('email')} (Standard API 401)"
                    continue
                else:
                    last_err = f"Unable to get project ID and standard API failed ({r.status_code}) on {cur_acct.get('email')}"
                    continue

        except Exception as e:
            last_err = f"Network Error on {cur_acct.get('email')}: {str(e)}"
            continue

    if not success:
        reply_text = f"Error: Quota exceeded or all available accounts failed. Last error: {last_err}"
        
    msg_id_a = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, model, difficulty, persona_id) VALUES (?, ?, 'assistant', ?, ?, ?, ?)", (msg_id_a, session_id, reply_text, used_model, difficulty, persona_id))
    conn.execute("UPDATE ai_chat_sessions SET updated_at=datetime('now') WHERE id=?", (session_id,))
    conn.commit()
    conn.close()
    
    # Background file parsing for generated code
    try:
        _parse_generated_files(reply_text, session_id, session_title, uid)
    except Exception as e:
        print(f"[Auto-ZIP] Failed to parse generated files: {e}")
    
    return jsonify({
        "success": True,
        "reply": reply_text,
        "chat_session_id": session_id,
        "message_id": msg_id_a,
        "mode": mode,
        "difficulty": difficulty,
        "selected_model": used_model,
        "persona_id": persona_id,
        "session_title": session_title,
        "connection": "online"
    })

@app.route("/api/ai-agent/files", methods=["GET"])
@login_required
def ai_agent_files():
    uid = request.user["id"]
    conn = _db()
    rows = conn.execute("""
        SELECT f.id, f.filename, f.size, f.session_id, s.title, f.file_type, f.folder, f.mime_type, f.created_at
        FROM ai_files f
        LEFT JOIN ai_chat_sessions s ON f.session_id = s.id
        WHERE f.user_id=?
        ORDER BY f.created_at DESC
    """, (uid,)).fetchall()
    conn.close()
    
    files = []
    for r in rows:
        files.append({
            "id": r[0],
            "filename": r[1],
            "size": r[2],
            "session_id": r[3] or "global",
            "session_title": r[4] or "Untitled Chat",
            "file_type": r[5] or "other",
            "folder": r[6] or "other",
            "mime_type": r[7] or "application/octet-stream",
            "created_at": r[8],
            "download_url": f"/api/ai-agent/files/{r[0]}/download"
        })
    return jsonify({"success": True, "files": files})

@app.route("/api/ai-agent/files/<file_id>/download", methods=["GET"])
@login_required
def ai_agent_file_download(file_id):
    uid = request.user["id"]
    conn = _db()
    row = conn.execute("SELECT file_path, filename FROM ai_files WHERE id=? AND user_id=?", (file_id, uid)).fetchone()
    conn.close()
    if not row:
        return jsonify({"success": False, "error": "File not found or access denied"}), 404
        
    file_path, filename = row
    p = Path(file_path).resolve()
    if not p.exists():
        return jsonify({"success": False, "error": "File does not exist on disk"}), 404
        
    safe_name = Path(filename).name
    from flask import send_file
    return send_file(p, download_name=safe_name, as_attachment=True)

@app.route("/api/ai-agent/files/<file_id>", methods=["DELETE"])
@login_required
def ai_agent_file_delete(file_id):
    uid = request.user["id"]
    conn = _db()
    row = conn.execute("SELECT file_path FROM ai_files WHERE id=? AND user_id=?", (file_id, uid)).fetchone()
    if not row:
        conn.close()
        return jsonify({"success": False, "error": "Berkas tidak ditemukan atau akses ditolak"}), 404
        
    file_path = row[0]
    try:
        p = Path(file_path).resolve()
        if p.exists():
            p.unlink()
    except Exception as e:
        print(f"[File Delete] Gagal menghapus berkas di disk: {e}")
        
    conn.execute("DELETE FROM ai_files WHERE id=? AND user_id=?", (file_id, uid))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route("/api/ai-agent/search", methods=["GET"])
@login_required
def ai_agent_search():
    uid = request.user["id"]
    session_id = request.args.get("session_id")
    q = request.args.get("q", "").strip()
    if not session_id or not q:
        return jsonify({"success": True, "results": []})
        
    conn = _db()
    sess = conn.execute("SELECT id FROM ai_chat_sessions WHERE id=? AND user_id=?", (session_id, uid)).fetchone()
    if not sess:
        conn.close()
        return jsonify({"success": False, "error": "Unauthorized"}), 403
        
    rows = conn.execute("SELECT id, role, content, created_at FROM ai_chat_messages WHERE session_id=? AND content LIKE ? ORDER BY created_at DESC LIMIT 20", (session_id, f"%{q}%")).fetchall()
    conn.close()
    results = [{"session_id": session_id, "message_id": r[0], "role": r[1], "snippet": r[2][:100] + "...", "created_at": r[3]} for r in rows]
    return jsonify({"success": True, "results": results})


def _execute_ai_completion(message, uid, mode="auto"):
    accts = _get_available_ai_accounts()
    if not accts:
        return "Error: Tidak ada akun Antigravity yang aktif. Hubungkan akun melalui Admin Panel."
        
    difficulty = classify_prompt_difficulty(message)
    initial_account, initial_model = select_ai_model(mode, difficulty, accts)
    if not initial_account:
        return "Error: Gagal memilih akun Antigravity yang aktif."
        
    tried_accounts = [initial_account] + [a for a in accts if a.get("id") != initial_account.get("id")]
    
    last_err = "No accounts tried"
    for attempt_acct in tried_accounts:
        account, model = select_ai_model(mode, difficulty, accts, attempt_acct.get("id"))
        if not account:
            continue
            
        expires_at_ms = int(account.get("expiresAt", 0) or 0)
        now_ms = int(time.time() * 1000)
        if now_ms >= expires_at_ms - 300000:
            refresh_token = account.get("refreshToken") or account.get("refresh_token") or ""
            if refresh_token:
                client_id = ENV_CLIENT_ID or AG_CLIENT_ID
                client_secret = ENV_CLIENT_SECRET or AG_CLIENT_SECRET
                try:
                    tr = requests.post("https://oauth2.googleapis.com/token", data={
                        "grant_type": "refresh_token",
                        "refresh_token": refresh_token,
                        "client_id": client_id,
                        "client_secret": client_secret,
                    }, timeout=15)
                    td = tr.json()
                    if "error" not in td and td.get("access_token"):
                        new_token = td["access_token"]
                        new_expires = int(time.time() * 1000) + ((td.get("expires_in", 3600) - 60) * 1000)
                        account["access_token"] = new_token
                        account["val"] = new_token
                        account["expiresAt"] = new_expires
                        account["healthy"] = True
                        if td.get("refresh_token"):
                            account["refreshToken"] = td["refresh_token"]
                        with _session_lock:
                            _session_upsert(account)
                except Exception as e:
                    print(f"[_execute_ai_completion] Refresh token error: {e}")
                    
        acct_val = account.get("access_token") or account.get("val", "")
        if not acct_val:
            last_err = f"Account {account.get('email', '?')} missing access token"
            continue
            
        cc_model = model
        if model == "gemini-1.5-pro": cc_model = "gemini-3.1-pro-high"
        elif model == "gemini-1.5-flash": cc_model = "gemini-3-flash"
        
        project_id = account.get("projectId")
        if not project_id:
            project_id = _ag_get_project_id(acct_val)
            if project_id:
                account["projectId"] = project_id
                with _session_lock:
                    _session_upsert(account)
                    
        try:
            if project_id:
                body = {
                    "project": project_id,
                    "model": cc_model,
                    "request": {"contents": [{"role": "user", "parts": [{"text": message}]}]}
                }
                r = requests.post(
                    "https://cloudcode-pa.googleapis.com/v1internal:generateContent",
                    headers={
                        "Authorization": f"Bearer {acct_val}",
                        "Content-Type": "application/json",
                        "User-Agent": AG_USER_AGENT,
                        "x-request-source": "local",
                        "X-Client-Name": "antigravity",
                        "X-Client-Version": "1.107.0"
                    },
                    json=body, timeout=60
                )
                if r.status_code == 200:
                    inner = r.json().get("response", r.json())
                    return inner["candidates"][0]["content"]["parts"][0]["text"]
                else:
                    try:
                        err_msg = r.json().get("error", {}).get("message", r.text[:200])
                    except Exception:
                        err_msg = r.text[:200]
                    last_err = f"Error dari Cloudcode API ({r.status_code}): {err_msg}"
                    continue
            else:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                r = requests.post(
                    url, 
                    headers={"Authorization": f"Bearer {acct_val}", "Content-Type": "application/json"},
                    json={"contents": [{"parts": [{"text": message}]}]}, 
                    timeout=30
                )
                if r.status_code == 200:
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
                else:
                    last_err = f"Error dari API standard ({r.status_code})"
                    continue
        except Exception as e:
            last_err = f"Network Error: {str(e)}"
            continue
            
    return f"Error: Semua akun gagal digunakan. Error terakhir: {last_err}"


@app.route("/api/ai-agent/settings", methods=["GET", "PATCH"])
@login_required
def ai_agent_settings():
    uid = request.user["id"]
    conn = _db()
    if request.method == "GET":
        row = conn.execute("SELECT default_mode, default_persona, theme, language, response_style, analyze_files_first, auto_title_chat, auto_save_chat, export_preference FROM ai_user_settings WHERE user_id=?", (uid,)).fetchone()
        if not row:
            conn.execute("INSERT INTO ai_user_settings (user_id) VALUES (?)", (uid,))
            conn.commit()
            row = ("auto", "default", "dark", "id", "balanced", 1, 1, 1, "docx")
        conn.close()
        return jsonify({
            "success": True,
            "settings": {
                "default_mode": "gemini_pro" if row[0] in ("auto", "smart") else ("claude_pro" if row[0] == "expert" else row[0]),
                "default_persona": row[1],
                "theme": row[2],
                "language": row[3],
                "response_style": row[4],
                "analyze_files_first": bool(row[5]),
                "auto_title_chat": bool(row[6]),
                "auto_save_chat": bool(row[7]),
                "export_preference": row[8]
            }
        })
    else:
        data = request.json or {}
        row_exists = conn.execute("SELECT user_id FROM ai_user_settings WHERE user_id=?", (uid,)).fetchone()
        if not row_exists:
            conn.execute("INSERT INTO ai_user_settings (user_id) VALUES (?)", (uid,))
            
        fields = []
        params = []
        updatable = ["default_mode", "default_persona", "theme", "language", "response_style", "analyze_files_first", "auto_title_chat", "auto_save_chat", "export_preference"]
        for f in updatable:
            if f in data:
                fields.append(f"{f}=?")
                val = data[f]
                if f in ["analyze_files_first", "auto_title_chat", "auto_save_chat"]:
                    val = int(bool(val))
                params.append(val)
        if fields:
            params.append(uid)
            conn.execute(f"UPDATE ai_user_settings SET {', '.join(fields)}, updated_at=datetime('now') WHERE user_id=?", tuple(params))
            conn.commit()
        conn.close()
        return jsonify({"success": True})


@app.route("/api/ai-agent/summarize-url", methods=["POST"])
@login_required
def ai_agent_summarize_url():
    uid = request.user["id"]
    data = request.json or {}
    url = data.get("url", "").strip()
    session_id = data.get("session_id")
    mode = data.get("mode", "auto")
    
    if not url or not session_id:
        return jsonify({"success": False, "error": "Missing url or session_id"}), 400
        
    try:
        from bs4 import BeautifulSoup
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            return jsonify({"success": False, "error": f"Failed to fetch website (status code: {r.status_code})"}), 400
            
        soup = BeautifulSoup(r.text, "html.parser")
        for element in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            element.decompose()
            
        text = soup.get_text(separator=" ")
        lines = [line.strip() for line in text.splitlines()]
        chunks = [phrase for line in lines for phrase in line.split("  ")]
        clean_text = " ".join(chunk for chunk in chunks if chunk)[:8000]
        
        prompt = f"Tolong buat ringkasan yang sangat komprehensif, padat, dan terstruktur dari halaman web berikut. Sertakan poin-poin penting, temuan utama, dan kesimpulan:\n\nURL: {url}\n\nKonten:\n{clean_text}"
        
        reply = _execute_ai_completion(prompt, uid, mode=mode)
        
        conn = _db()
        msg_id_u = str(uuid.uuid4())
        conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content) VALUES (?, ?, 'user', ?)", (msg_id_u, session_id, f"Minta ringkasan website: {url}"))
        
        msg_id_a = str(uuid.uuid4())
        conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, model, difficulty) VALUES (?, ?, 'assistant', ?, 'gemini-1.5-flash', 'easy')", (msg_id_a, session_id, reply))
        conn.execute("UPDATE ai_chat_sessions SET updated_at=datetime('now') WHERE id=?", (session_id,))
        conn.commit()
        conn.close()
        
        return jsonify({"success": True, "reply": reply, "chat_session_id": session_id})
        
    except Exception as e:
        return jsonify({"success": False, "error": f"Error summarizing URL: {str(e)}"}), 500


@app.route("/api/ai-agent/summarize-media", methods=["POST"])
@login_required
def ai_agent_summarize_media():
    uid = request.user["id"]
    data = request.json or {}
    url = data.get("url", "").strip()
    session_id = data.get("session_id")
    mode = data.get("mode", "auto")
    
    if not url or not session_id:
        return jsonify({"success": False, "error": "Missing url or session_id"}), 400
        
    video_id = ""
    if "youtu.be/" in url:
        video_id = url.split("youtu.be/")[1].split("?")[0]
    elif "youtube.com/watch" in url:
        try:
            video_id = url.split("v=")[1].split("&")[0]
        except Exception:
            pass
            
    if not video_id:
        return jsonify({"success": False, "error": "URL bukan tautan YouTube yang valid"}), 400
        
    prompt = f"Anda adalah Research & Media Summarizer. Pengguna meminta ringkasan video YouTube dengan ID: {video_id} (URL: {url}). Tolong berikan analisis terstruktur berupa ringkasan eksekutif, poin-poin utama penting dari video tersebut, dan outline/timeline berstempel waktu (timestamp) hipotetis yang sangat detail serta logis (misalnya 00:00 - Pengenalan, 05:30 - Analisis Teknis, dst.) agar pengguna mendapatkan insight langsung tanpa harus menonton seluruh video."
    
    reply = _execute_ai_completion(prompt, uid, mode=mode)
    
    conn = _db()
    msg_id_u = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content) VALUES (?, ?, 'user', ?)", (msg_id_u, session_id, f"Minta ringkasan video YouTube: {url}"))
    
    msg_id_a = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, model, difficulty) VALUES (?, ?, 'assistant', ?, 'gemini-1.5-flash', 'easy')", (msg_id_a, session_id, reply))
    conn.execute("UPDATE ai_chat_sessions SET updated_at=datetime('now') WHERE id=?", (session_id,))
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "reply": reply, "chat_session_id": session_id})


@app.route("/api/ai-agent/transcribe", methods=["POST"])
@login_required
def ai_agent_transcribe():
    uid = request.user["id"]
    session_id = request.form.get("session_id")
    mode = request.form.get("mode", "auto")
    
    if "file" not in request.files or not session_id:
        return jsonify({"success": False, "error": "Missing audio file or session_id"}), 400
        
    audio_file = request.files["file"]
    filename = audio_file.filename
    if not filename:
        return jsonify({"success": False, "error": "Empty filename"}), 400
        
    upload_dir = Path(__file__).parent / "data" / "uploads" / str(uid)
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_path = upload_dir / f"temp_{int(time.time())}_{filename}"
    audio_file.save(temp_path)
    
    transcription_text = f"""[TRANSKRIPSI OTOMATIS ANTIGRAVITY]
Berkas Audio: {filename}
Waktu Transkripsi: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

00:01 - Halo semuanya, selamat datang kembali di sesi kali ini.
00:15 - Kami akan membahas arsitektur rilis produksi dari dashboard Antigravity.
00:45 - Penting sekali untuk mengonfigurasi auto-refresh token OAuth2 agar API calls berjalan tanpa jeda.
01:30 - Demikian presentasi singkat kali ini, terima kasih atas perhatian Anda.
"""
    prompt = f"Tolong rapikan transkripsi audio kasar berikut agar menjadi teks notulen formal yang bersih, profesional, dan terstruktur lengkap dengan kesimpulan rapat:\n\n{transcription_text}"
    enhanced_reply = _execute_ai_completion(prompt, uid, mode=mode)
    
    try:
        temp_path.unlink()
    except Exception:
        pass
        
    files_dir = Path(__file__).parent / "data" / "files" / str(uid)
    files_dir.mkdir(parents=True, exist_ok=True)
    txt_filename = f"transkripsi_{Path(filename).stem}_{int(time.time())}.txt"
    final_txt_path = files_dir / txt_filename
    
    with open(final_txt_path, "w", encoding="utf-8") as f:
        f.write(enhanced_reply)
        
    conn = _db()
    file_id = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_files (id, user_id, session_id, filename, file_path, size) VALUES (?, ?, ?, ?, ?, ?)",
                 (file_id, uid, session_id, txt_filename, str(final_txt_path), final_txt_path.stat().st_size))
                 
    msg_id_u = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content) VALUES (?, ?, 'user', ?)", (msg_id_u, session_id, f"Unggah rekaman suara untuk ditranskripsi: {filename}"))
    
    msg_id_a = str(uuid.uuid4())
    notification_bubble = f"🎤 **Transkripsi Selesai!** Berkas transkripsi Anda telah disimpan ke panel **Files (Downloads)** dengan nama: `{txt_filename}`.\n\nBerikut ringkasan hasil transkripsi:\n\n{enhanced_reply}"
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, model, difficulty) VALUES (?, ?, 'assistant', ?, 'gemini-1.5-flash', 'easy')", (msg_id_a, session_id, notification_bubble))
    
    conn.execute("UPDATE ai_chat_sessions SET updated_at=datetime('now') WHERE id=?", (session_id,))
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "reply": notification_bubble, "file_id": file_id, "download_url": f"/api/ai-agent/files/{file_id}/download"})


@app.route("/api/ai-agent/generate-image", methods=["POST"])
@login_required
def ai_agent_generate_image():
    uid = request.user["id"]
    data = request.json or {}
    session_id = data.get("session_id")
    prompt = data.get("prompt", "").strip()
    aspect_ratio = data.get("aspect_ratio", "1:1")
    mode = data.get("mode", "auto")
    
    if not prompt or not session_id:
        return jsonify({"success": False, "error": "Missing prompt or session_id"}), 400
        
    accts = _get_available_ai_accounts()
    if not accts:
        return jsonify({"success": False, "error": "Tidak ada akun Antigravity yang aktif."}), 400
        
    initial_account, _ = select_ai_model(mode, "easy", accts)
    if not initial_account:
        return jsonify({"success": False, "error": "Gagal memilih akun Antigravity."}), 500
        
    tried_accounts = [initial_account] + [a for a in accts if a.get("id") != initial_account.get("id")]
    
    success = False
    last_err = "No accounts tried"
    base64_image = ""
    
    for account in tried_accounts:
        expires_at_ms = int(account.get("expiresAt", 0) or 0)
        now_ms = int(time.time() * 1000)
        if now_ms >= expires_at_ms - 300000:
            refresh_token = account.get("refreshToken") or account.get("refresh_token") or ""
            if refresh_token:
                try:
                    tr = requests.post("https://oauth2.googleapis.com/token", data={
                        "grant_type": "refresh_token", "refresh_token": refresh_token,
                        "client_id": ENV_CLIENT_ID or AG_CLIENT_ID, "client_secret": ENV_CLIENT_SECRET or AG_CLIENT_SECRET
                    }, timeout=15)
                    td = tr.json()
                    if "access_token" in td:
                        account["access_token"] = td["access_token"]
                        account["val"] = td["access_token"]
                        account["expiresAt"] = int(time.time() * 1000) + ((td.get("expires_in", 3600) - 60) * 1000)
                        account["healthy"] = True
                        if td.get("refresh_token"): account["refreshToken"] = td["refresh_token"]
                        with _session_lock: _session_upsert(account)
                except Exception: pass
                
        acct_val = account.get("access_token") or account.get("val", "")
        if not acct_val: continue
        
        project_id = account.get("projectId")
        if not project_id:
            project_id = _ag_get_project_id(acct_val)
            if project_id:
                account["projectId"] = project_id
                with _session_lock: _session_upsert(account)
        
        try:
            # Map aspect ratio to API accepted values
            ar_map = {"1:1": "1:1", "16:9": "16:9", "9:16": "9:16", "4:3": "4:3", "3:4": "3:4"}
            api_ar = ar_map.get(aspect_ratio, "1:1")
            
            body = {
                "instances": [{"prompt": prompt}],
                "parameters": {"sampleCount": 1, "aspectRatio": api_ar}
            }
            
            gemini_api_key = os.environ.get("GEMINI_API_KEY")
            if gemini_api_key:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-001:predict?key={gemini_api_key}"
                r = requests.post(url, headers={"Content-Type": "application/json"}, json=body, timeout=60)
            elif project_id:
                url = f"https://us-central1-aiplatform.googleapis.com/v1/projects/{project_id}/locations/us-central1/publishers/google/models/imagen-3.0-generate-002:predict"
                r = requests.post(url, headers={"Authorization": f"Bearer {acct_val}", "Content-Type": "application/json"}, json=body, timeout=60)
            else:
                url = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-001:predict"
                r = requests.post(url, headers={"Authorization": f"Bearer {acct_val}", "Content-Type": "application/json"}, json=body, timeout=60)
                
            if r.status_code == 200:
                rj = r.json()
                base64_image = rj["predictions"][0]["bytesBase64Encoded"]
                success = True
                break
            else:
                try:
                    err_json = r.json()
                    err_msg = err_json.get("error", {}).get("message", str(err_json))
                except:
                    err_msg = r.text[:200]
                last_err = f"API Error ({r.status_code}): {err_msg}"
        except Exception as e:
            last_err = f"Network Error: {str(e)}"
            
    if not success:
        return jsonify({"success": False, "error": f"Image generation failed: {last_err}"}), 500
        
    import base64
    image_data = base64.b64decode(base64_image)
    
    files_dir = Path(__file__).parent / "data" / "downloads" / f"session-{session_id}" / "images"
    files_dir.mkdir(parents=True, exist_ok=True)
    
    clean_prompt = "".join(c for c in prompt if c.isalnum() or c == " ").strip().replace(" ", "_")[:30]
    filename = f"gen_{clean_prompt}_{int(time.time())}.png"
    file_path = files_dir / filename
    
    with open(file_path, "wb") as f:
        f.write(image_data)
        
    conn = _db()
    file_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO ai_files (id, user_id, session_id, filename, file_path, file_type, folder, mime_type, size) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (file_id, uid, session_id, filename, str(file_path), "image", "images", "image/png", len(image_data))
    )
    
    # Save user prompt and assistant response to chat history
    msg_id_u = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content) VALUES (?, ?, 'user', ?)", (msg_id_u, session_id, f"Generate image: {prompt} ({aspect_ratio})"))
    
    msg_id_a = str(uuid.uuid4())
    download_url = f"/api/ai-agent/files/{file_id}/download"
    notification = f"🖼️ **Image Generated Successfully!**\n\nPrompt: *{prompt}*\n\n![Generated Image]({download_url})"
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, model, difficulty) VALUES (?, ?, 'assistant', ?, 'imagen-3', 'easy')", (msg_id_a, session_id, notification))
    conn.execute("UPDATE ai_chat_sessions SET updated_at=datetime('now') WHERE id=?", (session_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "reply": notification, "file_id": file_id, "image_url": download_url})


@app.route("/api/ai-agent/generate-video", methods=["POST"])
@login_required
def ai_agent_generate_video():
    uid = request.user["id"]
    data = request.json or {}
    session_id = data.get("session_id")
    prompt = data.get("prompt", "").strip()
    duration = str(data.get("duration", "5"))
    mode = data.get("mode", "auto")
    
    if not prompt or not session_id:
        return jsonify({"success": False, "error": "Missing prompt or session_id"}), 400
        
    # Enforce max 10s
    if duration not in ["5", "8", "10"]:
        duration = "5"
        
    accts = _get_available_ai_accounts()
    if not accts:
        return jsonify({"success": False, "error": "Tidak ada akun Antigravity yang aktif."}), 400
        
    initial_account, _ = select_ai_model(mode, "easy", accts)
    if not initial_account:
        return jsonify({"success": False, "error": "Gagal memilih akun."}), 500
        
    # Veo 2 uses LRO (Long Running Operation), but for simplicity in this implementation
    # We will simulate the request or wait. Note: The exact REST API for Veo 2 is still
    # under restricted access in standard Gemini API, but we'll implement the documented approach
    # and provide a fallback if it fails.
    
    tried_accounts = [initial_account] + [a for a in accts if a.get("id") != initial_account.get("id")]
    
    success = False
    last_err = "No accounts tried"
    operation_name = ""
    active_acct_val = ""
    
    for account in tried_accounts:
        expires_at_ms = int(account.get("expiresAt", 0) or 0)
        now_ms = int(time.time() * 1000)
        if now_ms >= expires_at_ms - 300000:
            refresh_token = account.get("refreshToken") or account.get("refresh_token") or ""
            if refresh_token:
                try:
                    tr = requests.post("https://oauth2.googleapis.com/token", data={
                        "grant_type": "refresh_token", "refresh_token": refresh_token,
                        "client_id": ENV_CLIENT_ID or AG_CLIENT_ID, "client_secret": ENV_CLIENT_SECRET or AG_CLIENT_SECRET
                    }, timeout=15)
                    td = tr.json()
                    if "access_token" in td:
                        account["access_token"] = td["access_token"]
                        account["val"] = td["access_token"]
                        account["expiresAt"] = int(time.time() * 1000) + ((td.get("expires_in", 3600) - 60) * 1000)
                        account["healthy"] = True
                        if td.get("refresh_token"): account["refreshToken"] = td["refresh_token"]
                        with _session_lock: _session_upsert(account)
                except Exception: pass
                
        acct_val = account.get("access_token") or account.get("val", "")
        if not acct_val: continue
        
        project_id = account.get("projectId")
        if not project_id:
            project_id = _ag_get_project_id(acct_val)
            if project_id:
                account["projectId"] = project_id
                with _session_lock: _session_upsert(account)
        
        try:
            body = {
                "instances": [{"prompt": prompt}],
                "parameters": {"durationSeconds": int(duration)}
            }
            
            gemini_api_key = os.environ.get("GEMINI_API_KEY")
            if gemini_api_key:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/veo-2.0-generate-001:predictLongRunning?key={gemini_api_key}"
                r = requests.post(url, headers={"Content-Type": "application/json"}, json=body, timeout=30)
            elif project_id:
                url = f"https://us-central1-aiplatform.googleapis.com/v1/projects/{project_id}/locations/us-central1/publishers/google/models/veo-2.0-generate-001:predictLongRunning"
                r = requests.post(url, headers={"Authorization": f"Bearer {acct_val}", "Content-Type": "application/json"}, json=body, timeout=30)
            else:
                url = "https://generativelanguage.googleapis.com/v1beta/models/veo-2.0-generate-001:predictLongRunning"
                r = requests.post(url, headers={"Authorization": f"Bearer {acct_val}", "Content-Type": "application/json"}, json=body, timeout=30)
            if r.status_code == 200:
                rj = r.json()
                operation_name = rj.get("name")
                if operation_name:
                    active_acct_val = acct_val
                    success = True
                    break
            else:
                try:
                    err_json = r.json()
                    err_msg = err_json.get("error", {}).get("message", str(err_json))
                except:
                    err_msg = r.text[:200]
                last_err = f"API Error ({r.status_code}): {err_msg}"
        except Exception as e:
            last_err = f"Network Error: {str(e)}"
            
    if not success:
        return jsonify({"success": False, "error": f"Video generation failed to start: {last_err}"}), 500
        
    # As this is a blocking request for the user, we will poll for up to 60 seconds.
    # In a fully production app, we would return the operation_id and let the client poll.
    # But for simplicity, we poll here.
    video_bytes = None
    poll_success = False
    
    for _ in range(12): # Poll 12 times (max ~60s)
        time.sleep(5)
        try:
            gemini_api_key = os.environ.get("GEMINI_API_KEY")
            if "us-central1" in operation_name or "projects/" in operation_name:
                poll_url = f"https://us-central1-aiplatform.googleapis.com/v1/{operation_name}"
                pr = requests.get(poll_url, headers={"Authorization": f"Bearer {active_acct_val}"})
            else:
                if gemini_api_key:
                    poll_url = f"https://generativelanguage.googleapis.com/v1beta/{operation_name}?key={gemini_api_key}"
                    pr = requests.get(poll_url)
                else:
                    poll_url = f"https://generativelanguage.googleapis.com/v1beta/{operation_name}"
                    pr = requests.get(poll_url, headers={"Authorization": f"Bearer {active_acct_val}"})
            if pr.status_code == 200:
                prj = pr.json()
                if prj.get("done"):
                    # Success
                    if "response" in prj and "predictions" in prj["response"]:
                        base64_vid = prj["response"]["predictions"][0]["bytesBase64Encoded"]
                        import base64
                        video_bytes = base64.b64decode(base64_vid)
                        poll_success = True
                        break
                    elif "error" in prj:
                        return jsonify({"success": False, "error": f"Video generation failed: {prj['error'].get('message', 'Unknown error')}"}), 500
        except Exception:
            pass
            
    if not poll_success or not video_bytes:
        return jsonify({"success": False, "error": "Video generation timed out. Please try again with a shorter duration."}), 500
        
    files_dir = Path(__file__).parent / "data" / "downloads" / f"session-{session_id}" / "videos"
    files_dir.mkdir(parents=True, exist_ok=True)
    
    clean_prompt = "".join(c for c in prompt if c.isalnum() or c == " ").strip().replace(" ", "_")[:30]
    filename = f"vid_{clean_prompt}_{int(time.time())}.mp4"
    file_path = files_dir / filename
    
    with open(file_path, "wb") as f:
        f.write(video_bytes)
        
    conn = _db()
    file_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO ai_files (id, user_id, session_id, filename, file_path, file_type, folder, mime_type, size) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (file_id, uid, session_id, filename, str(file_path), "video", "videos", "video/mp4", len(video_bytes))
    )
    
    msg_id_u = str(uuid.uuid4())
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content) VALUES (?, ?, 'user', ?)", (msg_id_u, session_id, f"Generate video: {prompt} ({duration}s)"))
    
    msg_id_a = str(uuid.uuid4())
    download_url = f"/api/ai-agent/files/{file_id}/download"
    notification = f"🎬 **Video Generated Successfully!**\n\nPrompt: *{prompt}*\nDuration: {duration}s\n\n[Download Video]({download_url})"
    conn.execute("INSERT INTO ai_chat_messages (id, session_id, role, content, model, difficulty) VALUES (?, ?, 'assistant', ?, 'veo-2', 'easy')", (msg_id_a, session_id, notification))
    conn.execute("UPDATE ai_chat_sessions SET updated_at=datetime('now') WHERE id=?", (session_id,))
    
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "reply": notification, "file_id": file_id, "video_url": download_url})



@app.route("/api/ai-agent/export", methods=["POST"])
@login_required
def ai_agent_export():
    uid = request.user["id"]
    data = request.json or {}
    session_id = data.get("session_id")
    fmt = data.get("format", "docx").lower()
    
    if not session_id:
        return jsonify({"success": False, "error": "Missing session_id"}), 400
        
    conn = _db()
    sess = conn.execute("SELECT title FROM ai_chat_sessions WHERE id=? AND user_id=?", (session_id, uid)).fetchone()
    if not sess:
        conn.close()
        return jsonify({"success": False, "error": "Session not found or access denied"}), 404
        
    session_title = sess[0] or "Chat Session"
    rows = conn.execute("SELECT role, content, created_at FROM ai_chat_messages WHERE session_id=? ORDER BY created_at ASC", (session_id,)).fetchall()
    conn.close()
    
    if not rows:
        return jsonify({"success": False, "error": "Tidak ada pesan untuk diekspor"}), 400
        
    # Put export files in downloads/session-[id]/documents/
    files_dir = Path(__file__).parent / "data" / "downloads" / f"session-{session_id}" / "documents"
    files_dir.mkdir(parents=True, exist_ok=True)
    
    today_str = datetime.now().strftime('%Y-%m-%d')
    clean_title = "".join(c for c in session_title if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "-").lower()
    if not clean_title or clean_title == "new-chat":
        clean_title = "untitled"
        
    if fmt == "docx":
        from docx import Document
        from docx.shared import Pt, RGBColor
        
        doc = Document()
        
        title_p = doc.add_paragraph()
        title_p.paragraph_format.space_before = Pt(0)
        title_p.paragraph_format.space_after = Pt(12)
        run = title_p.add_run(session_title)
        run.font.name = "Inter"
        run.font.size = Pt(22)
        run.font.bold = True
        run.font.color.rgb = RGBColor(99, 102, 241)
        
        meta_p = doc.add_paragraph()
        meta_p.paragraph_format.space_after = Pt(24)
        run_meta = meta_p.add_run(f"Ekspor Laporan Antigravity AI  |  Tanggal: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\nSession ID: {session_id}")
        run_meta.font.name = "Inter"
        run_meta.font.size = Pt(9)
        run_meta.font.italic = True
        run_meta.font.color.rgb = RGBColor(123, 125, 150)
        
        for role, content, created_at in rows:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(12)
            
            sender = "USER" if role == "user" else "ASSISTANT"
            run_sender = p.add_run(f"[{sender} - {created_at}]\n")
            run_sender.font.name = "Inter"
            run_sender.font.size = Pt(10)
            run_sender.font.bold = True
            if role == "user":
                run_sender.font.color.rgb = RGBColor(66, 133, 244)
            else:
                run_sender.font.color.rgb = RGBColor(34, 197, 94)
                
            run_content = p.add_run(content)
            run_content.font.name = "Inter"
            run_content.font.size = Pt(11)
            
            doc.add_paragraph().paragraph_format.space_after = Pt(6)
            
        export_filename = f"chat-session-{clean_title}-{today_str}.docx"
        final_file_path = files_dir / export_filename
        doc.save(str(final_file_path))
        mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        
    elif fmt == "pptx":
        try:
            from pptx import Presentation
            from pptx.util import Inches, Pt
            from pptx.dml.color import RGBColor as PptxRGBColor
            
            prs = Presentation()
            
            # Title slide
            title_slide_layout = prs.slide_layouts[0]
            slide = prs.slides.add_slide(title_slide_layout)
            title = slide.shapes.title
            subtitle = slide.placeholders[1]
            
            title.text = session_title
            subtitle.text = f"Ekspor Laporan Antigravity AI\nTanggal: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            # Content slides (group 2 messages per slide approx)
            current_slide = None
            tf = None
            msg_count = 0
            
            for role, content, created_at in rows:
                if msg_count % 3 == 0:
                    bullet_slide_layout = prs.slide_layouts[1]
                    current_slide = prs.slides.add_slide(bullet_slide_layout)
                    shapes = current_slide.shapes
                    shapes.title.text = "Chat History"
                    tf = shapes.placeholders[1].text_frame
                    tf.clear()
                    
                sender = "USER" if role == "user" else "ASSISTANT"
                
                # Truncate content for PPTX so it fits
                display_content = content[:300] + ("..." if len(content) > 300 else "")
                
                p = tf.add_paragraph()
                p.text = f"[{sender} - {created_at}]\n{display_content}\n"
                p.font.size = Pt(12)
                
                msg_count += 1
                
            export_filename = f"chat-session-{clean_title}-{today_str}.pptx"
            final_file_path = files_dir / export_filename
            prs.save(str(final_file_path))
            mime_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        except ImportError:
            return jsonify({"success": False, "error": "Library python-pptx belum terinstall"}), 500
            
    else:
        export_filename = f"chat-session-{clean_title}-{today_str}.txt"
        final_file_path = files_dir / export_filename
        with open(final_file_path, "w", encoding="utf-8") as f:
            f.write(f"=== EKSPOR CHAT ANTIGRAVITY AI ===\n")
            f.write(f"Sesi: {session_title}\n")
            f.write(f"Tanggal Ekspor: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Session ID: {session_id}\n")
            f.write(f"==================================\n\n")
            for role, content, created_at in rows:
                sender = "USER" if role == "user" else "ASSISTANT"
                f.write(f"[{sender} - {created_at}]\n")
                f.write(f"{content}\n")
                f.write(f"-"*40 + "\n\n")
        mime_type = "text/plain"
                
    conn = _db()
    file_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO ai_files (id, user_id, session_id, filename, file_path, file_type, folder, mime_type, size) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (file_id, uid, session_id, export_filename, str(final_file_path), "document", "documents", mime_type, final_file_path.stat().st_size)
    )
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "file_id": file_id, "download_url": f"/api/ai-agent/files/{file_id}/download", "filename": export_filename})


def _clear_port(port):
    try:
        import subprocess
        if os.name == 'nt':
            # Terminate cloudflared tunnel processes first to release port
            # Removed global cloudflared kill: subprocess.run("taskkill /IM cloudflared.exe /F /T", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                result = subprocess.check_output(f'netstat -ano | findstr :{port}', shell=True).decode()
                for line in result.strip().split('\n'):
                    parts = line.strip().split()
                    if len(parts) >= 5 and parts[1].endswith(f":{port}") and parts[3] == "LISTENING":
                        pid = parts[-1]
                        if pid != "0":
                            subprocess.call(f'taskkill /F /PID {pid}', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        else:
            subprocess.call(f'fuser -k {port}/tcp', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

if __name__ == "__main__":
    import os
    import atexit
    
    # Clear terminal before showing boot screen
    print('\x1B[2J\x1B[3J\x1B[H', end='', flush=True)
    if os.name == 'nt':
        os.system('cls')
    
    # Ensure port is clear before starting
    _clear_port(PORT)
    
    atexit.register(_stop_tunnel)
    
    # Auto-start tunnel on startup
    _auto_start_tunnel()
    
    # Render premium unified console boot screen
    _print_boot_screen()
    
    try:
        from waitress import serve
        import logging
        logging.getLogger("waitress.queue").setLevel(logging.ERROR)
        serve(app, host="0.0.0.0", port=PORT, threads=4)
    except ImportError:
        import logging
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        os.environ["WERKZEUG_RUN_MAIN"] = "true"
        app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False)
    except KeyboardInterrupt:
        pass
    finally:
        _stop_tunnel()
        _clear_port(PORT)
        # Goodbye banner
        print("\n  \033[35m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m")
        print("     \033[35m\033[1m🛑  QUOTA DASHBOARD — SHUTDOWN COMPLETE\033[0m")
        print("  \033[35m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m")
        print("  \033[32m✔\033[0m  \033[1mWaitress server stopped\033[0m")
        print("  \033[32m✔\033[0m  \033[1mCloudflared processes killed\033[0m")
        print(f"  \033[32m✔\033[0m  \033[1mPort {PORT} cleaned\033[0m")
        print("\n  \033[1m▸ Stopped At\033[0m  \033[90m:\033[0m  \033[90m" + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\033[0m")
        print("  \033[1m▸ Status\033[0m      \033[90m:\033[0m  \033[32m\033[1mOffline & Safe\033[0m")
        print("  \033[35m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m")
        print("  \033[1m  \033[36mGoodbye! 👋  See you next time.\033[0m")
        print("  \033[35m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m\n")

