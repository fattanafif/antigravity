import os, json, requests
from pathlib import Path

AUTH_DIR = Path("auth")
token = None
for d in AUTH_DIR.iterdir():
    if d.is_dir() and (d / "account.json").exists():
        data = json.loads((d / "account.json").read_text(encoding="utf-8"))
        if data.get("val"):
            token = data["val"]
            break

if not token:
    print("No valid token found in auth/ folder.")
    exit(1)

AG_USER_AGENT = "antigravity/1.107.0"
AG_QUOTA_URL = "https://cloudcode-pa.googleapis.com/v1internal:fetchAvailableModels"
r = requests.post(AG_QUOTA_URL,
    headers={
        "Authorization": f"Bearer {token}",
        "User-Agent": AG_USER_AGENT,
        "Content-Type": "application/json",
        "X-Client-Name": "antigravity",
        "X-Client-Version": "1.107.0",
        "x-request-source": "local",
    },
    json={},
    timeout=15)

if r.ok:
    print("HEADERS:")
    for k, v in r.headers.items():
        print(f"{k}: {v}")
    
    data = r.json()
    flash = data.get("models", {}).get("gemini-3-flash", {})
    qi = flash.get("quotaInfo", {})
    resetTime = qi.get("resetTime", "")
    print(f"\nresetTime from API: {resetTime}")
    
    # test parsing
    import calendar, email.utils
    from datetime import datetime
    date_hdr = r.headers.get("Date")
    server_time = None
    if date_hdr:
        parsed = email.utils.parsedate(date_hdr)
        if parsed:
            server_time = calendar.timegm(parsed)
            print(f"Parsed server_time: {server_time}")
            dt = datetime.strptime(resetTime, "%Y-%m-%dT%H:%M:%SZ")
            reset_ts = calendar.timegm(dt.timetuple())
            print(f"Parsed reset_ts: {reset_ts}")
            print(f"Diff: {reset_ts - server_time}s")
    else:
        print("NO DATE HEADER IN RESPONSE!")
else:
    print(f"Error {r.status_code}")
