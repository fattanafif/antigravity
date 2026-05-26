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
AG_LOADASSIST_URL = "https://cloudcode-pa.googleapis.com/v1internal:loadCodeAssist"
AG_CLIENT_META = {"ideType": 9, "platform": 2, "pluginType": 5}

def _ag_get_project_id(token):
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
    except:
        pass
    return None

project_id = _ag_get_project_id(token)
body = {"project": project_id} if project_id else {}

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

if r.ok:
    data = r.json()
    models = data.get("models", {})
    flash = models.get("gemini-3-flash", {})
    print("gemini-3-flash data:")
    print(json.dumps(flash, indent=2))
else:
    print(f"Error {r.status_code}: {r.text}")
