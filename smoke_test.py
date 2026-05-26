"""
Production smoke test for Antigravity Quota Dashboard
Run: python smoke_test.py
"""
import requests
import json
import sys
import time

BASE = "http://127.0.0.1:5500"
session = requests.Session()
PASS = []
FAIL = []

def ok(name):
    PASS.append(name)
    print(f"  [OK] {name}")

def fail(name, reason=""):
    FAIL.append(name)
    print(f"  [FAIL] {name}: {reason}")

print("\n== SMOKE TEST: Antigravity Quota Dashboard ==\n")

# 1. Public pages
print("[1] Public pages...")
r = session.get(f"{BASE}/", allow_redirects=True)
if r.status_code == 200: ok("GET /")
else: fail("GET /", f"status {r.status_code}")

r = session.get(f"{BASE}/auth/login", allow_redirects=False)
if r.status_code == 200: ok("GET /auth/login")
else: fail("GET /auth/login", f"status {r.status_code}")

# 2. Protected routes redirect
r = session.get(f"{BASE}/dashboard", allow_redirects=False)
if r.status_code in (302, 301): ok("GET /dashboard redirects when not logged in")
else: fail("GET /dashboard should redirect", f"status {r.status_code}")

r = session.get(f"{BASE}/admin", allow_redirects=False)
if r.status_code in (302, 301): ok("GET /admin redirects when not logged in")
else: fail("GET /admin should redirect", f"status {r.status_code}")

r = session.get(f"{BASE}/api/ai-agent/status", allow_redirects=False)
if r.status_code in (302, 301, 401, 403): ok("GET /api/ai-agent/status requires auth")
else: fail("GET /api/ai-agent/status should require auth", f"status {r.status_code}")

# 3. Login
print("\n[2] Auth flow...")
r = session.post(f"{BASE}/auth/login", json={"login": "admin", "password": "admin123"})
if r.status_code == 200 and r.json().get("ok"):
    ok("POST /auth/login as admin")
else:
    fail("POST /auth/login", f"status {r.status_code}, body: {r.text[:100]}")
    print("  Cannot continue without login - ABORTING")
    sys.exit(1)

# 4. Dashboard loads
r = session.get(f"{BASE}/dashboard")
if r.status_code == 200: ok("GET /dashboard after login")
else: fail("GET /dashboard after login", f"status {r.status_code}")

# 5. Admin panel
r = session.get(f"{BASE}/admin")
if r.status_code == 200: ok("GET /admin as admin")
else: fail("GET /admin as admin", f"status {r.status_code}")

# 6. API routes
print("\n[3] API routes...")
r = session.get(f"{BASE}/api/ai-agent/status")
try:
    d = r.json()
    if r.status_code == 200 and d.get("success"):
        ok(f"GET /api/ai-agent/status ({d.get('connection')})")
    else:
        fail("GET /api/ai-agent/status", f"body: {r.text[:100]}")
except:
    fail("GET /api/ai-agent/status", f"non-JSON: {r.text[:80]}")

r = session.get(f"{BASE}/api/ai-agent/sessions")
try:
    d = r.json()
    if r.status_code == 200 and d.get("success"): ok("GET /api/ai-agent/sessions")
    else: fail("GET /api/ai-agent/sessions", r.text[:100])
except:
    fail("GET /api/ai-agent/sessions", "non-JSON")

r = session.post(f"{BASE}/api/ai-agent/sessions", json={"mode": "auto"})
try:
    d = r.json()
    if r.status_code == 200 and d.get("session_id"):
        sid = d["session_id"]
        ok(f"POST /api/ai-agent/sessions -> {sid[:12]}...")
    else:
        sid = None
        fail("POST /api/ai-agent/sessions", r.text[:100])
except:
    sid = None
    fail("POST /api/ai-agent/sessions", "non-JSON")

if sid:
    # Test chat
    print("\n[4] AI Agent chat test...")
    r = session.post(f"{BASE}/api/ai-agent/chat", json={"session_id": sid, "message": "Hello! Just testing. Say 'OK WORKING' in your reply.", "mode": "auto"}, timeout=35)
    try:
        d = r.json()
        if r.status_code == 200 and d.get("success"):
            ok(f"POST /api/ai-agent/chat - AI responded!")
            print(f"    Reply preview: {d.get('reply','')[:80]}...")
        else:
            fail("POST /api/ai-agent/chat", f"status {r.status_code}: {r.text[:200]}")
    except Exception as e:
        fail("POST /api/ai-agent/chat", str(e))

    # Get session messages
    r = session.get(f"{BASE}/api/ai-agent/sessions/{sid}")
    try:
        d = r.json()
        if d.get("success") and len(d.get("messages",[])) > 0:
            ok(f"GET /api/ai-agent/sessions/<id> - messages saved ({len(d['messages'])})")
        else:
            fail("GET session messages", f"{r.text[:100]}")
    except:
        fail("GET session messages", "non-JSON")

    # Bookmark
    r = session.patch(f"{BASE}/api/ai-agent/sessions/{sid}", json={"is_bookmarked": True})
    if r.status_code == 200 and r.json().get("success"): ok("PATCH /api/ai-agent/sessions/<id> bookmark")
    else: fail("PATCH bookmark", r.text[:80])

    # Search
    r = session.get(f"{BASE}/api/ai-agent/search?session_id={sid}&q=Hello")
    try:
        d = r.json()
        if d.get("success"): ok("GET /api/ai-agent/search")
        else: fail("GET search", d.get("error"))
    except:
        fail("GET search", "non-JSON")

    # Files list (may be empty)
    r = session.get(f"{BASE}/api/ai-agent/files")
    try:
        d = r.json()
        if d.get("success"): ok(f"GET /api/ai-agent/files ({len(d.get('files',[]))} files)")
        else: fail("GET files", r.text[:80])
    except:
        fail("GET files", "non-JSON")

    # Delete test session
    r = session.delete(f"{BASE}/api/ai-agent/sessions/{sid}")
    if r.status_code == 200 and r.json().get("success"): ok("DELETE /api/ai-agent/sessions/<id>")
    else: fail("DELETE session", r.text[:80])

# 7. User preferences
print("\n[5] User preferences...")
r = session.get(f"{BASE}/api/user/preferences")
try:
    d = r.json()
    if "success" in d or "setting_stream" in str(d): ok("GET /api/user/preferences")
    else: fail("GET /api/user/preferences", r.text[:80])
except:
    fail("GET /api/user/preferences", "non-JSON")

# 8. Admin APIs
print("\n[6] Admin APIs...")
r = session.get(f"{BASE}/api/admin/users")
try:
    d = r.json()
    if r.status_code == 200: ok("GET /api/admin/users")
    else: fail("GET /api/admin/users", r.text[:80])
except:
    fail("GET /api/admin/users", "non-JSON")

r = session.get(f"{BASE}/api/session/list")
try:
    d = r.json()
    if r.status_code == 200 and isinstance(d, list): ok(f"GET /api/session/list ({len(d)} accounts)")
    else: fail("GET /api/session/list", r.text[:80])
except:
    fail("GET /api/session/list", "non-JSON")

r = session.get(f"{BASE}/api/admin/diagnostics/sessions")
if r.status_code == 200: ok("GET /api/admin/diagnostics/sessions")
else: fail("GET /api/admin/diagnostics/sessions", f"status {r.status_code}")

# 8b. AI settings, URL summarizer, export and transcribe APIs
print("\n[6b] AI Agent New APIs...")

r = session.get(f"{BASE}/api/ai-agent/settings")
try:
    d = r.json()
    if r.status_code == 200 and d.get("success"):
        ok("GET /api/ai-agent/settings")
    else:
        fail("GET /api/ai-agent/settings", r.text[:80])
except Exception as e:
    fail("GET /api/ai-agent/settings", str(e))

r = session.patch(f"{BASE}/api/ai-agent/settings", json={"theme": "dark", "language": "id"})
if r.status_code == 200 and r.json().get("success"):
    ok("PATCH /api/ai-agent/settings")
else:
    fail("PATCH /api/ai-agent/settings", r.text[:80])

# Create temporary session for testing exports and URL summarizer
r = session.post(f"{BASE}/api/ai-agent/sessions", json={"mode": "auto"})
try:
    sid_temp = r.json().get("session_id")
    if sid_temp:
        # Prepopulate with a chat message to export
        session.post(f"{BASE}/api/ai-agent/chat", json={"session_id": sid_temp, "message": "Hi, preparing document.", "mode": "auto"}, timeout=35)
        
        # Test summarizer
        r = session.post(f"{BASE}/api/ai-agent/summarize-url", json={"session_id": sid_temp, "url": "https://www.google.com"})
        try:
            d = r.json()
            if r.status_code == 200 and d.get("success"):
                ok("POST /api/ai-agent/summarize-url")
            else:
                fail("POST /api/ai-agent/summarize-url", r.text[:80])
        except Exception as e:
            fail("POST /api/ai-agent/summarize-url", str(e))

        # Test export docx
        r = session.post(f"{BASE}/api/ai-agent/export", json={"session_id": sid_temp, "format": "docx"})
        try:
            d = r.json()
            if r.status_code == 200 and d.get("success"):
                ok("POST /api/ai-agent/export docx")
            else:
                fail("POST /api/ai-agent/export docx", r.text[:80])
        except Exception as e:
            fail("POST /api/ai-agent/export docx", str(e))

        # Clean up
        session.delete(f"{BASE}/api/ai-agent/sessions/{sid_temp}")
except Exception as e:
    print(f"Skipping export/summarize-url tests due to setup error: {e}")

# 9. Logout
print("\n[7] Logout...")
r = session.get(f"{BASE}/auth/logout", allow_redirects=False)
if r.status_code in (302, 200): ok("GET /auth/logout")
else: fail("GET /auth/logout", f"status {r.status_code}")

# Summary
print(f"\n{'='*50}")
print(f"RESULTS: {len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print(f"\nFAILED:")
    for f in FAIL:
        print(f"  - {f}")
print()
sys.exit(0 if not FAIL else 1)
